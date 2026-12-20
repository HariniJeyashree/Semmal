"""Resume Optimizer Agent: ATS-safe one-page rewrite with self-correction loop."""

import re
from typing import Any, Dict, List
from pydantic import BaseModel, Field

from agents.base import BaseAgent
from core.llm_client import generate_completion


class ValidationCounts(BaseModel):
    original_job_count: int = Field(description="Number of distinct job/experience roles in the original resume")
    original_project_count: int = Field(description="Number of distinct projects in the original resume")
    original_cert_award_count: int = Field(description="Number of distinct certifications, awards, or leadership roles in the original resume")
    generated_job_count: int = Field(description="Number of distinct job/experience roles in the generated rewritten resume")
    generated_project_count: int = Field(description="Number of distinct projects in the generated rewritten resume")
    generated_cert_award_count: int = Field(description="Number of distinct certifications, awards, or leadership roles in the generated rewritten resume")


class ResumeOptimization(BaseModel):
    overall_feedback: str = Field(description="High-level feedback on how well the resume matches the JD")
    validation: ValidationCounts = Field(description="Counts of items to ensure no content was deleted")
    rewritten_resume: str = Field(description="The completely re-written resume, fully optimized and tailored for the JD in markdown format.")


class ResumeOptimizerAgent(BaseAgent):
    name = "resume_optimizer"
    schema_cls = ResumeOptimization
    max_validation_retries = 3

    def build_prompt(self, resume_text: str, job_description: str) -> str:
        return f"""
    You are an expert Executive Recruiter and Resume Writer.
    Review the candidate's Resume against the provided Job Description.
    Your goal is to COMPLETELY REWRITE the candidate's resume so that it perfectly aligns with the JD.
    
    CRITICAL FORMATTING RULES (ATS-Safe):
    - Strict Section Order: Name/Contact -> Professional Summary -> Skills -> Experience -> Projects -> Education -> Certifications -> Achievements -> Leadership (only include sections that have real content in the source).
    - Consistent formatting: Use standard markdown headings (`## `) for Sections (e.g., `## Experience`).
    - Job Titles & Companies: MUST be formatted with `### ` (e.g., `### AI Intern, Infosys`). This is critical to prevent visual flattening. Do NOT put the next job as a bullet point.
    - Bullet points ONLY for experience/projects/leadership (action verb + quantifiable result). NO paragraph blocks for experience.
    - NO tables, NO columns, NO icons, and NO text boxes. The content must stay linear and parseable.
    - Use ONE consistent date format and ONE consistent heading hierarchy.
    - NO PLACEHOLDERS: If a field (LinkedIn, GitHub, etc.) is not present, omit it entirely. NEVER output bracketed placeholder text like [Your LinkedIn Profile].
    
    CRITICAL LENGTH AND CONTENT RULES:
    - STRICTLY ONE PAGE A4 SIZE: You MUST condense, summarize, or remove less relevant experiences, older roles, or excessive bullet points to ensure the final resume fits perfectly on a single A4 page. 
    - Prioritize highlighting the experiences, skills, and metrics most relevant to the Job Description.
    - ALWAYS INCLUDE certifications, achievements, and leadership qualities if they exist in the original resume. These are highly valued and must not be dropped.
    
    Original Resume:
    {resume_text}
    
    Job Description:
    {job_description}
    """

    def validate_output(self, parsed_data: Dict[str, Any], *args: Any, **kwargs: Any) -> List[str]:
        errors: List[str] = []
        rewritten = parsed_data.get("rewritten_resume", "")
        if re.search(r"\[.*?\]", rewritten):
            errors.append("You included bracketed placeholders (e.g. [Link] or [Company]). NEVER DO THIS.")

        validation = parsed_data.get("validation", {})
        orig_certs = validation.get("original_cert_award_count", 0)
        gen_certs = validation.get("generated_cert_award_count", 0)
        if gen_certs < orig_certs:
            errors.append(
                f"You deleted {orig_certs - gen_certs} certifications/awards/leadership roles. "
                "You must keep ALL original certifications, achievements, and leadership qualities."
            )
        return errors

    def build_retry_prompt(self, base_prompt: str, errors: List[str], *args: Any, **kwargs: Any) -> str:
        error_msg = " ".join(errors)
        return (
            f"{base_prompt}\n\nCRITICAL ERRORS IN PREVIOUS ATTEMPT:\n{error_msg}\n\n"
            "FIX THIS IMMEDIATELY. REMEMBER TO STRICTLY OPTIMIZE FOR ONE PAGE A4 SIZE BUT "
            "NEVER DROP CERTIFICATIONS, ACHIEVEMENTS, OR LEADERSHIP ROLES."
        )


default_resume_optimizer = ResumeOptimizerAgent(completion_fn=lambda p, s: generate_completion(p, s))


async def optimize_resume(resume_text: str, job_description: str) -> dict:
    """Backward-compatible entrypoint for ResumeOptimizerAgent."""
    return await default_resume_optimizer.run(resume_text, job_description)
