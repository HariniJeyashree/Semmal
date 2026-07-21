import os
import re
import joblib
import pandas as pd
import logging

MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "resume_match_model.pkl")
SKILLS_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "skills.csv")

try:
    model = joblib.load(MODEL_PATH)
    model_loaded = True
    logging.info(f"Model loaded from {MODEL_PATH}")
except FileNotFoundError:
    model = None
    model_loaded = False
    logging.warning(f"WARNING: Model not found at {MODEL_PATH}.")

SKILL_SET = set()
SKILL_SYNONYMS = {}

try:
    skills_df = pd.read_csv(SKILLS_PATH)
    for _, row in skills_df.iterrows():
        primary = str(row["PREFERREDLABEL"]).lower().strip()
        SKILL_SET.add(primary)
        if pd.notna(row.get("ALTLABELS", None)):
            for alt in str(row["ALTLABELS"]).split("\n"):
                alt = alt.lower().strip()
                if alt:
                    SKILL_SYNONYMS[alt] = primary
    logging.info(f"Skills loaded: {len(SKILL_SET)} canonical + {len(SKILL_SYNONYMS)} synonyms")
except FileNotFoundError:
    logging.warning(f"WARNING: skills.csv not found at {SKILLS_PATH}.")

def clean_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = text.lower()
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def extract_skills(text: str) -> set[str]:
    found = set()
    cleaned_text = clean_text(text)
    
    # We want exact keyword matches. Ensure we match whole words.
    text_with_spaces = f" {cleaned_text} "

    # Pass 1: direct canonical match
    for skill in SKILL_SET:
        if f" {skill} " in text_with_spaces:
            found.add(skill)

    # Pass 2: synonym mapping
    for alt, canonical in SKILL_SYNONYMS.items():
        if f" {alt} " in text_with_spaces:
            found.add(canonical)

    return found

def ml_match_score(resume_text: str, jd_text: str) -> float:
    if model is None:
        logging.warning("Model not loaded.")
        return 0.0
    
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
