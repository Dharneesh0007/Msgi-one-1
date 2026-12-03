"""
MSGI One — Live Gemini Acceptance Test Suite (Granular Criteria)
Runs ONLY when LIVE_GEMINI_ACCEPTANCE=1 is set. Uses configured services/api/.env
for Gemini credentials and local PostgreSQL 17.12 (services/api/.env.local_pg) for DB persistence.
Never prints or logs API keys and never mutates Supabase staging or production.
"""

import os
import uuid
from pathlib import Path
from typing import Dict
from unittest.mock import MagicMock, patch

import asyncpg
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.ai.capabilities import execute_capability
from src.ai.graph import run_command_centre_async
from src.ai.provider import (
    AIProvider,
    AIProviderConfigError,
    AIProviderError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
    provider,
)
from src.core.config import settings
from src.core.dependencies import AuthenticatedUser
from src.db.models.ai import AgentRun, ApprovalRequest
from src.repositories.ai_repository import AIRepository

ROOT_DIR = Path(__file__).resolve().parents[3]
pytestmark = pytest.mark.skipif(
    os.environ.get("LIVE_GEMINI_ACCEPTANCE") != "1",
    reason="Live Gemini acceptance suite requires LIVE_GEMINI_ACCEPTANCE=1",
)


def _load_local_pg_urls() -> tuple[str, str]:
    env_path = ROOT_DIR / "services" / "api" / ".env.local_pg"
    vals: Dict[str, str] = {}
    for line in env_path.read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip()
    host = vals.get("LOCAL_PG_HOST", "127.0.0.1")
    port = vals.get("LOCAL_PG_PORT", "5433")
    user = vals.get("LOCAL_PG_USER", "postgres")
    pw = vals["LOCAL_PG_PASSWORD"]
    db = vals.get("LOCAL_PG_DB", "msgi_phase16_test")
    assert host in ("127.0.0.1", "localhost")
    return (
        f"postgresql+asyncpg://{user}:{pw}@{host}:{port}/{db}",
        f"postgresql://{user}:{pw}@{host}:{port}/{db}",
    )


def test_01_live_auth_text_and_structured_output():
    expected_model = os.getenv("GEMINI_MODEL") or settings.GEMINI_MODEL
    st = provider.get_provider_status()
    assert st["provider"] == "gemini"
    assert st["gemini_key_configured"] is True
    assert st["model"] == expected_model

    cls_out = provider.classify_intent_and_entities("Find alumni working in Artificial Intelligence in Japan")
    assert cls_out["intent"] in ("alumni", "orchestrator")
    assert cls_out["safety_check"] == "PASS"
    cls_tel = dict(provider.last_telemetry)
    assert provider.live_connectivity_verified is True
    assert cls_tel["total_tokens"] > 0

    synth_text = provider.synthesize_grounded_response(
        prompt="Summarize verified alumni in Japan",
        verified_evidence=[{"source": "Alumni Network", "entities": ["Kenji Sato (Tokyo, AI)"]}],
        deterministic_summary="SHOULD_NOT_BE_USED",
    )
    assert isinstance(synth_text, str) and len(synth_text.strip()) > 10
    assert synth_text != "SHOULD_NOT_BE_USED"
    assert "Kenji Sato" in synth_text
    print(f"\nTEST_01_METRICS: model={expected_model} cls_tokens={cls_tel.get('total_tokens')} cls_latency_ms={cls_tel.get('latency_ms')}")


@pytest.mark.asyncio
async def test_02_pg_readonly_tool_and_multi_capability_workflow():
    expected_model = os.getenv("GEMINI_MODEL") or settings.GEMINI_MODEL
    sa_url, asyncpg_dsn = _load_local_pg_urls()
    pg_conn = await asyncpg.connect(asyncpg_dsn)
    uid = str(uuid.uuid4())
    try:
        await pg_conn.execute("DELETE FROM auth.users WHERE email = 'live.gemini.wf@example.msgi.edu'")
        await pg_conn.execute(
            "INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES ($1::uuid, 'live.gemini.wf@example.msgi.edu', '{\"first_name\":\"Live\",\"last_name\":\"Workflow\",\"role\":\"student\",\"is_verified\":true}'::jsonb)",
            uid,
        )
        user = AuthenticatedUser(id=uid, email="live.gemini.wf@example.msgi.edu", roles=["student"], is_verified=True)
        engine = create_async_engine(sa_url, future=True)
        sm = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
        async with sm() as db:
            cap_out = await execute_capability("alumni_discovery", prompt="Find alumni in Japan", user=user, db=db)
            assert cap_out.status == "success"
            assert cap_out.data_source == "postgresql"

            state = await run_command_centre_async(
                prompt="Find alumni in Japan, analyze my AI Engineer skill gap, and recommend learning courses",
                user=user,
                db=db,
            )
            assert state["status"] == "completed", f"error={state.get('error')} summary={state.get('final_summary')}"
            ai_repo = AIRepository(db)
            run = await ai_repo.record_run(user_id=uid, prompt="Multi-capability live Gemini test", state=state)
            await db.commit()

            pg_run_count = await pg_conn.fetchval("SELECT count(*) FROM public.agent_runs WHERE id = $1::uuid", str(run.id))
            pg_act_count = await pg_conn.fetchval("SELECT count(*) FROM public.agent_actions WHERE run_id = $1::uuid", str(run.id))
            assert pg_run_count == 1
            assert pg_act_count >= 2
            saved_run = (await db.execute(select(AgentRun).where(AgentRun.id == run.id))).scalars().first()
            assert saved_run.routing_decision["model_name"] == expected_model
            print(f"\nTEST_02_METRICS: model={expected_model} tokens={state.get('total_tokens')} latency_ms={state.get('latency_ms')} pg_actions={pg_act_count}")
        await engine.dispose()
    finally:
        await pg_conn.execute("DELETE FROM auth.users WHERE id = $1::uuid", uid)
        await pg_conn.close()


