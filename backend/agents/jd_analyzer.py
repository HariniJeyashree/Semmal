"""JD Analyzer Agent: extracts structured requirements from job descriptions."""

from typing import Any, Dict, List
from pydantic import BaseModel, Field

from agents.base import BaseAgent
from core.llm_client import generate_completion


class JDAnalysis(BaseModel):
    extracted_skills: List[str] = Field(description="List of technical hard skills required.")
    soft_skills: List[str] = Field(description="List of soft skills and behavioral traits required.")
    years_experience: str = Field(description="Minimum years of experience required, or 'Not Specified'.")
    core_responsibilities: List[str] = Field(description="Brief list of 3-5 main responsibilities.")


class JDAnalyzerAgent(BaseAgent):
    name = "jd_analyzer"
    schema_cls = JDAnalysis

    def build_prompt(self, job_description: str) -> str:
        return f"Analyze the following job description and extract the key requirements:\n\n{job_description}"

    def post_process(self, parsed_data: Dict[str, Any], provider: str, job_description: str) -> dict:
        result = super().post_process(parsed_data, provider)
        result["original_text"] = job_description
        return result


default_jd_analyzer = JDAnalyzerAgent(completion_fn=lambda p, s: generate_completion(p, s))


async def analyze_jd(job_description: str) -> dict:
    """Backward-compatible entrypoint for JDAnalyzerAgent."""
    return await default_jd_analyzer.run(job_description)
