"""Multi-agent hiring pipeline orchestrator with transactional persistence."""

from typing import Awaitable, Callable, List
from fastapi import HTTPException
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from agents.bias_detector import audit_ranking
from agents.interview_planner import generate_interview_plan
from agents.jd_analyzer import analyze_jd
from agents.semantic_ranker import rank_candidate
from models.schema import RankingResult


class HiringPipelineOrchestrator:
    """
    Coordinates JD analysis, session-isolated semantic ranking, bias auditing,
    interview planning, and resilient database persistence.
    """

    def __init__(
        self,
        jd_analyzer: Callable[[str], Awaitable[dict]] = analyze_jd,
        candidate_ranker: Callable[..., Awaitable[RankingResult]] = rank_candidate,
        bias_auditor: Callable[[RankingResult], Awaitable[RankingResult]] = audit_ranking,
        interview_planner: Callable[[RankingResult], Awaitable[RankingResult]] = generate_interview_plan,
    ) -> None:
        self.jd_analyzer = jd_analyzer
        self.candidate_ranker = candidate_ranker
        self.bias_auditor = bias_auditor
        self.interview_planner = interview_planner

    def _persist_results(self, session: Session, results: List[RankingResult]) -> None:
        """Commit candidate rankings with a single rollback-and-retry on transient DB errors."""
        for ranking in results:
            session.add(ranking)

        try:
            session.commit()
        except OperationalError as exc:
            session.rollback()
            try:
                for ranking in results:
                    session.add(ranking)
                session.commit()
            except Exception as retry_exc:
                raise HTTPException(
                    status_code=503,
                    detail="Database connection lost. Please try again.",
                ) from (retry_exc or exc)
        except Exception as exc:
            session.rollback()
            raise HTTPException(
                status_code=500,
                detail="Failed to save results to the database.",
            ) from exc

        for ranking in results:
            session.refresh(ranking)

    async def execute(
        self,
        job_description: str,
        candidates_text: List[str],
        session: Session,
        job_session_id: str,
    ) -> List[RankingResult]:
        extracted_jd = await self.jd_analyzer(job_description)
        results: List[RankingResult] = []

        for idx, candidate_text in enumerate(candidates_text):
            ranking = await self.candidate_ranker(
                extracted_jd,
                candidate_text,
                str(idx),
                job_session_id=job_session_id,
            )
            audited_ranking = await self.bias_auditor(ranking)
            final_ranking = await self.interview_planner(audited_ranking)
            final_ranking.session_id = job_session_id
            results.append(final_ranking)

        self._persist_results(session, results)
        return results


default_orchestrator = HiringPipelineOrchestrator()


async def run_hiring_pipeline(
    job_description: str,
    candidates_text: list[str],
    session: Session,
    job_session_id: str,
) -> list[RankingResult]:
    """Backward-compatible entrypoint for HiringPipelineOrchestrator."""
    return await default_orchestrator.execute(
        job_description=job_description,
        candidates_text=candidates_text,
        session=session,
        job_session_id=job_session_id,
    )
