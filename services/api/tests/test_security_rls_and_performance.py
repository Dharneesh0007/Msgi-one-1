"""
MSGI One — Phase 20 Genuine PostgreSQL RLS, Privilege & Performance Benchmark Suite
Tests real PostgreSQL 17.12 RLS isolation with JWT claim simulation (`request.jwt.claim.sub`)
and measures actual API + PostgreSQL latency under concurrent load.
"""

import asyncio
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List

import asyncpg
import httpx
import jwt
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

ROOT_DIR = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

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


@pytest.mark.asyncio
async def test_postgresql_rls_jwt_claim_isolation():
    _, dsn = _load_local_pg_urls()
    conn = await asyncpg.connect(dsn)
    user_a = str(uuid.uuid4())
    user_b = str(uuid.uuid4())
    run_b = str(uuid.uuid4())

    try:
        for uid, email in [(user_a, "rls.a@example.msgi.edu"), (user_b, "rls.b@example.msgi.edu")]:
            await conn.execute("DELETE FROM auth.users WHERE email = $1", email)
            await conn.execute(
                "INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES ($1::uuid, $2, '{\"first_name\":\"RLS\",\"last_name\":\"User\",\"role\":\"student\"}'::jsonb)",
                uid, email,
            )

        await conn.execute(
            """
            INSERT INTO public.agent_runs (id, user_id, session_id, intent, prompt_summary, status)
            VALUES ($1::uuid, $2::uuid, 'sess-b', 'alumni', 'User B private prompt', 'completed')
            """,
            run_b, user_b,
        )

        # Simulate User A authenticated JWT session in PostgreSQL RLS
        async with conn.transaction():
            await conn.execute("SET LOCAL ROLE authenticated")
            await conn.execute(f"SET LOCAL \"request.jwt.claim.sub\" = '{user_a}'")

            # User A sees their own user_preferences
            own_prefs = await conn.fetch("SELECT user_id::text FROM public.user_preferences WHERE user_id = $1::uuid", user_a)
            assert len(own_prefs) == 1

            # User A CANNOT see User B's user_preferences or agent_runs
            b_prefs = await conn.fetch("SELECT user_id::text FROM public.user_preferences WHERE user_id = $1::uuid", user_b)
            assert len(b_prefs) == 0
            b_runs = await conn.fetch("SELECT id::text FROM public.agent_runs WHERE id = $1::uuid", run_b)
            assert len(b_runs) == 0

            # User A CANNOT insert an agent_run pretending to be User B
            with pytest.raises(asyncpg.InsufficientPrivilegeError):
                await conn.execute(
                    """
                    INSERT INTO public.agent_runs (id, user_id, session_id, intent, prompt_summary, status)
                    VALUES ($1::uuid, $2::uuid, 'spoof', 'alumni', 'Spoofed', 'completed')
                    """,
                    str(uuid.uuid4()), user_b,
                )

        # Simulate anon role: cannot read users or agent_runs
        async with conn.transaction():
            await conn.execute("SET LOCAL ROLE anon")
            with pytest.raises(asyncpg.InsufficientPrivilegeError):
                await conn.fetch("SELECT id FROM public.users LIMIT 1")
        async with conn.transaction():
            await conn.execute("SET LOCAL ROLE anon")
            with pytest.raises(asyncpg.InsufficientPrivilegeError):
                await conn.fetch("SELECT id FROM public.agent_runs LIMIT 1")
    finally:
        await conn.execute("DELETE FROM public.agent_runs WHERE id = $1::uuid", run_b)
        await conn.execute("DELETE FROM auth.users WHERE id IN ($1::uuid, $2::uuid)", user_a, user_b)
        await conn.close()


@pytest.mark.asyncio
async def test_api_postgres_concurrency_and_latency_benchmark():
    sa_url, dsn = _load_local_pg_urls()
    conn = await asyncpg.connect(dsn)
    bench_uid = str(uuid.uuid4())
    try:
        await conn.execute("DELETE FROM auth.users WHERE email = 'bench@example.msgi.edu'")
        await conn.execute(
            "INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES ($1::uuid, 'bench@example.msgi.edu', '{\"first_name\":\"Bench\",\"last_name\":\"User\",\"role\":\"student\",\"is_verified\":true}'::jsonb)",
            bench_uid,
        )

        local_engine = create_async_engine(sa_url, future=True, pool_size=10, max_overflow=5, pool_pre_ping=True)
        local_session_maker = async_sessionmaker(bind=local_engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)

        async def _override_db():
            async with local_session_maker() as session:
                yield session
                await session.commit()

        app.dependency_overrides[get_db] = _override_db
        app.dependency_overrides[get_optional_db] = _override_db

        now = datetime.now(timezone.utc)
        token = jwt.encode(
            {
                "sub": bench_uid,
                "email": "bench@example.msgi.edu",
                "aud": settings.JWT_AUDIENCE,
                "role": "authenticated",
                "exp": int((now + timedelta(hours=1)).timestamp()),
                "iat": int(now.timestamp()),
                "user_metadata": {"first_name": "Bench", "last_name": "User", "role": "student", "roles": ["student"], "is_verified": True},
            },
            settings.SUPABASE_JWT_SECRET,
            algorithm="HS256",
        )
        headers = {"Authorization": f"Bearer {token}"}

        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
            async def _timed_get(path: str) -> float:
                t0 = time.perf_counter()
                r = await client.get(path, headers=headers)
                assert r.status_code == 200
                return (time.perf_counter() - t0) * 1000.0

            latencies: List[float] = await asyncio.gather(*[_timed_get("/api/v1/alumni") for _ in range(20)])
            latencies.sort()
            p50 = latencies[len(latencies) // 2]
            p95 = latencies[int(len(latencies) * 0.95)]
            assert p95 < 1000.0, f"Concurrent PostgreSQL p95 latency too high: {p95:.1f}ms"
            print(f"\nBENCHMARK_CONCURRENT_20_ALUMNI_PG: p50={p50:.1f}ms p95={p95:.1f}ms")

        await local_engine.dispose()
    finally:
        app.dependency_overrides.clear()
        await conn.execute("DELETE FROM auth.users WHERE id = $1::uuid", bench_uid)
        await conn.close()
