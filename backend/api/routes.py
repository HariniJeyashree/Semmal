"""Core AI workflow REST endpoints with shared PDF validation service."""

from typing import List
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlmodel import Session

from agents.orchestrator import run_hiring_pipeline
from core.config import settings
from core.db import get_session
from core.dependencies import get_current_user
from core.pdf_parser import extract_text_from_pdf
from models.schema import JobSession, RankingResult, User

router = APIRouter()


class UploadValidationService:
    """Validates uploaded PDF files and extracts readable resume text uniformly."""

    def __init__(self, max_bytes: int = settings.max_upload_bytes) -> None:
        self.max_bytes = max_bytes

    async def read_single_pdf(self, file: UploadFile, allow_unreadable_fallback: bool = False) -> str:
        filename = (file.filename or "").strip()
        if not filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported.")

        pdf_bytes = await file.read()
        if not pdf_bytes:
            raise HTTPException(status_code=400, detail=f"Uploaded file '{filename}' is empty.")
        if len(pdf_bytes) > self.max_bytes:
            max_mb = self.max_bytes // (1024 * 1024)
            raise HTTPException(
                status_code=413,
                detail=f"File '{filename}' exceeds the {max_mb}MB size limit.",
            )

        text = extract_text_from_pdf(pdf_bytes)
        if not text:
            if allow_unreadable_fallback:
                return f"[Unreadable PDF: {filename}]"
            raise HTTPException(status_code=400, detail="Could not read text from PDF.")
        return text

    async def read_many_pdfs(self, files: List[UploadFile], allow_unreadable_fallback: bool = False) -> List[str]:
        if not files:
            raise HTTPException(status_code=400, detail="At least one PDF file is required.")
        return [
            await self.read_single_pdf(file, allow_unreadable_fallback=allow_unreadable_fallback)
            for file in files
        ]


upload_validator = UploadValidationService()


def _require_non_empty_jd(job_description: str) -> str:
    cleaned = (job_description or "").strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Job description cannot be empty.")
    return cleaned


@router.post("/analyze", response_model=List[RankingResult])
async def analyze_candidates(
    job_description: str = Form(...),
    files: List[UploadFile] = File(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Run the Multi-Agent Hiring Pipeline across one or more uploaded candidate PDFs.
    """
    cleaned_jd = _require_non_empty_jd(job_description)
    candidates_text = await upload_validator.read_many_pdfs(files, allow_unreadable_fallback=True)

    title_snippet = cleaned_jd[:50] + "..." if len(cleaned_jd) > 50 else cleaned_jd
    job_session = JobSession(
        user_id=current_user.id,
        job_title=title_snippet,
        job_description=cleaned_jd,
    )
    session.add(job_session)
    session.commit()
    session.refresh(job_session)

    return await run_hiring_pipeline(cleaned_jd, candidates_text, session, job_session.id)


@router.post("/skill-gap")
async def get_skill_gap(
    job_description: str = Form(...),
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
):
    from agents.skill_gap_analyzer import analyze_skill_gap

    cleaned_jd = _require_non_empty_jd(job_description)
    if not files:
        raise HTTPException(status_code=400, detail="At least one PDF file is required.")
    text = await upload_validator.read_single_pdf(files[0], allow_unreadable_fallback=False)
    return await analyze_skill_gap(text, cleaned_jd)


@router.post("/optimize")
async def get_resume_optimization(
    job_description: str = Form(...),
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
):
    from agents.resume_optimizer import optimize_resume

    cleaned_jd = _require_non_empty_jd(job_description)
    if not files:
        raise HTTPException(status_code=400, detail="At least one PDF file is required.")
    text = await upload_validator.read_single_pdf(files[0], allow_unreadable_fallback=False)
    return await optimize_resume(text, cleaned_jd)


@router.post("/jobs")
async def get_job_recommendations(
    location: str = Form("Remote"),
    experience_level: str = Form("Mid-Level"),
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
):
    from agents.job_finder import find_jobs

    if not files:
        raise HTTPException(status_code=400, detail="At least one PDF file is required.")
    text = await upload_validator.read_single_pdf(files[0], allow_unreadable_fallback=False)
    return await find_jobs(text, location.strip() or "Remote", experience_level.strip() or "Mid-Level")


class PDFRequest(BaseModel):
    markdown: str


@router.post("/export/pdf")
async def export_pdf(request: PDFRequest, current_user: User = Depends(get_current_user)):
    from core.pdf_generator import generate_resume_pdf

    if not request.markdown or not request.markdown.strip():
        raise HTTPException(status_code=400, detail="Resume markdown content cannot be empty.")

    try:
        pdf_bytes = generate_resume_pdf(request.markdown)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="Optimized_Resume.pdf"'},
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {exc}") from exc
