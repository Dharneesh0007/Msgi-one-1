"""
Targeted regression tests for mentorship_agent_node (live Gemini KeyError fix)
and LangGraph PostgreSQL checkpoint persistence configuration.
"""

import sys
import types
import uuid
from unittest.mock import MagicMock, patch

import pytest

from src.ai.agents.mentorship import mentorship_agent_node
from src.ai.graph import _normalize_postgres_checkpoint_url, get_default_checkpointer
from src.ai.provider import AIProviderError


def _base_state(prompt: str = "Send a mentor request to Kenji Sato for AI Career Pathways") -> dict:
    uid = uuid.uuid4().hex[:8]
    return {
        "session_id": f"sess-reg-{uid}",
        "user_id": f"user-student-{uid}",
        "user_roles": ["student"],
        "user_email": "student@example.msgi.edu",
        "prompt": prompt,
        "target_role": "AI Engineer",
        "evidence": [],
        "action_logs": [],
    }


def _hitl_analysis(**overrides):
    base = {
        "intent": "mentorship",
        "requires_human_approval": True,
        "action_type": "send_mentor_request",
        "target_entity_id": "mentor-kenji-001",
        "target_entity_name": "Kenji Sato",
    }
    base.update(overrides)
    return base


def test_mentorship_postgres_record_with_id_and_missing_target_id():
    pg_mentors = [{"id": "uuid-mentor-111", "full_name": "Kenji Sato", "user_id": "uuid-user-kenji"}]
    with (
        patch("src.ai.agents.mentorship.find_recommended_mentors", return_value=pg_mentors),
        patch(
            "src.ai.agents.mentorship.provider.classify_intent_and_entities",
            return_value=_hitl_analysis(target_entity_id=None, target_entity_name=None),
        ),
    ):
        out = mentorship_agent_node(_base_state())
    assert out["status"] == "interrupted"
    assert out["pending_approval"]["target_entity_id"] == "uuid-mentor-111"
    assert out["pending_approval"]["target_entity_name"] == "Kenji Sato"
    assert out["pending_approval"]["action_payload"]["mentor_user_id"] == "uuid-user-kenji"


def test_mentorship_legacy_record_with_mentor_id():
    legacy_mentors = [{"mentor_id": "mentor-legacy-009", "full_name": "Ananya Iyer"}]
    with (
        patch("src.ai.agents.mentorship.find_recommended_mentors", return_value=legacy_mentors),
        patch(
            "src.ai.agents.mentorship.provider.classify_intent_and_entities",
            return_value=_hitl_analysis(target_entity_id="", target_entity_name=""),
        ),
    ):
        out = mentorship_agent_node(_base_state())
    assert out["status"] == "interrupted"
    assert out["pending_approval"]["target_entity_id"] == "mentor-legacy-009"
    assert out["pending_approval"]["target_entity_name"] == "Ananya Iyer"
    assert out["pending_approval"]["action_payload"]["mentor_user_id"] == "user-ananya-002"


def test_mentorship_empty_mentor_result_hitl_fallback():
    with (
        patch("src.ai.agents.mentorship.find_recommended_mentors", return_value=[]),
        patch(
            "src.ai.agents.mentorship.provider.classify_intent_and_entities",
            return_value=_hitl_analysis(target_entity_id=None, target_entity_name=None),
        ),
    ):
        out = mentorship_agent_node(_base_state())
    assert out["status"] == "interrupted"
    assert out["pending_approval"]["target_entity_id"] == "mentor-kenji-001"
    assert out["pending_approval"]["target_entity_name"] == "Kenji Sato"


def test_mentorship_null_optional_fields():
    null_mentors = [{"id": None, "mentor_id": None, "full_name": None, "user_id": None}]
    with (
        patch("src.ai.agents.mentorship.find_recommended_mentors", return_value=null_mentors),
        patch(
            "src.ai.agents.mentorship.provider.classify_intent_and_entities",
            return_value=_hitl_analysis(target_entity_id=None, target_entity_name=None),
        ),
    ):
        out = mentorship_agent_node(_base_state())
    assert out["status"] == "interrupted"
    assert out["pending_approval"]["target_entity_id"] == "mentor-kenji-001"
    assert out["pending_approval"]["target_entity_name"] == "Kenji Sato"
    assert out["pending_approval"]["action_payload"]["mentor_user_id"] == "user-kenji-001"


