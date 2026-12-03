"""
MSGI One — Global Alumni Connect Asynchronous Repository
Covers Module 2 (Aggregated Consented Locations & International Chapters).
Principles: Privacy-Preserving Aggregation (counts < 3 suppressed) & Martin Fowler Repository Pattern.
"""

from typing import Dict, List, Set, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models.core import AlumniChapter
from src.db.models.user import AlumniLocation, User
from src.repositories.base import BaseRepository
from src.schemas.business import ChapterResponse, LocationAggregationItem


class GlobalRepository(BaseRepository[AlumniLocation]):
    """Asynchronous PostgreSQL repository for Global Alumni Connect."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AlumniLocation, session)

    async def get_aggregated_locations(self, min_count: int = 3) -> List[LocationAggregationItem]:
        """Aggregate consented public alumni locations by country/city, suppressing counts < min_count."""
        chapter_stmt = select(AlumniChapter.country, AlumniChapter.city)
        chapter_pairs: Set[Tuple[str, str]] = {
            (c.lower(), city.lower())
            for c, city in (await self.session.execute(chapter_stmt)).all()
        }

        loc_stmt = (
            select(
                AlumniLocation.country_name,
                AlumniLocation.city,
                func.count(AlumniLocation.id).label("cnt"),
            )
            .where(AlumniLocation.is_public == True)
            .group_by(AlumniLocation.country_name, AlumniLocation.city)
            .having(func.count(AlumniLocation.id) >= min_count)
            .order_by(func.count(AlumniLocation.id).desc())
        )
        rows = (await self.session.execute(loc_stmt)).all()
        return [
            LocationAggregationItem(
                country=country,
                city=city,
                alumni_count=int(cnt),
                is_active_chapter=(country.lower(), city.lower()) in chapter_pairs,
            )
            for country, city, cnt in rows
        ]

    async def list_chapters(self, limit: int = 50, offset: int = 0) -> List[ChapterResponse]:
        """List institutional alumni chapters with lead names and consented member counts."""
        stmt = (
            select(AlumniChapter)
            .order_by(AlumniChapter.country.asc(), AlumniChapter.city.asc())
            .offset(offset)
            .limit(limit)
        )
        chapters = list((await self.session.execute(stmt)).scalars().all())
        if not chapters:
            return []

        lead_ids = [str(c.lead_alumni_id) for c in chapters if c.lead_alumni_id]
        lead_names: Dict[str, str] = {}
        if lead_ids:
            u_stmt = select(User.id, User.first_name, User.last_name).where(User.id.in_(set(lead_ids)))
            for uid, first, last in (await self.session.execute(u_stmt)).all():
                lead_names[str(uid)] = f"{first or ''} {last or ''}".strip() or "Chapter Lead"

        cnt_stmt = (
            select(AlumniLocation.country_name, AlumniLocation.city, func.count(AlumniLocation.id))
            .where(AlumniLocation.is_public == True)
            .group_by(AlumniLocation.country_name, AlumniLocation.city)
        )
        city_counts: Dict[Tuple[str, str], int] = {
            (c.lower(), city.lower()): int(cnt)
            for c, city, cnt in (await self.session.execute(cnt_stmt)).all()
        }

        return [
            ChapterResponse(
                id=str(ch.id),
                name=ch.name,
                city=ch.city,
                country=ch.country,
                region=ch.region,
                lead_alumni_name=lead_names.get(str(ch.lead_alumni_id)) if ch.lead_alumni_id else None,
                description=ch.description,
                member_count=city_counts.get((ch.country.lower(), ch.city.lower()), 0),
            )
            for ch in chapters
        ]
