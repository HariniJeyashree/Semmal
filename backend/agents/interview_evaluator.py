"""Interview Evaluator Agent: scores and critiques candidate interview responses."""

import logging
from typing import Any, Dict
from pydantic import BaseModel, Field

from agents.base import BaseAgent
from core.llm_client import generate_completion

logger = logging.getLogger(__name__)


class InterviewEvaluation(BaseModel):
    score: int = Field(
        description="Score out of 10 based on how well the candidate answered the question.",
        ge=1,
        le=10,
    )
    ai_feedback: str = Field(
        description="Constructive feedback on the answer, highlighting strengths and areas for improvement."
    )


class InterviewEvaluatorAgent(BaseAgent):
    name = "interview_evaluator"
    schema_cls = InterviewEvaluation

    def build_prompt(self, job_description: str, question_text: str, user_answer_text: str) -> str:
        return f"""
    You are an expert Technical Interviewer.
    A candidate has provided an answer to an interview question.
    Please evaluate their answer based on the context of the job description.
    
    JOB DESCRIPTION:
    {job_description}
    
    INTERVIEW QUESTION:
    {question_text}
    
    CANDIDATE'S ANSWER:
    {user_answer_text}
    
    Evaluate the candidate's answer and provide a score out of 10, along with constructive feedback.
    """

    def post_process(
        self,
        parsed_data: Dict[str, Any],
        provider: str,
        *args: Any,
        **kwargs: Any,
    ) -> InterviewEvaluation:
        return InterviewEvaluation(**parsed_data)

    async def run(self, job_description: str, question_text: str, user_answer_text: str) -> InterviewEvaluation:
        try:
            return await super().run(job_description, question_text, user_answer_text)
        except Exception as exc:
            logger.error("Error evaluating answer: %s", exc)
            return InterviewEvaluation(
                score=1,
                ai_feedback="Failed to generate feedback due to an API error.",
            )


default_interview_evaluator = InterviewEvaluatorAgent(completion_fn=lambda p, s: generate_completion(p, s))


async def evaluate_answer(job_description: str, question_text: str, user_answer_text: str) -> InterviewEvaluation:
    """Backward-compatible entrypoint for InterviewEvaluatorAgent."""
    return await default_interview_evaluator.run(job_description, question_text, user_answer_text)
