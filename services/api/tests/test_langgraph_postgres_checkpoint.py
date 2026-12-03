"""
Real PostgreSQL & SQLite LangGraph checkpoint persistence tests.
Tests PostgresSaver + psycopg_pool.ConnectionPool setup, schema initialization,
HITL interrupt/approval/recovery, no duplicate actions, concurrent execution,
FastAPI lifespan pool shutdown, URL normalization/TLS/pooler params, and SQLite mode.
"""

import os
import sys
import types
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

import src.ai.graph as graph_module
from src.ai.approvals import decide_approval
from src.ai.graph import (
    _normalize_postgres_checkpoint_url,
    build_command_centre_graph,
    close_checkpointer_pool,
    get_default_checkpointer,
)
from src.core.dependencies import AuthenticatedUser


def _load_local_pg_dsn() -> str:
    pw = os.environ.get("LOCAL_PG_PASSWORD", "")
    if not pw:
        env_path = Path(__file__).resolve().parent.parent / ".env.local_pg"
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if line.startswith("LOCAL_PG_PASSWORD="):
                    pw = line.split("=", 1)[1].strip()
                    break
    if not pw:
        pytest.skip("LOCAL_PG_PASSWORD not configured for PostgreSQL checkpoint integration test.")
    return f"postgresql://postgres:{pw}@127.0.0.1:5433/msgi_phase16_test"


def _require_real_psycopg_postgres_saver():
    try:
        import psycopg  # noqa: F401
        from langgraph.checkpoint.postgres import PostgresSaver  # noqa: F401
        from psycopg_pool import ConnectionPool  # noqa: F401
    except ImportError as exc:
        pytest.skip(f"psycopg / PostgresSaver native driver unavailable on this host: {exc}")


def test_real_postgres_checkpoint_persistence_recovery_hitl_and_concurrency(monkeypatch):
    _require_real_psycopg_postgres_saver()
    dsn = _load_local_pg_dsn()
    monkeypatch.setenv("LANGGRAPH_CHECKPOINT_MODE", "postgres")
    monkeypatch.setenv("LANGGRAPH_CHECKPOINT_DB_URL", dsn)
    monkeypatch.setenv("LANGGRAPH_CHECKPOINT_POOL_MAX", "8")
    monkeypatch.setenv("AI_PROVIDER", "deterministic")

    uid_suffix = uuid.uuid4().hex[:8]
    thread_id = f"pg-ckpt-hitl-{uid_suffix}"
    concurrent_tids = [f"pg-ckpt-conc-{uid_suffix}-{i}" for i in range(4)]

    try:
        saver = get_default_checkpointer()
        # Repeated saver.setup() must be idempotent
        saver.setup()

        graph_instance_1 = build_command_centre_graph(saver)
        config = {"configurable": {"thread_id": thread_id}}
        user_id = f"user-student-{uid_suffix}"
        user = AuthenticatedUser(
            id=user_id,
            email=f"student-{uid_suffix}@example.msgi.edu",
            roles=["student"],
            is_verified=True,
        )

        # 1. Single-instance HITL interrupted workflow persisted to PostgreSQL
        state_1 = graph_instance_1.invoke(
            {
                "session_id": thread_id,
                "user_id": user_id,
                "user_roles": ["student"],
                "user_email": user.email,
                "prompt": "Send a mentor request to Kenji Sato for AI Career Pathways",
                "status": "running",
                "action_logs": [],
                "completed_actions": [],
                "evidence": [],
                "total_tokens": 32,
                "latency_ms": 0,
            },
            config=config,
        )
        assert state_1["status"] == "interrupted"
        assert state_1["pending_approval"] is not None
        approval_id = state_1["pending_approval"]["id"]

        # Verify actual PostgreSQL checkpoint tables & persisted rows
        pool_ref = graph_module._PG_CHECKPOINT_POOL
        assert pool_ref is not None
        with pool_ref.connection() as conn:
            mig_ver = conn.execute("SELECT max(v) AS v FROM checkpoint_migrations").fetchone()["v"]
            ckpt_cnt = conn.execute(
                "SELECT count(*) AS cnt FROM checkpoints WHERE thread_id = %s",
                (thread_id,),
            ).fetchone()["cnt"]
            writes_cnt = conn.execute(
                "SELECT count(*) AS cnt FROM checkpoint_writes WHERE thread_id = %s",
                (thread_id,),
            ).fetchone()["cnt"]
        assert mig_ver >= 1
        assert ckpt_cnt >= 1
        assert writes_cnt >= 1

        # 2. Simulated application restart: close pool, open new pool + new compiled graph
        close_checkpointer_pool()
        assert graph_module._PG_CHECKPOINT_POOL is None
        saver_restarted = get_default_checkpointer()
        graph_instance_2 = build_command_centre_graph(saver_restarted)
        recovered = graph_instance_2.get_state(config)
        assert recovered is not None
        assert recovered.values["status"] == "interrupted"
        assert recovered.values["pending_approval"]["id"] == approval_id
        stage_actions = [
            a for a in recovered.values.get("action_logs", [])
            if a.get("action") == "stage_approval_request"
        ]
        assert len(stage_actions) == 1

        # 3. HITL approval resume + idempotency (no duplicate consequential action)
        first_decision = decide_approval(approval_id=approval_id, decision="approved", user=user)
        assert first_decision.status == "approved"
        assert first_decision.execution_result is not None
        second_decision = decide_approval(approval_id=approval_id, decision="approved", user=user)
        assert second_decision.status == "approved"
        assert second_decision.decided_at == first_decision.decided_at

        # 4. Concurrent requests sharing ConnectionPool + PostgresSaver
        def _run_concurrent(idx: int) -> str:
            tid = concurrent_tids[idx]
            out = graph_instance_2.invoke(
                {
                    "session_id": tid,
                    "user_id": f"user-conc-{uid_suffix}-{idx}",
                    "user_roles": ["student"],
                    "user_email": f"student{idx}@example.msgi.edu",
                    "prompt": "Find alumni mentors in Japan",
                    "status": "running",
                    "action_logs": [],
                    "completed_actions": [],
                    "evidence": [],
                    "total_tokens": 20,
                    "latency_ms": 0,
                },
                config={"configurable": {"thread_id": tid}},
            )
            return out["status"]

        with ThreadPoolExecutor(max_workers=4) as executor:
            statuses = list(executor.map(_run_concurrent, range(4)))
        assert statuses == ["completed", "completed", "completed", "completed"]

        with graph_module._PG_CHECKPOINT_POOL.connection() as conn:
            conc_rows = conn.execute(
                "SELECT count(DISTINCT thread_id) AS cnt FROM checkpoints WHERE thread_id = ANY(%s)",
                (concurrent_tids,),
            ).fetchone()["cnt"]
        assert conc_rows == 4
    finally:
        # Clean up test checkpoint rows and close pool
        if graph_module._PG_CHECKPOINT_POOL is not None:
            all_tids = [thread_id, *concurrent_tids]
            with graph_module._PG_CHECKPOINT_POOL.connection() as conn:
                conn.execute("DELETE FROM checkpoint_writes WHERE thread_id = ANY(%s)", (all_tids,))
                conn.execute("DELETE FROM checkpoint_blobs WHERE thread_id = ANY(%s)", (all_tids,))
                conn.execute("DELETE FROM checkpoints WHERE thread_id = ANY(%s)", (all_tids,))
        close_checkpointer_pool()


