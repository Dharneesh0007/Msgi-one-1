"""
MSGI One — Phase 18 All 12 Modules & 5 Roles Real PostgreSQL End-to-End Integration Suite
Exercises the FastAPI ASGI app wired to genuine local PostgreSQL 17.12 (msgi_phase16_test),
verifying authentication, multi-role RBAC, persistence, validation, and error handling across all 12 modules.
"""

import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

import httpx
import jwt
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

ROOT_DIR = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import rollback_phase16_staging as rb  # noqa: E402
import seed_phase16_staging as seeder  # noqa: E402

from src.core.config import settings  # noqa: E402
from src.db.session import get_db, get_optional_db  # noqa: E402
from src.main import app  # noqa: E402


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
    assert host in ("127.0.0.1", "localhost")
    return (
        f"postgresql+asyncpg://{user}:{pw}@{host}:{port}/{db}",
        f"postgresql://{user}:{pw}@{host}:{port}/{db}",
    )


def _mint_jwt(user_id: str, email: str, roles: List[str], first_name: str = "Test", last_name: str = "User") -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "aud": settings.JWT_AUDIENCE,
        "role": "authenticated",
        "exp": int((now + timedelta(hours=1)).timestamp()),
        "iat": int(now.timestamp()),
        "user_metadata": {
            "first_name": first_name,
            "last_name": last_name,
            "role": roles[0],
            "roles": roles,
            "is_verified": True,
        },
        "app_metadata": {"roles": roles},
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm="HS256")


