"""Interview Planner Agent: generates targeted technical and behavioral questions."""

from typing import Any, Dict, List
from pydantic import BaseModel, Field

from agents.base import BaseAgent
from core.llm_client import generate_completion
from models.schema import RankingResult


class InterviewPlanResponse(BaseModel):
    questions: List[str] = Field(description="List of 3 custom interview questions.")


class InterviewPlannerAgent(BaseAgent):
    name = "interview_planner"
    schema_cls = InterviewPlanResponse

    def build_prompt(self, ranking: RankingResult) -> str:
        return f"""
    You are an expert Technical Interview Planner.
    Based on the following evaluation of a candidate, generate exactly 3 highly targeted interview questions.
    The questions should focus on probing their weaknesses or verifying their strengths mentioned in the evaluation.
    
    CANDIDATE EVALUATION:
    Score: {ranking.score}/100
    Reasoning: "{ranking.reasoning}"
    """

    def post_process(self, parsed_data: Dict[str, Any], provider: str, ranking: RankingResult) -> RankingResult:
        questions = parsed_data.get("questions", [])
        ranking.interview_plan = "\n".join(f"{i + 1}. {q}" for i, q in enumerate(questions))
        return ranking


default_interview_planner = InterviewPlannerAgent(completion_fn=lambda p, s: generate_completion(p, s))


async def generate_interview_plan(ranking: RankingResult) -> RankingResult:
    """Backward-compatible entrypoint for InterviewPlannerAgent."""
    return await default_interview_planner.run(ranking)
