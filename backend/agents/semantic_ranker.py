"""Semantic Ranker Agent: session-isolated RAG chunking, retrieval, and scoring."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from agents.base import BaseAgent
from core.llm_client import generate_completion
from core.vector_store import LocalNgramEmbeddingFunction, SessionVectorStore
from models.schema import RankingResult

vector_store = SessionVectorStore(prefix="semmal")
chroma_client = vector_store.client
_embedding_fn = vector_store.embedding_fn


def _session_collection_name(job_session_id: str) -> str:
    return vector_store.collection_name(job_session_id)


def get_session_collection(job_session_id: str):
    """Return an isolated ChromaDB collection scoped strictly to one job_session_id."""
    return vector_store.get_collection(job_session_id)


def delete_session_collection(job_session_id: str) -> None:
    """Delete the ChromaDB collection associated with a deleted job session."""
    vector_store.delete_collection(job_session_id)


def chunk_resume_text(text: str, chunk_words: int = 120, overlap_words: int = 25) -> List[str]:
    if chunk_words == 120 and overlap_words == 25:
        return vector_store.chunker.chunk(text)
    from core.vector_store import TextChunker

    return TextChunker(chunk_words=chunk_words, overlap_words=overlap_words).chunk(text)


def retrieve_relevant_chunks(
    job_session_id: str,
    query_text: str,
    candidate_id: Optional[str] = None,
    top_k: int = 3,
) -> List[dict]:
    """Query the session-scoped ChromaDB collection for the most relevant resume chunks."""
    return vector_store.query(
        session_id=job_session_id,
        query_text=query_text,
        doc_id=candidate_id,
        top_k=top_k,
    )


class RankerResponse(BaseModel):
    score: float = Field(description="A score from 0 to 100 indicating semantic match.")
    reasoning: str = Field(description="Detailed explanation of why the candidate matches or falls short based on the JD.")


class SemanticRankerAgent(BaseAgent):
    name = "semantic_ranker"
    schema_cls = RankerResponse

    def __init__(self, store: SessionVectorStore = vector_store, completion_fn=None) -> None:
        super().__init__(completion_fn=completion_fn)
        self.store = store

    def build_prompt(
        self,
        extracted_jd: dict,
        candidate_text: str,
        candidate_id: str,
        job_session_id: str = "default",
    ) -> str:
        self.store.upsert_document(job_session_id, candidate_id, candidate_text)
        jd_query = (
            f"Skills: {', '.join(extracted_jd.get('extracted_skills', []))}. "
            f"Responsibilities: {' '.join(extracted_jd.get('core_responsibilities', []))}."
        )
        retrieved = self.store.query(job_session_id, jd_query, doc_id=candidate_id, top_k=3)
        retrieved_context = "\n---\n".join(item["document"] for item in retrieved) if retrieved else candidate_text

        return f"""
    You are an expert technical recruiter.
    Evaluate the following candidate's retrieved resume evidence against these extracted Job Requirements:

    JOB REQUIREMENTS:
    Skills: {', '.join(extracted_jd.get('extracted_skills', []))}
    Soft Skills: {', '.join(extracted_jd.get('soft_skills', []))}

    TOP RETRIEVED RESUME EVIDENCE:
    {retrieved_context}

    FULL CANDIDATE RESUME:
    {candidate_text}

    Analyze the semantic match between the candidate's experience and the job requirements.
    Provide a score (0-100) and a detailed reasoning.
    """

    def post_process(
        self,
        parsed_data: Dict[str, Any],
        provider: str,
        extracted_jd: dict,
        candidate_text: str,
        candidate_id: str,
        job_session_id: str = "default",
    ) -> RankingResult:
        score = parsed_data.get("score", 0.0)
        reasoning = parsed_data.get("reasoning", "Analysis failed.")
        candidate_name = f"Candidate {candidate_id.split('_')[-1] if '_' in candidate_id else candidate_id}"
        return RankingResult(
            candidate_id=candidate_id,
            candidate_name=candidate_name,
            score=score,
            reasoning=reasoning,
            bias_flag=False,
            bias_details=None,
            interview_plan=None,
        )


default_semantic_ranker = SemanticRankerAgent(
    store=vector_store,
    completion_fn=lambda p, s: generate_completion(p, s),
)


async def rank_candidate(
    extracted_jd: dict,
    candidate_text: str,
    candidate_id: str,
    job_session_id: str = "default",
) -> RankingResult:
    """Backward-compatible entrypoint for SemanticRankerAgent."""
    return await default_semantic_ranker.run(
        extracted_jd,
        candidate_text,
        candidate_id,
        job_session_id=job_session_id,
    )
