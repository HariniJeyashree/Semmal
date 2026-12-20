"""Job Finder Agent: recommends target roles and builds live search portal URLs."""

import urllib.parse
from typing import Any, Dict, List
from pydantic import BaseModel, Field

from agents.base import BaseAgent
from core.llm_client import generate_completion


class JobPortalLink(BaseModel):
    portal_name: str = Field(description="Name of the job board (e.g., LinkedIn, Indeed)")
    url: str = Field(description="The pre-filled search URL")
    message: str = Field(description="A message explaining that direct integration is unavailable and they must search manually.")


class TargetRole(BaseModel):
    title: str = Field(description="A specific job title the candidate should apply for")
    search_keywords: str = Field(description="Keywords to use in search bars")
    match_reasoning: str = Field(description="Why this role fits the candidate")
    links: List[JobPortalLink] = Field(default_factory=list, description="Links to search for this role on job boards")


class JobFinderResult(BaseModel):
    market_insights: str = Field(description="Brief insight into the current market for this profile")
    target_roles: List[TargetRole] = Field(description="Top 3 highly targeted job roles based on the resume")


class JobFinderAgent(BaseAgent):
    name = "job_finder"
    schema_cls = JobFinderResult

    def build_prompt(self, resume_text: str, location: str, experience_level: str) -> str:
        return f"""
    You are an expert Career Coach and Headhunter.
    Review the candidate's Resume. 
    Target Location: {location}
    Target Experience Level: {experience_level}
    
    Based purely on their experience, suggest the top 3 specific job titles they should apply for.
    For each role, provide specific search keywords (e.g., "Frontend Developer React Next.js").
    Provide a brief insight into the market.
    
    DO NOT GENERATE FAKE JOB OPPORTUNITIES. 
    
    Resume:
    {resume_text}
    """

    def post_process(
        self,
        parsed_data: Dict[str, Any],
        provider: str,
        resume_text: str,
        location: str,
        experience_level: str,
    ) -> dict:
        result = super().post_process(parsed_data, provider)
        loc = urllib.parse.quote(location)
        for role in result.get("target_roles", []):
            query = urllib.parse.quote(role.get("search_keywords", ""))
            role["links"] = [
                {
                    "portal_name": "Indeed",
                    "url": f"https://www.indeed.com/jobs?q={query}&l={loc}",
                    "message": "Direct integration unavailable — search manually on Indeed.",
                },
                {
                    "portal_name": "LinkedIn",
                    "url": f"https://www.linkedin.com/jobs/search/?keywords={query}&location={loc}",
                    "message": "Direct integration unavailable — search manually on LinkedIn.",
                },
            ]
        return result


default_job_finder = JobFinderAgent(completion_fn=lambda p, s: generate_completion(p, s))


async def find_jobs(resume_text: str, location: str, experience_level: str) -> dict:
    """Backward-compatible entrypoint for JobFinderAgent."""
    return await default_job_finder.run(resume_text, location, experience_level)
