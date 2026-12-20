"""
Comprehensive OOP reusability and edge-case tests for Semmal backend & PWA APIs.
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Type
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlmodel import Session, SQLModel, create_engine

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from agents.base import BaseAgent
from core.db import DatabaseManager, get_session
from core.limiter import limiter
from core.llm_client import (
    BaseLLMProvider,
    LLMTelemetryTracker,
    ResilientLLMClient,
    RetryPolicy,
)
from core.ml_resume_scorer import MLResumeScorer
from core.pdf_generator import ResumePDFBuilder
from core.security import SecurityManager
from core.vector_store import SessionVectorStore
from main import app


@pytest.fixture(scope="module")
def isolated_client():
    limiter._storage.reset()
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)

    def override_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    limiter._storage.reset()
    engine.dispose()
    if os.path.exists(db_path):
        os.remove(db_path)


MINIMAL_PDF = (
    b"%PDF-1.1\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj\n"
    b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Resources<<>>>>endobj\n"
    b"xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000052 00000 n \n0000000101 00000 n \n"
    b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n178\n%%EOF"
)


# ---------------------------------------------------------------------------
# 1. Auth, Onboarding & Account Lifecycle Edge Cases
# ---------------------------------------------------------------------------
def test_auth_normalization_onboarding_and_password_lifecycle(isolated_client: TestClient):
    # Case-insensitive email registration + duplicate check
    reg = isolated_client.post(
        "/api/v1/auth/register",
        json={"email": "EdgeUser@Example.COM", "password": "Password123!", "full_name": "  Priya  "},
    )
    assert reg.status_code == 200
    reg_data = reg.json()
    assert reg_data["email"] == "edgeuser@example.com"
    assert reg_data["full_name"] == "Priya"
    assert reg_data["onboarding_completed"] is False
    assert reg_data["role_mode"] == "candidate"

    dup = isolated_client.post(
        "/api/v1/auth/register",
        json={"email": "edgeuser@example.com", "password": "Password123!"},
    )
    assert dup.status_code == 400

    # Login with uppercase variant succeeds
    login_res = isolated_client.post(
        "/api/v1/auth/login",
        data={"username": "EDGEUSER@example.com", "password": "Password123!"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Refresh token endpoint works using cookie set by login
    refresh_res = isolated_client.post("/api/v1/auth/refresh")
    assert refresh_res.status_code == 200
    assert "access_token" in refresh_res.json()

    # Invalid onboarding role_mode rejected (422)
    bad_onb = isolated_client.patch(
        "/api/v1/auth/onboarding",
        headers=headers,
        json={"role_mode": "admin", "experience_level": "Senior"},
    )
    assert bad_onb.status_code == 422

    # Valid onboarding update persists
    ok_onb = isolated_client.patch(
        "/api/v1/auth/onboarding",
        headers=headers,
        json={
            "full_name": "Priya Sharma",
            "role_mode": "recruiter",
            "target_role": "Applied AI Engineer",
            "experience_level": "Senior",
            "onboarding_completed": True,
        },
    )
    assert ok_onb.status_code == 200
    updated = ok_onb.json()
    assert updated["onboarding_completed"] is True
    assert updated["role_mode"] == "recruiter"
    assert updated["target_role"] == "Applied AI Engineer"

    me = isolated_client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["full_name"] == "Priya Sharma"

    # Change password edge cases
    wrong_pw = isolated_client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"old_password": "WrongPassword!", "new_password": "NewPassword123!"},
    )
    assert wrong_pw.status_code == 400

    good_pw = isolated_client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"old_password": "Password123!", "new_password": "NewPassword123!"},
    )
    assert good_pw.status_code == 200

    # Logout & delete account cleanly
    assert isolated_client.post("/api/v1/auth/logout").status_code == 200
    assert isolated_client.post("/api/v1/auth/refresh").status_code == 401
    assert isolated_client.delete("/api/v1/auth/account", headers=headers).status_code == 200


# ---------------------------------------------------------------------------
# 2. Upload Validation & PDF Export Edge Cases
# ---------------------------------------------------------------------------
def test_upload_validation_and_pdf_export_edge_cases(isolated_client: TestClient):
    isolated_client.post(
        "/api/v1/auth/register",
        json={"email": "pdf_edge@example.com", "password": "Password123!"},
    )
    token = isolated_client.post(
        "/api/v1/auth/login",
        data={"username": "pdf_edge@example.com", "password": "Password123!"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Reject non-PDF extension
    bad_ext = isolated_client.post(
        "/api/v1/skill-gap",
        headers=headers,
        data={"job_description": "Python FastAPI"},
        files=[("files", ("resume.txt", b"hello", "text/plain"))],
    )
    assert bad_ext.status_code == 400

    # Reject empty 0-byte PDF
    empty_pdf = isolated_client.post(
        "/api/v1/skill-gap",
        headers=headers,
        data={"job_description": "Python FastAPI"},
        files=[("files", ("empty.PDF", b"", "application/pdf"))],
    )
    assert empty_pdf.status_code == 400

    # Reject blank job description
    blank_jd = isolated_client.post(
        "/api/v1/analyze",
        headers=headers,
        data={"job_description": "   \n  "},
        files=[("files", ("cv.PDF", MINIMAL_PDF, "application/pdf"))],
    )
    assert blank_jd.status_code == 400

    # Reject >10MB oversized file with 413
    oversized = b"%PDF-1.4\n" + b"0" * (10 * 1024 * 1024 + 16)
    too_big = isolated_client.post(
        "/api/v1/optimize",
        headers=headers,
        data={"job_description": "Python Engineer"},
        files=[("files", ("huge.pdf", oversized, "application/pdf"))],
    )
    assert too_big.status_code == 413

    # Uppercase .PDF accepted when readable
    with (
        patch("api.routes.extract_text_from_pdf", return_value="Python FastAPI SQL"),
        patch(
            "agents.skill_gap_analyzer.generate_completion",
            return_value={"provider": "mock", "data": {"missing_skills": [], "matching_skills": ["Python"]}},
        ),
    ):
        ok_upper = isolated_client.post(
            "/api/v1/skill-gap",
            headers=headers,
            data={"job_description": "Python Engineer"},
            files=[("files", ("RESUME.PDF", MINIMAL_PDF, "application/pdf"))],
        )
        assert ok_upper.status_code == 200

    # PDF export rejects empty markdown
    empty_export = isolated_client.post(
        "/api/v1/export/pdf",
        headers=headers,
        json={"markdown": "   "},
    )
    assert empty_export.status_code == 400

    # PDF export succeeds with Unicode smart punctuation and produces valid PDF bytes
    valid_export = isolated_client.post(
        "/api/v1/export/pdf",
        headers=headers,
        json={
            "markdown": "# Priya Sharma\npriya@example.com | Bengaluru\n## Experience\n### Engineer — Semmal\n- Built “ATS-safe” pipelines • 99% uptime 🚀"
        },
    )
    assert valid_export.status_code == 200
    assert valid_export.headers["content-type"] == "application/pdf"
    assert valid_export.content.startswith(b"%PDF-")


# ---------------------------------------------------------------------------
# 3. Reusable OOP Component Unit Tests (Usable in Other Projects)
# ---------------------------------------------------------------------------
class _DemoOut(BaseModel):
    answer: str


class _PrimaryFailingProvider(BaseLLMProvider):
    name = "primary_demo"
    model_name = "demo-1"

    def is_available(self) -> bool:
        return True

    async def generate_structured(self, prompt: str, schema: Type[BaseModel], retry_policy: RetryPolicy, telemetry: LLMTelemetryTracker):
        raise ValueError("Simulated schema/parse error")


class _FallbackSuccessProvider(BaseLLMProvider):
    name = "fallback_demo"
    model_name = "demo-2"

    def is_available(self) -> bool:
        return True

    async def generate_structured(self, prompt: str, schema: Type[BaseModel], retry_policy: RetryPolicy, telemetry: LLMTelemetryTracker):
        return schema(answer=f"ok:{len(prompt)}"), 12


class _DemoSelfCorrectingAgent(BaseAgent):
    name = "demo_agent"
    schema_cls = _DemoOut
    max_validation_retries = 2

    def build_prompt(self, topic: str) -> str:
        return f"Explain {topic}"

    def validate_output(self, parsed_data: Dict[str, Any], *args: Any, **kwargs: Any) -> List[str]:
        if "BAD" in parsed_data.get("answer", ""):
            return ["Contains forbidden token BAD"]
        return []


def test_reusable_oop_components():
    # 1. Standalone ResilientLLMClient with custom providers
    client = ResilientLLMClient(
        primary=_PrimaryFailingProvider(),
        fallback=_FallbackSuccessProvider(),
        telemetry=LLMTelemetryTracker(),
    )
    res = asyncio.run(client.generate_completion("hello world", _DemoOut))
    assert res["provider"] == "fallback_demo"
    assert res["data"]["answer"].startswith("ok:")

    # 2. BaseAgent validation retry loop
    calls = {"n": 0}

    async def fake_completion(prompt: str, schema):
        calls["n"] += 1
        return {"provider": "mock", "data": {"answer": "BAD" if calls["n"] == 1 else "GOOD"}}

    agent = _DemoSelfCorrectingAgent(completion_fn=fake_completion)
    agent_out = asyncio.run(agent.run("OOP"))
    assert calls["n"] == 2
    assert agent_out["answer"] == "GOOD"

    # 3. Standalone SessionVectorStore with custom project prefix
    store = SessionVectorStore(prefix="custom_app")
    store.delete_collection("s1")
    store.upsert_document("s1", "doc1", "Kubernetes Docker Terraform Helm deployment")
    hits = store.query("s1", "Kubernetes Helm", top_k=1)
    assert len(hits) == 1
    assert "Kubernetes" in hits[0]["document"]
    store.delete_collection("s1")

    # 4. Standalone SecurityManager
    sec = SecurityManager(secret_key="unit-test-secret", access_token_expire_minutes=5)
    hashed = sec.get_password_hash("MySecret!23")
    assert sec.verify_password("MySecret!23", hashed)
    assert not sec.verify_password("", hashed)
    tok = sec.create_access_token("user-42")
    assert sec.decode_token(tok, expected_type="access")["sub"] == "user-42"
    with pytest.raises(ValueError):
        sec.decode_token(tok, expected_type="refresh")

    # 5. DatabaseManager URL normalization
    assert DatabaseManager.normalize_database_url(None) == "sqlite:///./ai_recruiter.db"
    assert DatabaseManager.normalize_database_url("postgres://u:p@h/db").startswith("postgresql+psycopg2://")

    # 6. MLResumeScorer & ResumePDFBuilder edge cases
    scorer = MLResumeScorer()
    assert scorer.clean_text(None) == ""  # type: ignore[arg-type]
    assert 0 <= scorer.score_match("", "") <= 100
    with pytest.raises(ValueError):
        ResumePDFBuilder().build("   ")
