"""
MSGI One — Alumni Discovery Asynchronous Repository
Principle: Martin Fowler (Repository Pattern) & Abraham Silberschatz (Relational Query Filtering).
Performs directory filtering, multi-parameter searches, and privacy masking.
"""

from typing import Any, List, Optional, Tuple

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.db.models.core import MentorProfile
from src.db.models.user import AlumniLocation, AlumniProfile, User
from src.repositories.base import BaseRepository
from src.services.filtering_engine import expand_synonyms


class AlumniRepository(BaseRepository[AlumniProfile]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AlumniProfile, session)

    async def search_directory(
        self,
        query: Optional[str] = None,
        department: Optional[str] = None,
        industry: Optional[str] = None,
        country: Optional[str] = None,
        location: Optional[str] = None,
        company: Optional[str] = None,
        designation: Optional[str] = None,
        skill: Optional[str] = None,
        graduation_year: Optional[int] = None,
        higher_studies: bool = False,
        entrepreneur: bool = False,
        mentor_opt_in: bool = False,
        logic: str = "AND",
        sort: str = "relevance",
        verified_only: bool = True,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[AlumniProfile], int]:
        """Execute parameterized SOP-compliant alumni search across SQLAlchemy (PostgreSQL/SQLite)."""
        stmt = (
            select(AlumniProfile)
            .join(AlumniProfile.user)
            .outerjoin(
                AlumniLocation,
                and_(AlumniLocation.user_id == User.id, AlumniLocation.is_public == True),
            )
            .outerjoin(MentorProfile, MentorProfile.alumni_id == AlumniProfile.id)
            .options(
                selectinload(AlumniProfile.user).selectinload(User.location),
            )
            .where(
                User.is_active == True,
                User.deleted_at.is_(None),
                AlumniProfile.visibility != "private",
            )
        )

        if verified_only:
            stmt = stmt.where(User.is_verified == True)

        if query and query.strip():
            q_pat = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    User.first_name.ilike(q_pat),
                    User.last_name.ilike(q_pat),
                    AlumniProfile.headline.ilike(q_pat),
                    AlumniProfile.current_company.ilike(q_pat),
                    AlumniProfile.current_title.ilike(q_pat),
                    AlumniProfile.major.ilike(q_pat),
                    AlumniProfile.industry.ilike(q_pat),
                )
            )

        criteria_clauses: List[Any] = []

        if graduation_year:
            criteria_clauses.append(AlumniProfile.graduation_year == graduation_year)

        if department and department.strip():
            criteria_clauses.append(AlumniProfile.major.ilike(f"%{department.strip()}%"))

        if industry and industry.strip():
            syns = expand_synonyms(industry.strip())
            criteria_clauses.append(or_(*[AlumniProfile.industry.ilike(f"%{s}%") for s in syns]))

        if country and country.strip():
            criteria_clauses.append(AlumniLocation.country_name.ilike(f"%{country.strip()}%"))

        if location and location.strip():
            loc_pat = f"%{location.strip()}%"
            criteria_clauses.append(or_(AlumniLocation.city.ilike(loc_pat), AlumniLocation.country_name.ilike(loc_pat)))

        if company and company.strip():
            criteria_clauses.append(AlumniProfile.current_company.ilike(f"%{company.strip()}%"))

        if designation and designation.strip():
            des_pat = f"%{designation.strip()}%"
            criteria_clauses.append(or_(AlumniProfile.current_title.ilike(des_pat), AlumniProfile.headline.ilike(des_pat)))

        if skill and skill.strip():
            sk_syns = expand_synonyms(skill.strip())
            criteria_clauses.append(
                or_(
                    *[
                        or_(
                            AlumniProfile.headline.ilike(f"%{s}%"),
                            AlumniProfile.bio.ilike(f"%{s}%"),
                            AlumniProfile.industry.ilike(f"%{s}%"),
                        )
                        for s in sk_syns
                    ]
                )
            )

        if higher_studies:
            criteria_clauses.append(
                or_(
                    AlumniProfile.degree.ilike("%M.S%"),
                    AlumniProfile.degree.ilike("%M.Tech%"),
                    AlumniProfile.degree.ilike("%Ph.D%"),
                    AlumniProfile.degree.ilike("%MBA%"),
                    AlumniProfile.headline.ilike("%M.S%"),
                    AlumniProfile.bio.ilike("%master%"),
                )
            )

        if entrepreneur:
            criteria_clauses.append(
                or_(
                    AlumniProfile.current_title.ilike("%Founder%"),
                    AlumniProfile.current_title.ilike("%CEO%"),
                    AlumniProfile.headline.ilike("%Founder%"),
                    AlumniProfile.bio.ilike("%Startup%"),
                )
            )

        if mentor_opt_in:
            criteria_clauses.append(MentorProfile.is_accepting_requests == True)

        if criteria_clauses:
            norm_logic = (logic or "AND").strip().upper()
            stmt = stmt.where(or_(*criteria_clauses) if norm_logic == "OR" else and_(*criteria_clauses))

        # Sorting
        norm_sort = (sort or "relevance").strip().lower()
        if norm_sort == "name_asc":
            stmt = stmt.order_by(User.first_name.asc(), User.last_name.asc())
        elif norm_sort == "year_desc":
            stmt = stmt.order_by(AlumniProfile.graduation_year.desc())
        elif norm_sort == "year_asc":
            stmt = stmt.order_by(AlumniProfile.graduation_year.asc())
        elif norm_sort == "company_asc":
            stmt = stmt.order_by(AlumniProfile.current_company.asc())
        else:
            stmt = stmt.order_by(AlumniProfile.updated_at.desc())

        # Count total
        count_stmt = select(func.count()).select_from(stmt.subquery())
        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar_one()

        # Paginate
        offset = (page - 1) * limit
        stmt = stmt.offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        items = list(result.scalars().all())

        return items, total

    async def get_by_user_or_profile_id(self, identifier: str) -> Optional[AlumniProfile]:
        """Retrieve alumni profile by profile ID or user ID.

        Returns None (not 500) for identifiers that are not valid UUIDs or do not
        match any record — the router converts None to a 404 response.
        """
        import uuid as _uuid
        # Reject non-UUID identifiers early on PostgreSQL to avoid casting exceptions
        bind = self.session.bind
        if bind is not None and bind.dialect.name == "postgresql":
            try:
                _uuid.UUID(identifier)
            except (ValueError, AttributeError):
                return None

        stmt = (
            select(AlumniProfile)
            .join(AlumniProfile.user)
            .options(selectinload(AlumniProfile.user))
            .where(or_(AlumniProfile.id == identifier, AlumniProfile.user_id == identifier))
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()