@pytest.mark.asyncio
async def test_03_hitl_consequential_action_requires_approval():
    sa_url, asyncpg_dsn = _load_local_pg_urls()
    pg_conn = await asyncpg.connect(asyncpg_dsn)
    uid = str(uuid.uuid4())
    try:
        await pg_conn.execute("DELETE FROM auth.users WHERE email = 'live.gemini.hitl@example.msgi.edu'")
        await pg_conn.execute(
            "INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES ($1::uuid, 'live.gemini.hitl@example.msgi.edu', '{\"first_name\":\"Live\",\"last_name\":\"HITL\",\"role\":\"student\",\"is_verified\":true}'::jsonb)",
            uid,
        )
        user = AuthenticatedUser(id=uid, email="live.gemini.hitl@example.msgi.edu", roles=["student"], is_verified=True)
        engine = create_async_engine(sa_url, future=True)
        sm = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
        async with sm() as db:
            hitl_state = await run_command_centre_async(
                prompt="Send a mentor request to Kenji Sato for AI Career Pathways",
                user=user,
                db=db,
            )
            assert hitl_state["status"] == "interrupted", f"error={hitl_state.get('error')} status={hitl_state.get('status')}"
            assert hitl_state["pending_approval"] is not None
            ai_repo = AIRepository(db)
            hitl_run = await ai_repo.record_run(user_id=uid, prompt="HITL live Gemini test", state=hitl_state)
            await db.commit()
            saved_appr = (await db.execute(select(ApprovalRequest).where(ApprovalRequest.run_id == hitl_run.id))).scalars().first()
            assert saved_appr is not None and saved_appr.status == "pending"
            mentor_req_count = await pg_conn.fetchval("SELECT count(*) FROM public.mentor_requests WHERE student_id = $1::uuid", uid)
            assert mentor_req_count == 0
            print(f"\nTEST_03_METRICS: hitl_status={hitl_state['status']} approval_status={saved_appr.status} mentor_requests_mutated={mentor_req_count}")
        await engine.dispose()
    finally:
        await pg_conn.execute("DELETE FROM auth.users WHERE id = $1::uuid", uid)
        await pg_conn.close()


def test_04_error_handling_and_no_fallback():
    bad_provider = AIProvider(max_retries=0)
    bad_provider.api_key = "invalid-key-should-fail"
    with pytest.raises(AIProviderError):
        bad_provider.classify_intent_and_entities("Find alumni in Japan")

    missing_provider = AIProvider(max_retries=0)
    missing_provider.api_key = ""
    with pytest.raises(AIProviderConfigError):
        missing_provider.classify_intent_and_entities("Find alumni in Japan")

    rl_provider = AIProvider(max_retries=0)
    rl_client = MagicMock()
    rl_client.models.generate_content.side_effect = RuntimeError("429 Too Many Requests")
    with patch.object(rl_provider, "_build_client", return_value=(rl_client, MagicMock())):
        with pytest.raises(AIProviderRateLimitError):
            rl_provider.classify_intent_and_entities("rate limit check")

    to_provider = AIProvider(max_retries=0)
    to_client = MagicMock()
    to_client.models.generate_content.side_effect = RuntimeError("504 DEADLINE_EXCEEDED: timed out")
    with patch.object(to_provider, "_build_client", return_value=(to_client, MagicMock())):
        with pytest.raises(AIProviderTimeoutError):
            to_provider.classify_intent_and_entities("timeout check")
