"""
MSGI One — Stage 5 Agentic AI, Gemini Provider, RAG & Observability Tests
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import jwt
import pytest
from fastapi.testclient import TestClient

from src.ai.provider import AIProvider, AIProviderError
from src.ai.rag import InstitutionalDocument, InstitutionalRAGPipeline
from src.core.config import settings
from src.db.session import get_optional_db
from src.main import app


def _make_token(user_id: str, roles: list[str]) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": f"{user_id}@example.msgi.edu",
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=1)).timestamp()),
        "app_metadata": {"roles": roles},
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm="HS256")


def test_gemini_provider_fails_honestly_without_api_key(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    p = AIProvider()
    p.api_key = ""
    with pytest.raises(AIProviderError, match="GEMINI_API_KEY is missing"):
        p.classify_intent_and_entities("Help me find an AI mentor")


def test_gemini_provider_parses_structured_response(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    p = AIProvider()
    fake_resp = MagicMock()
    fake_resp.text = '{"intent": "mentorship", "target_role": "AI Engineer", "country": "Japan", "requires_human_approval": false, "safety_check": "PASS"}'
    fake_client = MagicMock()
    fake_client.models.generate_content.return_value = fake_resp

    with patch("google.genai.Client", return_value=fake_client):
        result = p.classify_intent_and_entities("Find me an AI mentor in Japan")
        assert result["intent"] == "mentorship"
        assert result["country"] == "Japan"
        assert result["safety_check"] == "PASS"


def test_rag_permission_filtering_and_empty_state():
    rag = InstitutionalRAGPipeline()
    empty = rag.retrieve("alumni policy", user_roles=["student"])
    assert empty["grounded"] is False
    assert empty["chunks"] == []

    rag.ingest_document(
        InstitutionalDocument(
            id="doc-admin-only",
            title="Admin Audit Policy",
            content="Confidential administrative verification procedures for alumni records.",
            source_uri="internal://policies/admin-audit",
            allowed_roles=["admin"],
            visibility="restricted",
        )
    )
    rag.ingest_document(
        InstitutionalDocument(
            id="doc-student-handbook",
            title="CareerBridge Handbook",
            content="Students can apply to verified internships and request alumni mentorship.",
            source_uri="internal://policies/careerbridge",
            allowed_roles=["student", "alumni"],
        )
    )

    student_res = rag.retrieve("verification procedures", user_roles=["student"])
    assert student_res["grounded"] is False

    admin_res = rag.retrieve("verification procedures", user_roles=["admin"])
    assert admin_res["grounded"] is True
    assert admin_res["chunks"][0]["document_id"] == "doc-admin-only"


def test_ai_runs_observability_requires_admin_role():
    async def _no_db():
        yield None

    app.dependency_overrides[get_optional_db] = _no_db
    student_headers = {"Authorization": f"Bearer {_make_token('u-stu', ['student'])}"}
    admin_headers = {"Authorization": f"Bearer {_make_token('u-adm', ['admin'])}"}
    try:
        with TestClient(app) as client:
            res_forbidden = client.get("/api/v1/ai/runs", headers=student_headers)
            assert res_forbidden.status_code == 403

            res_ok = client.get("/api/v1/ai/runs", headers=admin_headers)
            assert res_ok.status_code == 200
            assert res_ok.json()["status"] == "success"
    finally:
        app.dependency_overrides.pop(get_optional_db, None)
