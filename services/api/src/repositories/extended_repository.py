"""
MSGI One — Extended Modules Asynchronous Repository
Covers Module 7 (Projects), Module 8 (Startups), and Module 11 (Impact & Volunteering).
Principles: Martin Fowler (Repository Pattern), Abraham Silberschatz (Referential & Uniqueness Invariants).
"""

from typing import Dict, List, Optional, Set, Tuple

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models.extended import (
    ImpactProgramme,
    Project,
    ProjectMember,
    Startup,
    StartupConnectionRequest,
    VolunteerInterest,
)
from src.db.models.user import User
from src.repositories.base import BaseRepository


class ExtendedRepository(BaseRepository[Project]):
    """Asynchronous PostgreSQL repository for Projects, Startups, and Impact Programmes."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Project, session)

    async def _get_user_names_map(self, user_ids: List[str]) -> Dict[str, str]:
        """Batch-fetch user display names to avoid N+1 queries."""
        unique_ids = [uid for uid in set(user_ids) if uid]
        if not unique_ids:
            return {}
        stmt = select(User.id, User.first_name, User.last_name).where(User.id.in_(unique_ids))
        rows = (await self.session.execute(stmt)).all()
        return {
            str(uid): f"{first or ''} {last or ''}".strip() or "MSGI Member"
            for uid, first, last in rows
        }

    # -------------------------------------------------------------------------
    # MODULE 7: PROJECTS
    # -------------------------------------------------------------------------

    async def list_projects(
        self,
        user_id: str,
        skill: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Project], Dict[str, str], Set[str]]:
        """List collaborative projects with optional skill filter and pagination."""
        stmt = select(Project).order_by(Project.created_at.desc()).offset(offset).limit(limit)
        projects = list((await self.session.execute(stmt)).scalars().all())
        if skill:
            needle = skill.lower()
            projects = [
                p for p in projects
                if any(needle in s.lower() for s in (p.required_skills or []))
                or needle in p.title.lower()
            ]
        names_map = await self._get_user_names_map([str(p.owner_id) for p in projects])
        member_stmt = select(ProjectMember.project_id).where(ProjectMember.user_id == user_id)
        member_project_ids = {str(pid) for pid in (await self.session.execute(member_stmt)).scalars().all()}
        return projects, names_map, member_project_ids

    async def get_project_detail(self, project_id: str, user_id: str) -> Tuple[Project, str, bool]:
        """Fetch a single project or raise 404."""
        project = await self.get_by_id(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "PROJECT_NOT_FOUND", "message": f"Project {project_id} not found."},
            )
        names_map = await self._get_user_names_map([str(project.owner_id)])
        m_stmt = select(ProjectMember.id).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
        is_member = (await self.session.execute(m_stmt)).scalars().first() is not None
        return project, names_map.get(str(project.owner_id), "MSGI Member"), is_member

    async def get_my_projects(self, user_id: str) -> List[Tuple[ProjectMember, str]]:
        """Return project memberships for the authenticated user."""
        stmt = (
            select(ProjectMember, Project.title)
            .join(Project, Project.id == ProjectMember.project_id)
            .where(ProjectMember.user_id == user_id)
            .order_by(ProjectMember.created_at.desc())
        )
        return list((await self.session.execute(stmt)).all())

    async def join_project_request(self, project_id: str, user_id: str) -> Tuple[ProjectMember, str]:
        """Submit a project join request with duplicate check and atomic member count update."""
        project = await self.get_by_id(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "PROJECT_NOT_FOUND", "message": f"Project {project_id} not found."},
            )
        existing_stmt = select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
        if (await self.session.execute(existing_stmt)).scalars().first() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "ALREADY_PROJECT_MEMBER", "message": "You have already applied or joined this project."},
            )
        member = ProjectMember(
            project_id=project_id,
            user_id=user_id,
            role="contributor",
            status="pending",
        )
        self.session.add(member)
        project.member_count += 1
        await self.session.flush()
        return member, project.title

    # -------------------------------------------------------------------------
    # MODULE 8: STARTUPS
    # -------------------------------------------------------------------------

    async def list_startups(
        self,
        industry: Optional[str] = None,
        stage: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Startup], Dict[str, str]]:
        """List startups with optional industry/stage filters and pagination."""
        stmt = select(Startup)
        if industry:
            stmt = stmt.where(Startup.industry.ilike(f"%{industry}%"))
        if stage:
            stmt = stmt.where(func.lower(Startup.stage) == stage.lower())
        stmt = stmt.order_by(Startup.created_at.desc()).offset(offset).limit(limit)
        startups = list((await self.session.execute(stmt)).scalars().all())
        names_map = await self._get_user_names_map([str(s.founder_id) for s in startups])
        return startups, names_map

    async def get_startup_by_id(self, startup_id: str) -> Tuple[Startup, str]:
        """Fetch a startup by ID or raise 404."""
        stmt = select(Startup).where(Startup.id == startup_id)
        startup = (await self.session.execute(stmt)).scalars().first()
        if not startup:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "STARTUP_NOT_FOUND", "message": f"Startup {startup_id} not found."},
            )
        names_map = await self._get_user_names_map([str(startup.founder_id)])
        return startup, names_map.get(str(startup.founder_id), "MSGI Founder")

    async def create_startup_connection(
        self,
        startup_id: str,
        user_id: str,
        intent: str,
        message: str,
    ) -> Tuple[StartupConnectionRequest, str]:
        """Request an introduction to a startup founder."""
        startup, _ = await self.get_startup_by_id(startup_id)
        existing_stmt = select(StartupConnectionRequest).where(
            StartupConnectionRequest.startup_id == startup_id,
            StartupConnectionRequest.user_id == user_id,
        )
        if (await self.session.execute(existing_stmt)).scalars().first() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "DUPLICATE_CONNECTION", "message": "You already requested a connection with this startup."},
            )
        conn = StartupConnectionRequest(
            startup_id=startup_id,
            user_id=user_id,
            intent=intent,
            message=message,
            status="pending",
        )
        self.session.add(conn)
        await self.session.flush()
        return conn, startup.name

    # -------------------------------------------------------------------------
    # MODULE 11: IMPACT PROGRAMMES
    # -------------------------------------------------------------------------

    async def list_impact_programmes(
        self,
        user_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[ImpactProgramme], Dict[str, str], Set[str]]:
        """List active social impact programmes with registration state."""
        stmt = (
            select(ImpactProgramme)
            .where(ImpactProgramme.is_active == True)
            .order_by(ImpactProgramme.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        progs = list((await self.session.execute(stmt)).scalars().all())
        names_map = await self._get_user_names_map([str(p.coordinator_id) for p in progs])
        reg_stmt = select(VolunteerInterest.programme_id).where(VolunteerInterest.user_id == user_id)
        reg_ids = {str(pid) for pid in (await self.session.execute(reg_stmt)).scalars().all()}
        return progs, names_map, reg_ids

    async def get_impact_programme(self, programme_id: str, user_id: str) -> Tuple[ImpactProgramme, str, bool]:
        """Fetch an impact programme by ID or raise 404."""
        stmt = select(ImpactProgramme).where(ImpactProgramme.id == programme_id)
        prog = (await self.session.execute(stmt)).scalars().first()
        if not prog:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "PROGRAMME_NOT_FOUND", "message": f"Impact programme {programme_id} not found."},
            )
        names_map = await self._get_user_names_map([str(prog.coordinator_id)])
        reg_stmt = select(VolunteerInterest.id).where(
            VolunteerInterest.programme_id == programme_id,
            VolunteerInterest.user_id == user_id,
        )
        is_registered = (await self.session.execute(reg_stmt)).scalars().first() is not None
        return prog, names_map.get(str(prog.coordinator_id), "MSGI Coordinator"), is_registered

    async def register_volunteer_interest(
        self,
        programme_id: str,
        user_id: str,
        interest_note: str,
    ) -> Tuple[VolunteerInterest, str]:
        """Register volunteer interest for a programme with duplicate check."""
        prog, _, _ = await self.get_impact_programme(programme_id, user_id)
        existing_stmt = select(VolunteerInterest).where(
            VolunteerInterest.programme_id == programme_id,
            VolunteerInterest.user_id == user_id,
        )
        if (await self.session.execute(existing_stmt)).scalars().first() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "ALREADY_REGISTERED", "message": "You have already registered volunteer interest for this programme."},
            )
        interest = VolunteerInterest(
            programme_id=programme_id,
            user_id=user_id,
            interest_note=interest_note,
            status="registered",
        )
        self.session.add(interest)
        prog.current_volunteers += 1
        await self.session.flush()
        return interest, prog.title
