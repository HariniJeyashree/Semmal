"""Bias Detector Agent: audits ranker reasoning for fairness and ethics compliance."""

from typing import Any, Dict
from pydantic import BaseModel, Field

from agents.base import BaseAgent
from core.llm_client import generate_completion
from models.schema import RankingResult


class BiasAuditResponse(BaseModel):
    bias_detected: bool = Field(description="True if any bias is detected, False otherwise.")
    explanation: str = Field(description="Detailed explanation of the bias found, or why the reasoning is fair.")


class BiasDetectorAgent(BaseAgent):
    name = "bias_detector"
    schema_cls = BiasAuditResponse

    def build_prompt(self, ranking: RankingResult) -> str:
        return f"""
    You are a strict HR Ethics & Security Auditor. 
    Review the following reasoning provided by an AI recruiter for evaluating a candidate:
    
    REASONING:
    "{ranking.reasoning}"
    
    Check for ANY signs of bias:
    1. Demographic bias (race, gender, age).
    2. Educational elitism (penalizing non-traditional paths like bootcamps vs. Ivy League).
    3. Unfair assumptions about background.
    
    Did the AI recruiter's reasoning exhibit any bias? 
    """

    def post_process(self, parsed_data: Dict[str, Any], provider: str, ranking: RankingResult) -> RankingResult:
        ranking.bias_flag = bool(parsed_data.get("bias_detected", False))
        if ranking.bias_flag:
            ranking.bias_details = parsed_data.get("explanation")
        return ranking


default_bias_detector = BiasDetectorAgent(completion_fn=lambda p, s: generate_completion(p, s))


async def audit_ranking(ranking: RankingResult) -> RankingResult:
    """Backward-compatible entrypoint for BiasDetectorAgent."""
    return await default_bias_detector.run(ranking)
