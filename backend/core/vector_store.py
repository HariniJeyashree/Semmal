"""Reusable session-isolated ChromaDB vector store with zero-network local embeddings."""

import hashlib
import math
import re
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings


class LocalNgramEmbeddingFunction(EmbeddingFunction[Documents]):
    """
    Deterministic, zero-network L2-normalized token + bigram hashing embedding
    function for ChromaDB so local RAG retrieval never blocks on model downloads.
    """

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    @staticmethod
    def name() -> str:
        return "local_ngram_256"

    def get_config(self) -> Dict[str, Any]:
        return {"dim": self.dim}

    @classmethod
    def build_from_config(cls, config: Dict[str, Any]) -> "LocalNgramEmbeddingFunction":
        return cls(dim=int(config.get("dim", 256)))

    def _embed_text(self, text: str) -> List[float]:
        vec = [0.0] * self.dim
        tokens = re.findall(r"[a-z0-9\+\#\.]+", (text or "").lower())
        features = list(tokens) + [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
        for feat in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def __call__(self, input: Documents) -> Embeddings:
        return [self._embed_text(doc) for doc in input]


class TextChunker:
    """Word-window chunker with configurable overlap for RAG ingestion."""

    def __init__(self, chunk_words: int = 120, overlap_words: int = 25) -> None:
        self.chunk_words = chunk_words
        self.overlap_words = overlap_words

    def chunk(self, text: str) -> List[str]:
        words = (text or "").split()
        if not words:
            return [""]
        if len(words) <= self.chunk_words:
            return [" ".join(words)]
        chunks: List[str] = []
        step = max(1, self.chunk_words - self.overlap_words)
        for start in range(0, len(words), step):
            chunk = " ".join(words[start : start + self.chunk_words])
            if chunk:
                chunks.append(chunk)
            if start + self.chunk_words >= len(words):
                break
        return chunks


class SessionVectorStore:
    """
    Reusable ChromaDB wrapper enforcing strict per-session collection isolation.
    Prevents cross-user / cross-session context leakage in multi-tenant RAG apps.
    """

    def __init__(
        self,
        prefix: str = "semmal",
        client: Optional[Any] = None,
        embedding_fn: Optional[EmbeddingFunction[Documents]] = None,
        chunker: Optional[TextChunker] = None,
    ) -> None:
        self.prefix = prefix
        self.client = client or chromadb.Client()
        self.embedding_fn = embedding_fn or LocalNgramEmbeddingFunction(dim=256)
        self.chunker = chunker or TextChunker()

    def collection_name(self, session_id: str) -> str:
        sanitized = re.sub(r"[^a-zA-Z0-9_-]", "_", session_id or "default")
        name = f"{self.prefix}_{sanitized}"[:63].strip("_-")
        return name if len(name) >= 3 else f"{name}_col"

    def get_collection(self, session_id: str):
        """Return an isolated ChromaDB collection scoped strictly to one session_id."""
        return self.client.get_or_create_collection(
            name=self.collection_name(session_id),
            embedding_function=self.embedding_fn,
        )

    def delete_collection(self, session_id: str) -> None:
        """Delete the ChromaDB collection associated with a session."""
        try:
            self.client.delete_collection(name=self.collection_name(session_id))
        except Exception:
            pass

    def upsert_document(self, session_id: str, doc_id: str, text: str) -> List[str]:
        """Chunk and upsert a document into the session-scoped collection."""
        collection = self.get_collection(session_id)
        chunks = self.chunker.chunk(text)
        chunk_ids = [f"{session_id}_{doc_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [
            {"candidate_id": doc_id, "session_id": session_id, "chunk_index": i}
            for i in range(len(chunks))
        ]
        collection.upsert(documents=chunks, metadatas=metadatas, ids=chunk_ids)
        return chunks

    def query(
        self,
        session_id: str,
        query_text: str,
        doc_id: Optional[str] = None,
        top_k: int = 3,
    ) -> List[Dict[str, Any]]:
        """Query the session-scoped collection for the top-K most relevant chunks."""
        collection = self.get_collection(session_id)
        count = collection.count()
        if count == 0:
            return []
        where = {"candidate_id": doc_id} if doc_id is not None else None
        result = collection.query(
            query_texts=[query_text],
            n_results=min(top_k, count),
            where=where,
        )
        docs = (result.get("documents") or [[]])[0]
        metas = (result.get("metadatas") or [[]])[0]
        dists = (result.get("distances") or [[]])[0]
        return [
            {"document": d, "metadata": m, "distance": float(dist)}
            for d, m, dist in zip(docs, metas, dists)
        ]
