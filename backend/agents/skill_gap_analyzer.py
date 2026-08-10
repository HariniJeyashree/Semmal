import json
from pydantic import BaseModel, Field
from typing import List
from core.llm_client import generate_completion

class Resource(BaseModel):
    title: str = Field(description="Title of the resource (e.g. course name, docs)")
    url: str = Field(description="URL to the free resource")
    type: str = Field(description="Type of resource (e.g. Course, Video, Documentation)")

class SkillGap(BaseModel):
    skill: str = Field(description="The missing skill")
    importance: str = Field(description="Why this skill is important for the role (High, Medium, Low)")
    resources: List[Resource] = Field(description="2-3 free learning resources for this skill. MUST be real, extremely reliable URLs (e.g., official documentation, freecodecamp.org, coursera.org). Do not hallucinate URLs.")

class SkillGapAnalysis(BaseModel):
    missing_skills: List[SkillGap] = Field(description="List of skills required by JD but missing in Resume")
    matching_skills: List[str] = Field(description="List of skills present in both JD and Resume")
    llm_provider: str = Field(default="", description="The LLM provider used")


async def analyze_skill_gap(resume_text: str, job_description: str) -> dict:
    """
    Agent: Skill Gap Analyzer
    Uses unified LLM client to diff resume against JD and fetches real verified learning resources.
    """
    from core.ml_resume_scorer import extract_skills
    
    # Run exact keyword prediction from the ML model
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(job_description)
    
    ml_matching = list(resume_skills & jd_skills)
    ml_missing = list(jd_skills - resume_skills)

    prompt = f"""
    Analyze the following Resume and Job Description.
    Identify technical and soft skills that are required by the JD but missing from the Resume.
    For each missing skill, provide 2-3 links to real, free learning resources (e.g., official documentation, freecodecamp.org tutorials). 
    Do not invent or hallucinate URLs. If you are unsure of an exact course URL, provide a link to the official documentation or a reliable search on a known platform (e.g., https://www.freecodecamp.org/news/search/?query=[skill]).
    
    Our internal ML model has already predicted the following exact keyword matches:
    - ML Predicted Matching Skills: {ml_matching}
    - ML Predicted Missing Skills: {ml_missing}
    
    Please combine your own contextual analysis with these ML predictions to form a comprehensive list of missing and matching skills. Include the exact keyword matches predicted by the ML model where appropriate.
    
    Resume:
    {resume_text}
    
    Job Description:
    {job_description}
    """
    
    response = await generate_completion(prompt, SkillGapAnalysis)
    raw_data = response["data"]
        
    return {
        "missing_skills": raw_data.get("missing_skills", []),
        "matching_skills": raw_data.get("matching_skills", []),
        "llm_provider": response["provider"]
    }