def test_fastapi_lifespan_closes_postgres_checkpoint_pool_once(monkeypatch):
    _require_real_psycopg_postgres_saver()
    dsn = _load_local_pg_dsn()
    monkeypatch.setenv("LANGGRAPH_CHECKPOINT_MODE", "postgres")
    monkeypatch.setenv("LANGGRAPH_CHECKPOINT_DB_URL", dsn)

    from src.main import app

    get_default_checkpointer()
    pool_ref = graph_module._PG_CHECKPOINT_POOL
    assert pool_ref is not None
    assert pool_ref.closed is False

    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200

    assert pool_ref.closed is True
    assert graph_module._PG_CHECKPOINT_POOL is None
    # Second close call must be a safe no-op
    close_checkpointer_pool()


def test_postgres_url_normalization_preserves_tls_and_pooler_params():
    asyncpg_tls = "postgresql+asyncpg://u:p@db.example.supabase.co:6543/postgres?sslmode=require&connect_timeout=10"
    assert (
        _normalize_postgres_checkpoint_url(asyncpg_tls)
        == "postgresql://u:p@db.example.supabase.co:6543/postgres?sslmode=require&connect_timeout=10"
    )
    assert (
        _normalize_postgres_checkpoint_url("postgres://u:p@host:5432/db?sslmode=verify-full")
        == "postgresql://u:p@host:5432/db?sslmode=verify-full"
    )


def test_postgres_pooler_options_configure_prepare_threshold_zero(monkeypatch):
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
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:pw@aws-0.pooler.supabase.com:6543/postgres?sslmode=require",
    )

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
    kwargs = fake_pool_cls.call_args.kwargs
    assert kwargs["conninfo"].startswith("postgresql://postgres:pw@aws-0.pooler.supabase.com:6543/postgres?sslmode=require")
    assert kwargs["kwargs"]["prepare_threshold"] == 0
    assert kwargs["kwargs"]["autocommit"] is True
    fake_saver.setup.assert_called_once()
    graph_module._PG_CHECKPOINT_POOL = None


def test_sqlite_checkpoint_mode_persists_across_graph_rebuild(monkeypatch):
    monkeypatch.setenv("LANGGRAPH_CHECKPOINT_MODE", "sqlite")
    monkeypatch.setenv("AI_PROVIDER", "deterministic")

    saver_1 = get_default_checkpointer()
    graph_1 = build_command_centre_graph(saver_1)
    tid = f"sqlite-ckpt-recovery-{uuid.uuid4().hex[:8]}"
    cfg = {"configurable": {"thread_id": tid}}

    out = graph_1.invoke(
        {
            "session_id": tid,
            "user_id": f"user-sqlite-{uuid.uuid4().hex[:8]}",
            "user_roles": ["student"],
            "user_email": "student@example.msgi.edu",
            "prompt": "Send a mentor request to Kenji Sato for AI Career Pathways",
            "status": "running",
            "action_logs": [],
            "completed_actions": [],
            "evidence": [],
            "total_tokens": 32,
            "latency_ms": 0,
        },
        config=cfg,
    )
    assert out["status"] == "interrupted"
    approval_id = out["pending_approval"]["id"]

    # Rebuild graph with fresh SQLite checkpointer and verify recovery
    saver_2 = get_default_checkpointer()
    graph_2 = build_command_centre_graph(saver_2)
    recovered = graph_2.get_state(cfg)
    assert recovered is not None
    assert recovered.values["status"] == "interrupted"
    assert recovered.values["pending_approval"]["id"] == approval_id
