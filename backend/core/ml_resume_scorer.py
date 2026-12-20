"""Reusable ML-powered ESCO skill extractor and resume-JD match scorer."""

import logging
import os
import re
from functools import lru_cache
from typing import Any, Dict, Optional, Set, Tuple

import joblib
import pandas as pd

MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "resume_match_model.pkl")
SKILLS_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "skills.csv")

logger = logging.getLogger(__name__)


class MLResumeScorer:
    """Encapsulates ESCO taxonomy loading, skill extraction, and ML match scoring."""

    def __init__(self, model_path: str = MODEL_PATH, skills_path: str = SKILLS_PATH) -> None:
        self.model_path = model_path
        self.skills_path = skills_path
        self._model_loaded = False
        self._model: Any = None
        self._skills_loaded = False
        self._skill_set: Set[str] = set()
        self._skill_synonyms: Dict[str, str] = {}

    @staticmethod
    def clean_text(text: str) -> str:
        """Lowercase and normalize alphanumeric spacing for deterministic skill lookup."""
        if not isinstance(text, str):
            return ""
        text = text.lower()
        text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def load_model(self) -> Any:
        """Lazily load and cache the serialized scikit-learn classifier."""
        if not self._model_loaded:
            self._model_loaded = True
            try:
                self._model = joblib.load(self.model_path)
                logger.info("Model loaded successfully from %s", self.model_path)
            except Exception as exc:
                logger.error(
                    "Failed to load ML model from %s. Error: %s - %s",
                    self.model_path,
                    type(exc).__name__,
                    exc,
                )
                logger.warning("Falling back to rule-based/LLM scoring.")
                self._model = None
        return self._model

    def load_skills_data(self) -> Tuple[Set[str], Dict[str, str]]:
        """Lazily load and normalize ESCO canonical skills and synonym mappings."""
        if not self._skills_loaded:
            self._skills_loaded = True
            skill_set: Set[str] = set()
            skill_synonyms: Dict[str, str] = {}
            try:
                skills_df = pd.read_csv(self.skills_path)
                for _, row in skills_df.iterrows():
                    primary = self.clean_text(str(row["PREFERREDLABEL"]))
                    if primary:
                        skill_set.add(primary)
                    if pd.notna(row.get("ALTLABELS", None)):
                        for alt in str(row["ALTLABELS"]).split("\n"):
                            alt_clean = self.clean_text(alt)
                            if alt_clean:
                                skill_synonyms[alt_clean] = primary
                logger.info(
                    "Skills loaded: %d canonical + %d synonyms",
                    len(skill_set),
                    len(skill_synonyms),
                )
            except Exception as exc:
                logger.error(
                    "Failed to load skills data from %s. Error: %s - %s",
                    self.skills_path,
                    type(exc).__name__,
                    exc,
                )
            self._skill_set = skill_set
            self._skill_synonyms = skill_synonyms
        return self._skill_set, self._skill_synonyms

    def extract_skills(self, text: str) -> Set[str]:
        """Extract canonical ESCO skills matched by exact word boundaries or synonyms."""
        skill_set, skill_synonyms = self.load_skills_data()
        found: Set[str] = set()
        text_with_spaces = f" {self.clean_text(text)} "

        for skill in skill_set:
            if f" {skill} " in text_with_spaces:
                found.add(skill)

        for alt, canonical in skill_synonyms.items():
            if f" {alt} " in text_with_spaces:
                found.add(canonical)

        return found

    def score_match(self, resume_text: str, jd_text: str) -> int:
        """Blend Gradient Boosting probability and ESCO skill overlap into a 0-100 score."""
        model = self.load_model()
        if model is None:
            logger.warning("Model not loaded. Using default ML prob of 0.5.")
            ml_prob = 0.5
        else:
            try:
                combined = f"{self.clean_text(resume_text)} {self.clean_text(jd_text)}"
                ml_prob = float(model.predict_proba([combined])[0][1])
            except Exception as exc:
                logger.error("Error predicting ML match score: %s", exc)
                ml_prob = 0.5

        resume_skills = self.extract_skills(resume_text)
        jd_skills = self.extract_skills(jd_text)
        skill_score = 1.0 if not jd_skills else len(resume_skills & jd_skills) / len(jd_skills)
        final_score = (ml_prob * 0.5) + (skill_score * 0.5)
        return min(100, max(0, int(final_score * 100)))


default_scorer = MLResumeScorer()


def clean_text(text: str) -> str:
    return MLResumeScorer.clean_text(text)


@lru_cache(maxsize=1)
def get_ml_model():
    return default_scorer.load_model()


@lru_cache(maxsize=1)
def get_skills_data() -> Tuple[Set[str], Dict[str, str]]:
    return default_scorer.load_skills_data()


def extract_skills(text: str) -> Set[str]:
    return default_scorer.extract_skills(text)


def ml_match_score(resume_text: str, jd_text: str) -> float:
    return default_scorer.score_match(resume_text, jd_text)
