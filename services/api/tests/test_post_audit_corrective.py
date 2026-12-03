"""
MSGI One — Post-Audit Corrective Verification Suite
Tests:
  - Production AI configuration guard (rejects AI_PROVIDER=deterministic in staging/production)
  - Default model gemini-3.8-flash & provider unavailable status without key
  - All 16 specialist capabilities executed against genuine local PostgreSQL 17.12
  - RBAC enforcement on institutional_intelligence & analytics
  - pgvector availability detection & non-substitution on local PostgreSQL
"""

import json
import uuid
from pathlib import Path
from typing import Dict

import asyncpg
import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.ai.capabilities import CAPABILITY_REGISTRY, execute_capability
from src.ai.provider import AIProvider
from src.ai.rag import rag_pipeline
from src.core.config import Settings
from src.core.dependencies import AuthenticatedUser

ROOT_DIR = Path(__file__).resolve().parents[3]


def _load_local_pg_urls() -> tuple[str, str]:
    env_path = ROOT_DIR / "services" / "api" / ".env.local_pg"
    if not env_path.exists():
        pytest.skip("services/api/.env.local_pg not configured")
    vals: Dict[str, str] = {}
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip()
    host = vals.get("LOCAL_PG_HOST", "127.0.0.1")
    port = vals.get("LOCAL_PG_PORT", "5433")
    user = vals.get("LOCAL_PG_USER", "postgres")
    pw = vals["LOCAL_PG_PASSWORD"]
    db = vals.get("LOCAL_PG_DB", "msgi_phase16_test")
    return (
        f"postgresql+asyncpg://{user}:{pw}@{host}:{port}/{db}",
        f"postgresql://{user}:{pw}@{host}:{port}/{db}",
    )


def test_production_guard_rejects_deterministic_ai():
    # Offline deterministic allowed in development
    dev_cfg = Settings(_env_file=None, ENVIRONMENT="development", AI_PROVIDER="deterministic")
    assert dev_cfg.AI_PROVIDER == "deterministic"
    assert dev_cfg.GEMINI_MODEL == "gemini-3.8-flash"

    # Rejected in staging and production
    for env_name in ("staging", "production"):
        with pytest.raises(ValidationError, match="deterministic fallback is forbidden"):
            Settings(
                ENVIRONMENT=env_name,
                AI_PROVIDER="deterministic",
                USE_IN_MEMORY_FALLBACK=False,
                DATABASE_URL="postgresql+asyncpg://user:pass@db.example.com:5432/postgres",
                SUPABASE_JWT_SECRET="a-strong-non-default-production-secret-32chars",
            )


def test_provider_unavailable_status_and_no_silent_model_fallback(monkeypatch):
    from src.core.config import settings

    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    p = AIProvider(max_retries=0)
    assert p.model_name == "gemini-3.8-flash"
    st = p.get_provider_status()
    assert st["status"] == "unavailable"
    assert st["live_llm_active"] is False
    assert st["live_connectivity_verified"] is False


@pytest.mark.asyncio
async def test_all_16_capabilities_and_pgvector_on_local_postgres():
    assert len(CAPABILITY_REGISTRY) == 16
    sa_url, asyncpg_dsn = _load_local_pg_urls()

    pg_conn = await asyncpg.connect(asyncpg_dsn)
    uid_student = str(uuid.uuid4())
    uid_admin = str(uuid.uuid4())
    try:
        for uid, email, role in [
            (uid_student, "cap.student@example.msgi.edu", "student"),
            (uid_admin, "cap.admin@example.msgi.edu", "admin"),
        ]:
            await pg_conn.execute("DELETE FROM auth.users WHERE email = $1", email)
            await pg_conn.execute(
                "INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES ($1::uuid, $2, $3::jsonb)",
                uid,
                email,
                json.dumps({"first_name": "Cap", "last_name": role.title(), "role": role, "is_verified": True}),
            )

        student = AuthenticatedUser(id=uid_student, email="cap.student@example.msgi.edu", roles=["student"], is_verified=True)
        admin = AuthenticatedUser(id=uid_admin, email="cap.admin@example.msgi.edu", roles=["admin"], is_verified=True)

        engine = create_async_engine(sa_url, future=True)
        session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

        async with session_maker() as db:
            # Verify all 16 capabilities execute cleanly with admin (privileged) and student RBAC blocks admin-only capabilities
            for cap_name in CAPABILITY_REGISTRY:
                out = await execute_capability(cap_name, prompt="AI alumni career mentorship", user=admin, db=db)
                assert out.status == "success", f"{cap_name} failed: {out.error}"

            # Verify RBAC isolation: student cannot run institutional_intelligence or analytics
            for restricted in ("institutional_intelligence", "analytics"):
                denied = await execute_capability(restricted, prompt="admin audit", user=student, db=db)
                assert denied.status == "forbidden"

            # Verify pgvector honest detection (false on Windows EDB without pgvector)
            pgvec_res = await rag_pipeline.retrieve_pgvector_alumni(db=db, query_embedding=[0.0] * 1536, user_roles=["student"])
            assert pgvec_res["pgvector_available"] is False
            assert pgvec_res["grounded"] is False

        await engine.dispose()
    finally:
        await pg_conn.execute("DELETE FROM auth.users WHERE id IN ($1::uuid, $2::uuid)", uid_student, uid_admin)
        await pg_conn.close()
