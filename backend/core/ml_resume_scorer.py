import os
import re
import joblib
import pandas as pd
import logging
from functools import lru_cache

MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "resume_match_model.pkl")
SKILLS_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "skills.csv")

def clean_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = text.lower()
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()

@lru_cache(maxsize=1)
def get_ml_model():
    """Lazily load the ML model with robust exception handling."""
    try:
        model = joblib.load(MODEL_PATH)
        logging.info(f"Model loaded successfully from {MODEL_PATH}")
        return model
    except Exception as e:
        # Catch all exceptions including FileNotFoundError, AttributeError, InconsistentVersionWarning etc.
        logging.error(f"Failed to load ML model from {MODEL_PATH}. Error: {type(e).__name__} - {str(e)}")
        logging.warning("Falling back to rule-based/LLM scoring.")
        return None

@lru_cache(maxsize=1)
def get_skills_data() -> tuple[set, dict]:
    """Lazily load and clean skills dataset."""
    skill_set = set()
    skill_synonyms = {}
    try:
        skills_df = pd.read_csv(SKILLS_PATH)
        for _, row in skills_df.iterrows():
            # Clean the canonical label so it matches the cleaned resume text
            primary = clean_text(str(row["PREFERREDLABEL"]))
            if primary:
                skill_set.add(primary)
            
            if pd.notna(row.get("ALTLABELS", None)):
                for alt in str(row["ALTLABELS"]).split("\n"):
                    # Clean the alt label as well
                    alt = clean_text(alt)
                    if alt:
                        skill_synonyms[alt] = primary
        logging.info(f"Skills loaded: {len(skill_set)} canonical + {len(skill_synonyms)} synonyms")
    except Exception as e:
        logging.error(f"Failed to load skills data from {SKILLS_PATH}. Error: {type(e).__name__} - {str(e)}")
    
    return skill_set, skill_synonyms

def extract_skills(text: str) -> set[str]:
    skill_set, skill_synonyms = get_skills_data()
    found = set()
    cleaned_text = clean_text(text)
    
    # We want exact keyword matches. Ensure we match whole words.
    text_with_spaces = f" {cleaned_text} "

    # Pass 1: direct canonical match
    for skill in skill_set:
        if f" {skill} " in text_with_spaces:
            found.add(skill)

    # Pass 2: synonym mapping
    for alt, canonical in skill_synonyms.items():
        if f" {alt} " in text_with_spaces:
            found.add(canonical)

    return found

def ml_match_score(resume_text: str, jd_text: str) -> float:
    model = get_ml_model()
    if model is None:
        logging.warning("Model not loaded. Using default ML prob of 0.5.")
        ml_prob = 0.5
    else:
        try:
            combined = clean_text(resume_text) + " " + clean_text(jd_text)
            ml_prob = model.predict_proba([combined])[0][1]
        except Exception as e:
            logging.error(f"Error predicting: {e}")
            ml_prob = 0.5 

    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)
    
    if not jd_skills:
        skill_score = 1.0
    else:
        skill_score = len(resume_skills & jd_skills) / len(jd_skills)

    final_score = (ml_prob * 0.5) + (skill_score * 0.5)
    return min(100, max(0, int(final_score * 100)))
