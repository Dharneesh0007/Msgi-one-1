"""
MSGI One — Learning Academy Asynchronous Repository
Principle: Martin Fowler (Repository Pattern) & Abraham Silberschatz (Courseware & Enrollment Integrity).
Manages Learning Resources, Course Enrollments, and Student Skills.
"""

from datetime import datetime, timezone
from typing import List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models.ai import LearningResource
from src.db.models.extended import CourseEnrollment
from src.repositories.base import BaseRepository


class LearningRepository(BaseRepository[LearningResource]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(LearningResource, session)

    async def list_by_skill_and_difficulty(
        self,
        target_skill: Optional[str] = None,
        difficulty: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[LearningResource]:
        """List courseware filtered by skill and difficulty."""
        stmt = select(LearningResource)
        if target_skill:
            stmt = stmt.where(LearningResource.target_skill.ilike(f"%{target_skill}%"))
        if difficulty:
            stmt = stmt.where(LearningResource.difficulty == difficulty)

        stmt = stmt.order_by(LearningResource.rating.desc()).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_user_enrollments(self, user_id: str) -> List[CourseEnrollment]:
        """Get all course enrollments for a user."""
        stmt = (
            select(CourseEnrollment)
            .where(CourseEnrollment.user_id == user_id)
            .order_by(CourseEnrollment.enrolled_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_enrollment(self, user_id: str, resource_id: str) -> Optional[CourseEnrollment]:
        """Fetch enrollment record."""
        stmt = select(CourseEnrollment).where(
            CourseEnrollment.user_id == user_id,
            CourseEnrollment.resource_id == resource_id,
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_by_resource_id(self, resource_id: str) -> Optional[LearningResource]:
        """Fetch a single learning resource by its unique resource_id."""
        stmt = select(LearningResource).where(LearningResource.resource_id == resource_id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_user_enrollments_with_titles(self, user_id: str) -> List[Tuple[CourseEnrollment, str]]:
        """Get all course enrollments for a user along with course titles."""
        stmt = (
            select(CourseEnrollment, LearningResource.title)
            .join(LearningResource, LearningResource.resource_id == CourseEnrollment.resource_id)
            .where(CourseEnrollment.user_id == user_id)
            .order_by(CourseEnrollment.enrolled_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.all())

    async def update_progress(
        self, enrollment_id: str, user_id: str, progress_percentage: int
    ) -> Optional[Tuple[CourseEnrollment, str]]:
        """Update enrollment progress and status in PostgreSQL."""
        stmt = select(CourseEnrollment).where(
            CourseEnrollment.id == enrollment_id,
            CourseEnrollment.user_id == user_id,
        )
        enrollment = (await self.session.execute(stmt)).scalars().first()
        if not enrollment:
            return None
        enrollment.progress_percentage = progress_percentage
        if progress_percentage >= 100:
            enrollment.status = "completed"
            enrollment.completed_at = datetime.now(timezone.utc)
        elif progress_percentage > 0:
            enrollment.status = "in_progress"
            enrollment.completed_at = None
        else:
            enrollment.status = "enrolled"
            enrollment.completed_at = None
        await self.session.flush()
        res = await self.get_by_resource_id(enrollment.resource_id)
        return enrollment, (res.title if res else "")

    async def enroll(self, user_id: str, resource_id: str) -> CourseEnrollment:
        """Enroll user in courseware."""
        enrollment = CourseEnrollment(
            user_id=user_id,
            resource_id=resource_id,
            status="enrolled",
            progress_percentage=0,
        )
        self.session.add(enrollment)
        await self.session.flush()
        return enrollment
