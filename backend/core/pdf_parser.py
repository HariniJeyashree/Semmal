"""Reusable PDF text extraction service."""

import io
import logging
from pypdf import PdfReader

logger = logging.getLogger(__name__)


class PDFTextExtractor:
    """Extracts plain text from binary PDF payloads."""

    def extract(self, pdf_bytes: bytes) -> str:
        """Return concatenated text across all readable pages of a PDF."""
        if not pdf_bytes:
            return ""
        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(part for part in pages if part).strip()
        except Exception as exc:
            logger.warning("Error extracting text from PDF: %s", exc)
            return ""


default_pdf_extractor = PDFTextExtractor()


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Backward-compatible wrapper around PDFTextExtractor."""
    return default_pdf_extractor.extract(pdf_bytes)