@pytest.mark.asyncio
async def test_all_12_modules_and_5_roles_postgres_e2e(monkeypatch):
    sa_url, asyncpg_dsn = _load_local_pg_urls()
    import asyncpg

    # Seed Phase 16 synthetic dataset into local PostgreSQL via asyncpg
    pg_conn = await asyncpg.connect(asyncpg_dsn)
    op_id = str(uuid.uuid4())
    multi_role_id = str(uuid.uuid4())
    deleted_auth_ids: List[str] = []

    try:
        await pg_conn.execute("DELETE FROM auth.users WHERE email LIKE $1", f"%{seeder.SYNTHETIC_DOMAIN}")
        await pg_conn.execute("DELETE FROM public.phase16_auth_compensation_queue")
        await pg_conn.execute("DELETE FROM public.phase16_seed_ledger")
        await pg_conn.execute("DELETE FROM public.phase16_operation_runs")

        await pg_conn.execute(
            "INSERT INTO public.phase16_operation_runs (operation_id, state) VALUES ($1::uuid, 'auth_provisioning')",
            op_id,
        )
        alias_map: Dict[str, str] = {}
        newly_created_auth = []
        for u in seeder.SYNTHETIC_USERS:
            uid = str(uuid.uuid4())
            await pg_conn.execute(
                "INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES ($1::uuid, $2, $3::jsonb)",
                uid,
                u["email"],
                json.dumps({"first_name": u["first"], "last_name": u["last"], "role": u["role"], "is_verified": u["verified"]}),
            )
            alias_map[u["alias"]] = uid
            newly_created_auth.append({"id": uid, "email": u["email"]})

        await seeder.seed_database_with_ledger(
            conn=pg_conn,
            uid_map=alias_map,
            newly_created_auth=newly_created_auth,
            operation_id=op_id,
        )

        # Create one multi-role user (student + alumni) without duplicate accounts
        await pg_conn.execute(
            "INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES ($1::uuid, $2, $3::jsonb)",
            multi_role_id,
            f"multi.role{seeder.SYNTHETIC_DOMAIN}",
            json.dumps({"first_name": "Multi", "last_name": "Role", "role": "student", "is_verified": True}),
        )
        await pg_conn.execute(
            "INSERT INTO public.user_roles (user_id, role_id) VALUES ($1::uuid, 'alumni') ON CONFLICT DO NOTHING",
            multi_role_id,
        )
        role_count = await pg_conn.fetchval("SELECT count(*) FROM public.user_roles WHERE user_id=$1::uuid", multi_role_id)
        assert role_count == 2

        # Wire FastAPI app to local PostgreSQL 17.12 AsyncSession
        local_engine = create_async_engine(sa_url, future=True, pool_pre_ping=True)
        local_session_maker = async_sessionmaker(bind=local_engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)

        async def _override_db():
            async with local_session_maker() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise

        app.dependency_overrides[get_db] = _override_db
        app.dependency_overrides[get_optional_db] = _override_db

        tokens = {
            "student": _mint_jwt(alias_map["student_1"], f"alex.rivera{seeder.SYNTHETIC_DOMAIN}", ["student"], "Alex", "Rivera"),
            "alumni": _mint_jwt(alias_map["alumni_1"], f"kenji.sato{seeder.SYNTHETIC_DOMAIN}", ["alumni"], "Kenji", "Sato"),
            "faculty": _mint_jwt(alias_map["faculty_1"], f"robert.zhang{seeder.SYNTHETIC_DOMAIN}", ["faculty"], "Robert", "Zhang"),
            "recruiter": _mint_jwt(alias_map["recruiter_1"], f"elena.rostova{seeder.SYNTHETIC_DOMAIN}", ["recruiter"], "Elena", "Rostova"),
            "admin": _mint_jwt(alias_map["admin_1"], f"sarah.jenkins{seeder.SYNTHETIC_DOMAIN}", ["admin"], "Sarah", "Jenkins"),
            "multi": _mint_jwt(multi_role_id, f"multi.role{seeder.SYNTHETIC_DOMAIN}", ["student", "alumni"], "Multi", "Role"),
        }

        def auth_hdr(role_key: str) -> Dict[str, str]:
            return {"Authorization": f"Bearer {tokens[role_key]}"}

        def _items(resp_json: Dict[str, Any]) -> List[Any]:
            d = resp_json["data"]
            return d["items"] if isinstance(d, dict) and "items" in d else d

        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
            # 0. Health + Unauthenticated 401
            assert (await client.get("/health")).status_code == 200
            assert (await client.get("/api/v1/users/me")).status_code == 401

            # Multi-role user profile check (single account, 2 roles)
            me_multi = await client.get("/api/v1/users/me", headers=auth_hdr("multi"))
            assert me_multi.status_code == 200
            assert set(me_multi.json()["data"]["roles"]) >= {"student", "alumni"}

            # 1. Alumni Network
            r_alumni = await client.get("/api/v1/alumni", headers=auth_hdr("student"))
            assert r_alumni.status_code == 200
            assert r_alumni.json()["meta"]["persistence"] == "database"
            assert len(r_alumni.json()["data"]["items"]) >= 1

            # 2. Global Alumni Connect
            r_loc = await client.get("/api/v1/global/locations", headers=auth_hdr("alumni"))
            assert r_loc.status_code == 200
            r_chap = await client.get("/api/v1/global/chapters", headers=auth_hdr("alumni"))
            assert r_chap.status_code == 200

            # 3. CareerBridge (Jobs + Recruiter Post + Validation)
            r_jobs = await client.get("/api/v1/jobs", headers=auth_hdr("student"))
            assert r_jobs.status_code == 200
            assert r_jobs.json()["meta"]["persistence"] == "database"
            r_bad_job = await client.post("/api/v1/jobs", json={"title": ""}, headers=auth_hdr("recruiter"))
            assert r_bad_job.status_code == 422

            # 4. MentorMatch
            r_mentors = await client.get("/api/v1/mentors", headers=auth_hdr("student"))
            assert r_mentors.status_code == 200
            assert len(_items(r_mentors.json())) >= 1
            r_mreqs = await client.get("/api/v1/me/mentor-requests", headers=auth_hdr("student"))
            assert r_mreqs.status_code == 200

            # 5. MSGI AI Command Centre (Provider Status + Chat Persisted to AgentRun/AgentAction)
            r_pstat = await client.get("/api/v1/ai/provider-status", headers=auth_hdr("student"))
            assert r_pstat.status_code == 200
            r_chat = await client.post(
                "/api/v1/ai/chat",
                json={"prompt": "Find alumni in Japan and recommend AI courses"},
                headers=auth_hdr("student"),
            )
            assert r_chat.status_code == 200
            assert r_chat.json()["meta"]["persistence"] == "database"

            # 6. Events & Reunions
            r_events = await client.get("/api/v1/events", headers=auth_hdr("faculty"))
            assert r_events.status_code == 200
            assert r_events.json()["meta"]["persistence"] == "database"

            # 7. Collaboration & Innovation Hub (Projects)
            r_proj = await client.get("/api/v1/projects", headers=auth_hdr("faculty"))
            assert r_proj.status_code == 200
            assert len(_items(r_proj.json())) >= 1

            # 8. Startup Ecosystem
            r_start = await client.get("/api/v1/startups", headers=auth_hdr("alumni"))
            assert r_start.status_code == 200
            assert len(_items(r_start.json())) >= 1

            # 9. Learning Academy
            r_learn = await client.get("/api/v1/learning/resources", headers=auth_hdr("student"))
            assert r_learn.status_code == 200
            assert len(_items(r_learn.json())) >= 1

            # 10. Communities & Interest Groups
            r_comm = await client.get("/api/v1/communities", headers=auth_hdr("student"))
            assert r_comm.status_code == 200
            assert len(_items(r_comm.json())) >= 1

            # 11. Giving & Social Impact
            r_imp = await client.get("/api/v1/impact/programmes", headers=auth_hdr("alumni"))
            assert r_imp.status_code == 200
            assert len(_items(r_imp.json())) >= 1

            # 12. Institutional Connect & Administration + Notifications + RBAC 403
            r_adm_forbidden = await client.get("/api/v1/admin/summary", headers=auth_hdr("student"))
            assert r_adm_forbidden.status_code == 403
            r_adm_ok = await client.get("/api/v1/admin/summary", headers=auth_hdr("admin"))
            assert r_adm_ok.status_code == 200
            r_notif = await client.get("/api/v1/notifications", headers=auth_hdr("student"))
            assert r_notif.status_code == 200

            # 404 handling check
            r_404 = await client.get(f"/api/v1/jobs/{uuid.uuid4()}", headers=auth_hdr("student"))
            assert r_404.status_code == 404

        await local_engine.dispose()
    finally:
        app.dependency_overrides.clear()
        # Clean up via rollback + auth cleanup
        monkeypatch.setattr(rb, "get_verified_auth_email_by_id", lambda _u, _k, _id, expected_public_email=None: expected_public_email)
        monkeypatch.setattr(rb, "delete_auth_user_via_admin", lambda _u, _k, user_id: deleted_auth_ids.append(user_id) or "deleted")
        await pg_conn.execute(
            """
            DELETE FROM public.agent_runs
            WHERE id::text NOT IN (
                SELECT record_pk FROM public.phase16_seed_ledger WHERE table_name = 'agent_runs' AND state = 'active'
            )
            """
        )
        await rb.rollback_single_operation(pg_conn, op_id, "http://local-auth-double", "local-key")
        await pg_conn.execute("DELETE FROM public.phase16_auth_compensation_queue")
        await pg_conn.execute("DELETE FROM public.phase16_seed_ledger")
        await pg_conn.execute("DELETE FROM public.phase16_operation_runs")
        await pg_conn.execute("DELETE FROM auth.users WHERE email LIKE $1 OR id=$2::uuid", f"%{seeder.SYNTHETIC_DOMAIN}", multi_role_id)
        await pg_conn.close()
