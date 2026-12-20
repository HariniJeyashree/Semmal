"""Skill Gap Analyzer Agent: blends ESCO ML keyword matching with LLM learning recommendations."""

from typing import Any, Dict, List
from pydantic import BaseModel, Field

from agents.base import BaseAgent
from core.llm_client import generate_completion
from core.ml_resume_scorer import extract_skills


class Resource(BaseModel):
    title: str = Field(description="Title of the resource (e.g. course name, docs)")
    url: str = Field(description="URL to the free resource")
    type: str = Field(description="Type of resource (e.g. Course, Video, Documentation)")


class SkillGap(BaseModel):
    skill: str = Field(description="The missing skill")
    importance: str = Field(description="Why this skill is important for the role (High, Medium, Low)")
    resources: List[Resource] = Field(description="2-3 specific free learning resources for this skill.")


class SkillGapAnalysis(BaseModel):
    missing_skills: List[SkillGap] = Field(description="List of skills required by JD but missing in Resume")
    matching_skills: List[str] = Field(description="List of skills present in both JD and Resume")
    llm_provider: str = Field(default="", description="The LLM provider used")


class SkillGapAnalyzerAgent(BaseAgent):
    name = "skill_gap_analyzer"
    schema_cls = SkillGapAnalysis

    def build_prompt(self, resume_text: str, job_description: str) -> str:
        resume_skills = extract_skills(resume_text)
        jd_skills = extract_skills(job_description)
        ml_matching = list(resume_skills & jd_skills)
        ml_missing = list(jd_skills - resume_skills)

        return f"""
    Analyze the following Resume and Job Description.
    Identify technical and soft skills that are required by the JD but missing from the Resume.
    
    For EACH missing skill, you MUST suggest 2-3 of the BEST free resources (courses, documentation, tutorials).
    
    CRITICAL INSTRUCTIONS TO PREVENT 404 ERRORS:
    1. Do NOT hallucinate or guess URLs for specific blog posts or articles (they often 404).
    2. Prefer official documentation root URLs (e.g., https://fastapi.tiangolo.com/ or https://docs.docker.com/).
    3. If recommending a YouTube tutorial, use a YouTube search link if you aren't 100% sure of the exact Video ID (e.g., https://www.youtube.com/results?search_query=FastAPI+Crash+Course).
    4. Prefer platform root domains for courses (e.g., https://www.coursera.org/ or https://www.freecodecamp.org/) if you don't know the exact valid course slug.
    
    Our internal ML model has already predicted the following exact keyword matches:
    - ML Predicted Matching Skills: {ml_matching}
    - ML Predicted Missing Skills: {ml_missing}
    
    Please combine your own contextual analysis with these ML predictions to form a comprehensive list of missing and matching skills. Include the exact keyword matches predicted by the ML model where appropriate.
    
    Resume:
    {resume_text}
    
    Job Description:
    {job_description}
    """

    def post_process(self, parsed_data: Dict[str, Any], provider: str, *args: Any, **kwargs: Any) -> dict:
        return {
            "missing_skills": parsed_data.get("missing_skills", []),
            "matching_skills": parsed_data.get("matching_skills", []),
            "llm_provider": provider,
        }


default_skill_gap_analyzer = SkillGapAnalyzerAgent(completion_fn=lambda p, s: generate_completion(p, s))


async def analyze_skill_gap(resume_text: str, job_description: str) -> dict:
    """Backward-compatible entrypoint for SkillGapAnalyzerAgent."""
    return await default_skill_gap_analyzer.run(resume_text, job_description)
