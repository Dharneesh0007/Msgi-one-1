"""
MSGI One — Priority 1 Database Persistence & Access Restriction Tests

Note: Uses an isolated async SQLite database only for compatible unit/ORM
persistence verification (SQLAlchemy repositories, router wiring, constraints,
and access checks). Native PostgreSQL types (ARRAY/JSONB/pgvector) and
Supabase Row-Level Security (RLS) policies must still be verified against
a real PostgreSQL/Supabase staging instance.
"""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import Settings, settings
from src.db.models.base import Base
from src.db.models.core import Event, MentorProfile
from src.db.models.user import AlumniProfile, User
from src.db.session import get_optional_db
from src.main import app


def _make_token(user_id: str, email: str, roles: list[str], first_name: str = "Test", last_name: str = "User") -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=1)).timestamp()),
        "is_verified": True,
        "is_active": True,
        "user_metadata": {"first_name": first_name, "last_name": last_name},
        "app_metadata": {"roles": roles},
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm="HS256")


def test_production_config_rejects_sqlite_and_in_memory_fallback():
    with pytest.raises(ValueError, match="USE_IN_MEMORY_FALLBACK"):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            USE_IN_MEMORY_FALLBACK=True,
            DATABASE_URL="postgresql+asyncpg://user:pass@host:5432/db",
        )

    with pytest.raises(ValueError, match="DATABASE_URL must use PostgreSQL"):
        Settings(
            _env_file=None,
            ENVIRONMENT="staging",
            USE_IN_MEMORY_FALLBACK=False,
            DATABASE_URL="sqlite+aiosqlite:///./test.db",
        )

    prod_cfg = Settings(
        _env_file=None,
        ENVIRONMENT="production",
        USE_IN_MEMORY_FALLBACK=False,
        DATABASE_URL="postgresql+asyncpg://user:secret@db.example.com:5432/msgi",
        SUPABASE_JWT_SECRET="prod-test-secret-key-at-least-32-chars",
        AI_PROVIDER="gemini",
        ENABLE_DEMO_AUTH=False,
    )
    assert prod_cfg.should_use_persistent_db() is True


@pytest.fixture()
async def db_session_factory(tmp_path):
    db_file = tmp_path / "priority1_persistence.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)

    async def _override_db():
        async with factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_optional_db] = _override_db
    try:
        yield factory
    finally:
        app.dependency_overrides.pop(get_optional_db, None)
        await engine.dispose()


