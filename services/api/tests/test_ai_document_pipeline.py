"""
Security and functional tests for AI document upload, signature validation,
size limits, path-traversal prevention, per-user isolation, and grounded analysis.
"""

import io
import zipfile
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from httpx import ASGITransport, AsyncClient

from src.core.config import settings
from src.main import app


def _make_jwt(monkeypatch, user_id: str, email: str, roles: list[str]) -> str:
    monkeypatch.setattr(settings, "JWT_ALGORITHM", "HS256")
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": user_id,
            "email": email,
            "aud": settings.JWT_AUDIENCE,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=1)).timestamp()),
            "app_metadata": {"roles": roles},
        },
        settings.SUPABASE_JWT_SECRET,
        algorithm="HS256",
    )


def _make_docx_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "word/document.xml",
            f'<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>',
        )
    return buf.getvalue()


@pytest.mark.asyncio
async def test_document_upload_analyze_and_per_user_isolation(monkeypatch):
    tok_a = _make_jwt(monkeypatch, user_id="user-doc-a", email="a@example.msgi.edu", roles=["student"])
    tok_b = _make_jwt(monkeypatch, user_id="user-doc-b", email="b@example.msgi.edu", roles=["student"])

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Valid DOCX upload with path traversal in filename -> sanitized to random doc_id
        docx_bytes = _make_docx_bytes("Python FastAPI PostgreSQL LangGraph skills and AI Engineer experience.")
        up_resp = await client.post(
            "/api/v1/ai/documents/upload",
            headers={"Authorization": f"Bearer {tok_a}"},
            files={"file": ("../../etc/resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        assert up_resp.status_code == 200
        doc_meta = up_resp.json()["data"]
        assert doc_meta["document_id"].startswith("doc-")
        assert ".." not in doc_meta["display_name"]
        assert doc_meta["chunk_count"] >= 1

        # 2. Owner can analyze uploaded document
        an_resp = await client.post(
            f"/api/v1/ai/documents/{doc_meta['document_id']}/analyze",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={"prompt": "Summarize my Python and FastAPI skills"},
        )
        assert an_resp.status_code == 200
        assert an_resp.json()["data"]["chunks_used"] >= 1

        # 3. User B cannot access User A's document
        idor_resp = await client.post(
            f"/api/v1/ai/documents/{doc_meta['document_id']}/analyze",
            headers={"Authorization": f"Bearer {tok_b}"},
            json={"prompt": "Steal user A resume"},
        )
        assert idor_resp.status_code == 404


@pytest.mark.asyncio
async def test_document_rejects_invalid_magic_bytes_and_oversized_files(monkeypatch):
    tok = _make_jwt(monkeypatch, user_id="user-doc-sec", email="sec@example.msgi.edu", roles=["student"])

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Executable disguised as .pdf
        bad_pdf = await client.post(
            "/api/v1/ai/documents/upload",
            headers={"Authorization": f"Bearer {tok}"},
            files={"file": ("malware.pdf", b"MZ\x90\x00\x03\x00\x00\x00", "application/pdf")},
        )
        assert bad_pdf.status_code == 400

        # > 2MB file rejected with 413
        big_txt = await client.post(
            "/api/v1/ai/documents/upload",
            headers={"Authorization": f"Bearer {tok}"},
            files={"file": ("huge.txt", b"A" * (2 * 1024 * 1024 + 10), "text/plain")},
        )
        assert big_txt.status_code == 413
