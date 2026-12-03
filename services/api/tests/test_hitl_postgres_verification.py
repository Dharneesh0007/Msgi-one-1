"""
MSGI One — Independent HITL LangGraph & PostgreSQL Verification Suite
Tests real LangGraph graph execution, checkpoint persistence, approval/rejection paths,
cross-user 403 bypass protection, idempotency, and PostgreSQL side-effect guarantees
using local PostgreSQL 17.12 and deterministic mode (zero live Gemini calls).
"""

import asyncio
import uuid
from pathlib import Path
from typing import Dict

import asyncpg
import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.ai.graph import (
    build_command_centre_graph,
    command_centre_graph,
    get_default_checkpointer,
    run_command_centre_async,
)
from src.core.dependencies import AuthenticatedUser
from src.db.models.ai import ApprovalRequest
from src.repositories.ai_repository import AIRepository, EventsRepository

ROOT_DIR = Path(__file__).resolve().parents[3]


def _load_local_pg_urls() -> tuple[str, str]:
    env_path = ROOT_DIR / "services" / "api" / ".env.local_pg"
    if not env_path.exists():
        pytest.skip("services/api/.env.local_pg not configured")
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


@pytest.mark.asyncio
async def test_hitl_langgraph_checkpoint_approval_rejection_and_idempotency(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "deterministic")
    sa_url, asyncpg_dsn = _load_local_pg_urls()
    pg_conn = await asyncpg.connect(asyncpg_dsn)

    student_id = str(uuid.uuid4())
    other_id = str(uuid.uuid4())
    mentor_user_id = str(uuid.uuid4())
    mentor_profile_id = str(uuid.uuid4())
    alumni_profile_id = str(uuid.uuid4())
    event_id = str(uuid.uuid4())

    try:
        for email in ("hitl.student@example.msgi.edu", "hitl.other@example.msgi.edu", "hitl.mentor@example.msgi.edu"):
            await pg_conn.execute("DELETE FROM auth.users WHERE email = $1", email)

        await pg_conn.execute(
            "INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES ($1::uuid, 'hitl.student@example.msgi.edu', '{\"first_name\":\"HITL\",\"last_name\":\"Student\",\"role\":\"student\",\"is_verified\":true}'::jsonb)",
            student_id,
        )
        await pg_conn.execute(
            "INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES ($1::uuid, 'hitl.other@example.msgi.edu', '{\"first_name\":\"Other\",\"last_name\":\"Student\",\"role\":\"student\",\"is_verified\":true}'::jsonb)",
            other_id,
        )
        await pg_conn.execute(
            "INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES ($1::uuid, 'hitl.mentor@example.msgi.edu', '{\"first_name\":\"Kenji\",\"last_name\":\"Sato\",\"role\":\"alumni\",\"is_verified\":true}'::jsonb)",
            mentor_user_id,
        )
        await pg_conn.execute(
            "INSERT INTO public.alumni_profiles (id, user_id, graduation_year, degree, major, headline, current_company, current_title, industry) VALUES ($1::uuid, $2::uuid, 2018, 'B.Tech', 'CS', 'AI Lead', 'TechCorp', 'Principal AI Engineer', 'Artificial Intelligence')",
            alumni_profile_id,
            mentor_user_id,
        )
        await pg_conn.execute(
            "INSERT INTO public.mentor_profiles (id, alumni_id, user_id, advisory_topics, max_active_mentees, is_accepting_requests) VALUES ($1::uuid, $2::uuid, $3::uuid, ARRAY['AI'], 5, true)",
            mentor_profile_id,
            alumni_profile_id,
            mentor_user_id,
        )
        await pg_conn.execute(
            """
            INSERT INTO public.events (id, title, description, event_type, start_time, end_time, location, organizer_id, max_capacity, current_registrations)
            VALUES ($1::uuid, 'HITL Test Summit', 'Synthetic HITL event', 'conference', now() + interval '7 days', now() + interval '8 days', 'Tokyo', $2::uuid, 100, 0)
            """,
            event_id,
            mentor_user_id,
        )

        student = AuthenticatedUser(id=student_id, email="hitl.student@example.msgi.edu", roles=["student"], is_verified=True)
        other_user = AuthenticatedUser(id=other_id, email="hitl.other@example.msgi.edu", roles=["student"], is_verified=True)

        engine = create_async_engine(sa_url, future=True)
        sm = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

        async with sm() as db:
            ai_repo = AIRepository(db)
            sid_approve = f"sess-hitl-approve-{uuid.uuid4().hex[:8]}"

            # 1. Real LangGraph interrupt & checkpoint persistence
            state = await run_command_centre_async(
                prompt="Send a mentor request to Kenji Sato for AI Career Pathways",
                user=student,
                session_id=sid_approve,
                db=db,
            )
            assert state["status"] == "interrupted"
            assert state["pending_approval"] is not None
            assert state["pending_approval"]["action_type"] == "send_mentor_request"
            # Point payload at our local PG mentor_profile_id to verify real PostgreSQL side-effect on approval
            state["pending_approval"]["action_payload"]["mentor_user_id"] = mentor_profile_id
            state["pending_approval"]["target_entity_id"] = mentor_profile_id

            chk = command_centre_graph.get_state({"configurable": {"thread_id": sid_approve}})
            assert chk is not None and chk.values.get("session_id") == sid_approve

            # Zero mutations before approval
            assert await pg_conn.fetchval("SELECT count(*) FROM public.mentor_requests WHERE student_id = $1::uuid", student_id) == 0

            run = await ai_repo.record_run(user_id=student_id, prompt="HITL approve flow", state=state)
            await db.commit()
            run_id_str = str(run.id)
            appr_id = state["pending_approval"]["id"]

            # 2. Cross-user approval bypass MUST fail with 403
            with pytest.raises(HTTPException) as exc_info:
                await ai_repo.decide_approval(appr_id, "approved", user=other_user)
            assert exc_info.value.status_code == 403

            # 3. Owner approval executes real PostgreSQL mutation
            decided = await ai_repo.decide_approval(appr_id, "approved", user=student, decision_note="Approved by student")
            await db.commit()
            assert decided.status == "approved"
            assert await pg_conn.fetchval("SELECT count(*) FROM public.mentor_requests WHERE student_id = $1::uuid", student_id) == 1

            # 4. Idempotent repeat approval does NOT duplicate mentor_requests
            decided_repeat = await ai_repo.decide_approval(appr_id, "approved", user=student)
            await db.commit()
            assert decided_repeat.status == "approved"
            assert await pg_conn.fetchval("SELECT count(*) FROM public.mentor_requests WHERE student_id = $1::uuid", student_id) == 1

            # 5. Rejection path prevents consequential execution
            sid_reject = f"sess-hitl-reject-{uuid.uuid4().hex[:8]}"
            rej_state = await run_command_centre_async(
                prompt="Register me for the Global AI & Tech Alumni Gala 2026",
                user=student,
                session_id=sid_reject,
                db=db,
            )
            assert rej_state["status"] == "interrupted"
            assert rej_state["pending_approval"]["action_type"] == "register_event"
            rej_state["pending_approval"]["target_entity_id"] = event_id
            rej_state["pending_approval"]["action_payload"]["event_id"] = event_id

            await ai_repo.record_run(user_id=student_id, prompt="HITL reject flow", state=rej_state)
            await db.commit()
            rej_appr_id = rej_state["pending_approval"]["id"]

            rejected = await ai_repo.decide_approval(rej_appr_id, "rejected", user=student, decision_note="Schedule conflict")
            await db.commit()
            assert rejected.status == "rejected"
            assert rejected.decision_note == "Schedule conflict"
            # Attempting to approve after rejection must not mutate event_registrations
            after_rej = await ai_repo.decide_approval(rej_appr_id, "approved", user=student)
            assert after_rej.status == "rejected"
            assert await pg_conn.fetchval("SELECT count(*) FROM public.event_registrations WHERE user_id = $1::uuid", student_id) == 0

            # 6. Durable checkpoint recovery across recreated graph & checkpointer instances
            recovered_graph = build_command_centre_graph(get_default_checkpointer())
            recovered_state = recovered_graph.get_state({"configurable": {"thread_id": sid_approve}})
            assert recovered_state is not None
            assert recovered_state.values.get("session_id") == sid_approve
            assert recovered_state.values.get("pending_approval") is not None

            # 7. Expired approval cannot be executed (HTTP 409)
            exp_id = str(uuid.uuid4())
            db.add(
                ApprovalRequest(
                    id=exp_id,
                    run_id=run_id_str,
                    user_id=student_id,
                    action_type="register_event",
                    action_payload={"event_id": event_id},
                    target_entity_id=event_id,
                    target_entity_name="HITL Test Summit",
                    status="expired",
                    idempotency_key=f"idem-exp-{exp_id}",
                )
            )
            await db.commit()
            with pytest.raises(HTTPException) as exp_exc:
                await ai_repo.decide_approval(exp_id, "approved", user=student)
            assert exp_exc.value.status_code == 409
            assert await pg_conn.fetchval("SELECT count(*) FROM public.event_registrations WHERE user_id = $1::uuid", student_id) == 0

            # 8. Partial-failure rollback keeps ApprovalRequest pending and executes 0 mutations
            fail_id = str(uuid.uuid4())
            db.add(
                ApprovalRequest(
                    id=fail_id,
                    run_id=run_id_str,
                    user_id=student_id,
                    action_type="register_event",
                    action_payload={"event_id": event_id},
                    target_entity_id=event_id,
                    target_entity_name="HITL Test Summit",
                    status="pending",
                    idempotency_key=f"idem-fail-{fail_id}",
                )
            )
            await db.commit()

            async def _boom(*_args, **_kwargs):
                raise RuntimeError("simulated mid-approval DB failure")

            with monkeypatch.context() as mp:
                mp.setattr(EventsRepository, "register_user", _boom)
                with pytest.raises(RuntimeError, match="simulated mid-approval DB failure"):
                    await ai_repo.decide_approval(fail_id, "approved", user=student)
                await db.rollback()
            assert await pg_conn.fetchval("SELECT status FROM public.approval_requests WHERE id = $1::uuid", fail_id) == "pending"
            assert await pg_conn.fetchval("SELECT count(*) FROM public.event_registrations WHERE user_id = $1::uuid", student_id) == 0

            # 9. Concurrent duplicate approvals serialized by SELECT ... FOR UPDATE (still only 1 mentor_request)
            conc_id = str(uuid.uuid4())
            db.add(
                ApprovalRequest(
                    id=conc_id,
                    run_id=run_id_str,
                    user_id=student_id,
                    action_type="send_mentor_request",
                    action_payload={"mentor_user_id": mentor_profile_id, "topic": "Concurrent Test"},
                    target_entity_id=mentor_profile_id,
                    target_entity_name="Kenji Sato",
                    status="pending",
                    idempotency_key=f"idem-conc-{conc_id}",
                )
            )
            await db.commit()

            async def _approve_concurrent():
                async with sm() as s:
                    r = await AIRepository(s).decide_approval(conc_id, "approved", user=student)
                    await s.commit()
                    return r.status

            statuses = await asyncio.gather(_approve_concurrent(), _approve_concurrent())
            assert statuses == ["approved", "approved"]
            assert await pg_conn.fetchval("SELECT count(*) FROM public.mentor_requests WHERE student_id = $1::uuid", student_id) == 1

        await engine.dispose()
    finally:
        await pg_conn.execute("DELETE FROM public.events WHERE id = $1::uuid", event_id)
        await pg_conn.execute("DELETE FROM auth.users WHERE id IN ($1::uuid, $2::uuid, $3::uuid)", student_id, other_id, mentor_user_id)
        await pg_conn.close()
