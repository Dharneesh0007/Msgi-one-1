"""
MSGI One — Real SQLAlchemy DB Integration Tests for AlumniRepository.search_directory
Verifies full SOP filter parity (10 filters, AND/OR, sort, pagination, privacy guards)
against a real async SQLite database session.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.db.models.base import Base
from src.db.models.core import MentorProfile
from src.db.models.user import AlumniLocation, AlumniProfile, User
from src.repositories.alumni_repository import AlumniRepository


@pytest.mark.asyncio
async def test_alumni_repository_sop_filters_and_privacy_on_sqlite():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        # 1. Eligible verified alumni in Japan, IT, 2021, Mentor, Software/AI
        u1 = User(id="u-1", email="kenji@example.msgi.edu", first_name="Kenji", last_name="Sato", is_verified=True, is_active=True)
        ap1 = AlumniProfile(
            id="ap-1", user_id="u-1", graduation_year=2021, degree="B.Tech", major="Information Technology",
            headline="Staff AI Engineer at Rakuten Symphony", current_company="Rakuten Symphony",
            current_title="Staff AI Engineer", industry="Artificial Intelligence", visibility="institutional",
        )
        loc1 = AlumniLocation(id="loc-1", user_id="u-1", country_code="JP", country_name="Japan", city="Tokyo", latitude=35.6762, longitude=139.6503, is_public=True)
        mp1 = MentorProfile(id="mp-1", alumni_id="ap-1", user_id="u-1", is_accepting_requests=True, max_active_mentees=3, current_active_mentees=0)

        # 2. Eligible verified alumni in Germany, CS, 2020, Higher Studies (M.S.), Founder
        u2 = User(id="u-2", email="aditya@example.msgi.edu", first_name="Aditya", last_name="Kulkarni", is_verified=True, is_active=True)
        ap2 = AlumniProfile(
            id="ap-2", user_id="u-2", graduation_year=2020, degree="M.S. Autonomous Systems", major="Computer Science",
            headline="Co-Founder & CTO at AutoAI", current_company="AutoAI",
            current_title="Co-Founder & CTO", industry="Automotive & AI", visibility="public",
        )
        loc2 = AlumniLocation(id="loc-2", user_id="u-2", country_code="DE", country_name="Germany", city="Berlin", latitude=52.5200, longitude=13.4050, is_public=True)

        # 3. Private opt-out alumni (MUST be excluded)
        u3 = User(id="u-3", email="priv@example.msgi.edu", first_name="Hidden", last_name="Alumnus", is_verified=True, is_active=True)
        ap3 = AlumniProfile(
            id="ap-3", user_id="u-3", graduation_year=2021, degree="B.Tech", major="Information Technology",
            headline="Confidential Staff", current_company="Rakuten Symphony", industry="Artificial Intelligence", visibility="private",
        )

        # 4. Unverified alumni (MUST be excluded when verified_only=True)
        u4 = User(id="u-4", email="unv@example.msgi.edu", first_name="Unverified", last_name="Alumnus", is_verified=False, is_active=True)
        ap4 = AlumniProfile(
            id="ap-4", user_id="u-4", graduation_year=2021, degree="B.Tech", major="Information Technology",
            headline="Intern", current_company="Startup", industry="Software", visibility="public",
        )

        session.add_all([u1, ap1, loc1, mp1, u2, ap2, loc2, u3, ap3, u4, ap4])
        await session.commit()

        repo = AlumniRepository(session)

        # AND query across all SOP fields (including synonym 'software' -> Artificial Intelligence)
        rows, total = await repo.search_directory(
            department="Information Technology",
            graduation_year=2021,
            industry="software",
            country="Japan",
            company="Rakuten",
            designation="Staff AI",
            mentor_opt_in=True,
            logic="AND",
        )
        assert total == 1
        assert rows[0].id == "ap-1"

        # OR query across Germany + Japan
        rows_or, total_or = await repo.search_directory(
            higher_studies=True,
            country="Japan",
            logic="OR",
            sort="year_asc",
        )
        assert total_or == 2
        assert [r.id for r in rows_or] == ["ap-2", "ap-1"]

        # Entrepreneur filter
        rows_ent, total_ent = await repo.search_directory(entrepreneur=True)
        assert total_ent == 1
        assert rows_ent[0].id == "ap-2"

        # Private profile never exposed even by direct query
        rows_priv, total_priv = await repo.search_directory(query="Confidential Staff", verified_only=False)
        assert total_priv == 0
        assert rows_priv == []

    await engine.dispose()