def test_mentorship_multiple_matching_mentors():
    mentors = [
        {"id": "m-1", "full_name": "Kenji Sato", "user_id": "u-1"},
        {"id": "m-2", "full_name": "Ananya Iyer", "user_id": "u-2"},
    ]
    with (
        patch("src.ai.agents.mentorship.find_recommended_mentors", return_value=mentors),
        patch(
            "src.ai.agents.mentorship.provider.classify_intent_and_entities",
            return_value=_hitl_analysis(target_entity_id=None, target_entity_name=None),
        ),
    ):
        out = mentorship_agent_node(_base_state())
    assert len(out["recommended_mentors"]) == 2
    assert out["evidence"][0]["mentor_ids"] == ["m-1", "m-2"]
    assert out["pending_approval"]["target_entity_id"] == "m-1"


def test_mentorship_invalid_structured_output_or_provider_error():
    # Missing optional keys in structured output does not crash
    with (
        patch("src.ai.agents.mentorship.find_recommended_mentors", return_value=[]),
        patch("src.ai.agents.mentorship.provider.classify_intent_and_entities", return_value={}),
    ):
        out = mentorship_agent_node(_base_state("Find a mentor"))
    assert out.get("pending_approval") is None

    # AIProviderError propagates cleanly without silent fallback
    with (
        patch("src.ai.agents.mentorship.find_recommended_mentors", return_value=[]),
        patch(
            "src.ai.agents.mentorship.provider.classify_intent_and_entities",
            side_effect=AIProviderError("malformed_json", "Invalid structured output"),
        ),
        pytest.raises(AIProviderError),
    ):
        mentorship_agent_node(_base_state())


def test_mentorship_no_result_non_hitl_behavior():
    with (
        patch("src.ai.agents.mentorship.find_recommended_mentors", return_value=[]),
        patch(
            "src.ai.agents.mentorship.provider.classify_intent_and_entities",
            return_value={"intent": "mentorship", "requires_human_approval": False},
        ),
    ):
        out = mentorship_agent_node(_base_state("List mentors in Antarctica"))
    assert out["recommended_mentors"] == []
    assert out["evidence"][0]["count"] == 0
    assert out.get("pending_approval") is None


@pytest.mark.asyncio
async def test_mentorship_unauthorized_access_rejected():
    from httpx import ASGITransport, AsyncClient
    from src.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp_post = await client.post("/api/v1/mentor-requests", json={"mentor_id": "m-1", "topic": "AI"})
        resp_get = await client.get("/api/v1/mentors")
    assert resp_post.status_code in (401, 403)
    assert resp_get.status_code in (401, 403)


def test_postgres_checkpoint_url_normalization():
    assert _normalize_postgres_checkpoint_url("postgresql+asyncpg://u:p@h:5432/db") == "postgresql://u:p@h:5432/db"
    assert _normalize_postgres_checkpoint_url("postgresql+psycopg://u:p@h:5432/db") == "postgresql://u:p@h:5432/db"
    assert _normalize_postgres_checkpoint_url("postgres://u:p@h:5432/db") == "postgresql://u:p@h:5432/db"
    assert _normalize_postgres_checkpoint_url("postgresql://u:p@h:5432/db") == "postgresql://u:p@h:5432/db"


def test_postgres_checkpointer_uses_connection_pool_and_setup(monkeypatch):
    fake_pool = MagicMock()
    fake_pool_cls = MagicMock(return_value=fake_pool)
    fake_saver = MagicMock()
    fake_saver_cls = MagicMock(return_value=fake_saver)

    fake_pg_mod = types.ModuleType("langgraph.checkpoint.postgres")
    fake_pg_mod.PostgresSaver = fake_saver_cls
    fake_psycopg_rows = types.ModuleType("psycopg.rows")
    fake_psycopg_rows.dict_row = object()
    fake_psycopg_pool = types.ModuleType("psycopg_pool")
    fake_psycopg_pool.ConnectionPool = fake_pool_cls

    monkeypatch.setenv("LANGGRAPH_CHECKPOINT_MODE", "postgres")
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://postgres:pw@127.0.0.1:5433/msgi")
    monkeypatch.setenv("LANGGRAPH_CHECKPOINT_POOL_MAX", "12")

    with patch.dict(
        sys.modules,
        {
            "langgraph.checkpoint.postgres": fake_pg_mod,
            "psycopg.rows": fake_psycopg_rows,
            "psycopg_pool": fake_psycopg_pool,
        },
    ):
        saver = get_default_checkpointer()

    assert saver is fake_saver
    fake_pool_cls.assert_called_once()
    call_kwargs = fake_pool_cls.call_args.kwargs
    assert call_kwargs["conninfo"] == "postgresql://postgres:pw@127.0.0.1:5433/msgi"
    assert call_kwargs["min_size"] == 1
    assert call_kwargs["max_size"] == 12
    assert call_kwargs["kwargs"]["autocommit"] is True
    assert call_kwargs["kwargs"]["prepare_threshold"] == 0
    assert call_kwargs["open"] is True
    fake_saver_cls.assert_called_once_with(fake_pool)
    fake_saver.setup.assert_called_once()