async def test_core_persistence_and_access_restrictions(db_session_factory):
    # Seed initial alumni, mentor, and event records in the database
    async with db_session_factory() as seed_db:
        alumni_user = User(
            id="u-alumni-1",
            email="kenji.sato@example.msgi.edu",
            first_name="Kenji",
            last_name="Sato",
            requested_role="alumni",
            is_verified=True,
            is_active=True,
        )
        seed_db.add(alumni_user)
        await seed_db.flush()

        alumni_prof = AlumniProfile(
            id="ap-1",
            user_id="u-alumni-1",
            graduation_year=2021,
            degree="B.Tech",
            major="Information Technology",
            headline="Staff AI Engineer",
            current_company="Rakuten",
            current_title="Staff AI Engineer",
            industry="AI",
        )
        seed_db.add(alumni_prof)
        await seed_db.flush()

        mentor_prof = MentorProfile(
            id="mp-1",
            alumni_id="ap-1",
            user_id="u-alumni-1",
            is_accepting_requests=True,
            max_active_mentees=2,
            current_active_mentees=0,
            advisory_topics=[],
            bio="Distributed AI systems",
        )
        event = Event(
            id="ev-1",
            organizer_id="u-alumni-1",
            title="AI Alumni Summit",
            event_type="webinar",
            description="Annual institutional AI alumni summit.",
            location="Online",
            is_virtual=True,
            start_time=datetime.now(timezone.utc) + timedelta(days=5),
            end_time=datetime.now(timezone.utc) + timedelta(days=5, hours=2),
            max_capacity=10,
            current_registrations=0,
            is_published=True,
        )
        seed_db.add_all([mentor_prof, event])
        await seed_db.commit()

    student_token = _make_token("u-student-1", "alex@example.msgi.edu", ["student"], "Alex", "Rivera")
    alumni_poster_token = _make_token("u-alumni-poster-1", "rina.patel@example.msgi.edu", ["alumni"], "Rina", "Patel")
    mentor_token = _make_token("u-alumni-1", "kenji.sato@example.msgi.edu", ["alumni"], "Kenji", "Sato")

    student_headers = {"Authorization": f"Bearer {student_token}"}
    alumni_poster_headers = {"Authorization": f"Bearer {alumni_poster_token}"}
    mentor_headers = {"Authorization": f"Bearer {mentor_token}"}

    with TestClient(app) as client:
        # 1. User persistence + onboarding + access restriction on delete
        me_res = client.get("/api/v1/users/me", headers=student_headers)
        assert me_res.status_code == 200
        assert me_res.json()["meta"]["persistence"] == "database"
        assert me_res.json()["data"]["first_name"] == "Alex"

        patch_res = client.patch("/api/v1/users/me", json={"first_name": "Alexander"}, headers=student_headers)
        assert patch_res.status_code == 200
        assert patch_res.json()["data"]["first_name"] == "Alexander"

        forbidden_del = client.delete("/api/v1/users/u-alumni-1", headers=student_headers)
        assert forbidden_del.status_code == 403

        # 2. Alumni persistence
        alumni_res = client.get("/api/v1/alumni?query=Kenji", headers=student_headers)
        assert alumni_res.status_code == 200
        assert alumni_res.json()["meta"]["persistence"] == "database"
        assert alumni_res.json()["data"]["total"] == 1

        # 3. Job persistence + recruiter RBAC + duplicate application 409
        forbidden_job = client.post(
            "/api/v1/jobs",
            json={
                "title": "AI Intern",
                "company": "MSGI Labs",
                "location": "Remote",
                "description": "Build and evaluate production FastAPI services.",
            },
            headers=student_headers,
        )
        assert forbidden_job.status_code == 403

        created_job = client.post(
            "/api/v1/jobs",
            json={
                "title": "Backend Engineer",
                "company": "MSGI Labs",
                "location": "Remote",
                "description": "Build and evaluate production FastAPI services.",
            },
            headers=alumni_poster_headers,
        )
        assert created_job.status_code == 201
        job_id = created_job.json()["data"]["id"]

        app_res = client.post(f"/api/v1/jobs/{job_id}/applications", json={"cover_note": "Excited to apply"}, headers=student_headers)
        assert app_res.status_code == 201

        dup_app = client.post(f"/api/v1/jobs/{job_id}/applications", json={"cover_note": "Second try"}, headers=student_headers)
        assert dup_app.status_code == 409

        my_apps = client.get("/api/v1/me/applications", headers=student_headers)
        assert my_apps.status_code == 200
        assert len(my_apps.json()["data"]) == 1

        # 4. Mentor request persistence + ownership restriction
        req_res = client.post(
            "/api/v1/mentor-requests",
            json={"mentor_id": "mp-1", "topic": "Backend", "career_goal": "Production architecture"},
            headers=student_headers,
        )
        assert req_res.status_code == 201
        req_id = req_res.json()["data"]["id"]

        dup_req = client.post(
            "/api/v1/mentor-requests",
            json={"mentor_id": "mp-1", "topic": "Backend", "career_goal": "Production architecture"},
            headers=student_headers,
        )
        assert dup_req.status_code == 409

        # Student cannot accept their own mentor request
        forbidden_accept = client.patch(
            f"/api/v1/mentor-requests/{req_id}",
            json={"status": "accepted"},
            headers=student_headers,
        )
        assert forbidden_accept.status_code == 403

        accept_res = client.patch(
            f"/api/v1/mentor-requests/{req_id}",
            json={"status": "accepted", "mentor_notes": "Welcome!"},
            headers=mentor_headers,
        )
        assert accept_res.status_code == 200
        assert accept_res.json()["data"]["status"] == "accepted"

        # 5. Event registration persistence + duplicate 409 + cancellation
        reg_res = client.post("/api/v1/events/ev-1/registrations", headers=student_headers)
        assert reg_res.status_code == 201

        dup_reg = client.post("/api/v1/events/ev-1/registrations", headers=student_headers)
        assert dup_reg.status_code == 409

        cancel_res = client.delete("/api/v1/events/ev-1/registrations", headers=student_headers)
        assert cancel_res.status_code == 200
        assert cancel_res.json()["data"]["status"] == "cancelled"
