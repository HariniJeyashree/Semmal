import json
from pydantic import BaseModel, Field
from typing import List
from core.llm_client import generate_completion
import urllib.parse

class RawSkillGap(BaseModel):
    skill: str = Field(description="The missing skill")
    importance: str = Field(description="Why this skill is important for the role (High, Medium, Low)")

class RawSkillGapAnalysis(BaseModel):
    missing_skills: List[RawSkillGap] = Field(description="List of skills required by JD but missing in Resume")
    matching_skills: List[str] = Field(description="List of skills present in both JD and Resume")

class Resource(BaseModel):
    title: str = Field(description="Title of the resource (e.g. course name, docs)")
    url: str = Field(description="URL to the free resource")
    type: str = Field(description="Type of resource (e.g. Course, Video, Documentation)")

class SkillGap(BaseModel):
    skill: str = Field(description="The missing skill")
    importance: str = Field(description="Why this skill is important for the role (High, Medium, Low)")
    resources: List[Resource] = Field(description="2-3 free learning resources for this skill")

class SkillGapAnalysis(BaseModel):
    missing_skills: List[SkillGap] = Field(description="List of skills required by JD but missing in Resume")
    matching_skills: List[str] = Field(description="List of skills present in both JD and Resume")
    llm_provider: str = Field(default="", description="The LLM provider used")


def generate_reliable_resources(skill: str) -> List[dict]:
    """Generates guaranteed-valid search URLs instead of relying on LLM hallucinations."""
    if not skill:
        return []
    
    encoded_skill = urllib.parse.quote(skill)
    encoded_query = urllib.parse.quote(f"{skill} tutorial")
    
    return [
        {
            "title": f"Watch {skill} Tutorials on YouTube",
            "url": f"https://www.youtube.com/results?search_query={encoded_query}",
            "type": "Video"
        },
        {
            "title": f"Search {skill} on FreeCodeCamp",
            "url": f"https://www.freecodecamp.org/news/search/?query={encoded_skill}",
            "type": "Documentation / Article"
        },
        {
            "title": f"Find {skill} Courses on Coursera",
            "url": f"https://www.coursera.org/search?query={encoded_skill}",
            "type": "Course"
        }
    ]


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
    Do NOT generate URLs or resources. Just identify the skills and their importance.
    
    Our internal ML model has already predicted the following exact keyword matches:
    - ML Predicted Matching Skills: {ml_matching}
    - ML Predicted Missing Skills: {ml_missing}
    
    Please combine your own contextual analysis with these ML predictions to form a comprehensive list of missing and matching skills. Include the exact keyword matches predicted by the ML model where appropriate.
    
    Resume:
    {resume_text}
    
    Job Description:
    {job_description}
    """
    
    response = await generate_completion(prompt, RawSkillGapAnalysis)
    raw_data = response["data"]
    
    # Hydrate with reliable programmatic search URLs
    hydrated_missing_skills = []
    
    for missing_skill in raw_data.get("missing_skills", []):
        skill_name = missing_skill.get("skill", "")
        resources = generate_reliable_resources(skill_name)
        
        hydrated_missing_skills.append({
            "skill": skill_name,
            "importance": missing_skill.get("importance", "Medium"),
            "resources": resources
        })
        
    return {
        "missing_skills": hydrated_missing_skills,
        "matching_skills": raw_data.get("matching_skills", []),
        "llm_provider": response["provider"]
    }
