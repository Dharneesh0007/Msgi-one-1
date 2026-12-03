"""
MSGI One — Extended P1 API Router
Covers:
  - Projects (Module 7: Collaboration & Innovation Hub)
  - Startups (Module 8: Startup Ecosystem)
  - Impact (Module 11: Giving & Social Impact — Volunteering Only)
"""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import AuthenticatedUser, get_current_user
from src.db.session import get_optional_db
from src.repositories.extended_repository import ExtendedRepository
from src.schemas.extended import StartupConnectionRequest, VolunteerInterestRequest
from src.schemas.user import StandardEnvelope
from src.services.extended_service import (
    ImpactProgrammeItem,
    ProjectItem,
    ProjectMemberItem,
    StartupConnectionItem,
    StartupItem,
    VolunteerInterestItem,
    create_startup_connection,
    get_impact_programme,
    get_my_projects,
    get_project_by_id,
    get_startup_by_id,
    join_project_request,
    list_impact_programmes,
    list_projects,
    list_startups,
    register_volunteer_interest,
)

router = APIRouter(tags=["Extended P1 Modules"])


# -----------------------------------------------------------------------------
# MODULE 7: PROJECTS
# -----------------------------------------------------------------------------

@router.get(
    "/projects",
    response_model=StandardEnvelope[List[ProjectItem]],
    summary="List Collaborative Projects",
)
async def get_projects(
    skill: Optional[str] = Query(None, description="Filter by required skill"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[ProjectItem]]:
    if db is not None:
        repo = ExtendedRepository(db)
        rows, names_map, member_ids = await repo.list_projects(
            user_id=current_user.id, skill=skill, limit=limit, offset=offset
        )
        items = [
            ProjectItem(
                id=str(p.id),
                title=p.title,
                description=p.description,
                owner_id=str(p.owner_id),
                owner_name=names_map.get(str(p.owner_id), "MSGI Member"),
                required_skills=list(p.required_skills or []),
                status=p.status,
                member_count=p.member_count,
                created_at=p.created_at.isoformat() if p.created_at else "",
                is_member=str(p.id) in member_ids,
            )
            for p in rows
        ]
        return StandardEnvelope[List[ProjectItem]](
            status="success",
            data=items,
            timestamp=datetime.now(timezone.utc),
            meta={"total": len(items), "limit": limit, "offset": offset, "persistence": "database"},
        )

    items = list_projects(skill=skill, user=current_user)
    return StandardEnvelope[List[ProjectItem]](
        status="success",
        data=items,
        timestamp=datetime.now(timezone.utc),
        meta={"total": len(items)},
    )


@router.get(
    "/projects/me",
    response_model=StandardEnvelope[List[ProjectMemberItem]],
    summary="Get My Collaborative Projects",
)
async def get_user_projects(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[ProjectMemberItem]]:
    if db is not None:
        repo = ExtendedRepository(db)
        rows = await repo.get_my_projects(user_id=current_user.id)
        items = [
            ProjectMemberItem(
                id=str(m.id),
                project_id=str(m.project_id),
                project_title=title,
                user_id=str(m.user_id),
                role=m.role,
                status=m.status,
                created_at=m.created_at.isoformat() if m.created_at else "",
            )
            for m, title in rows
        ]
        return StandardEnvelope[List[ProjectMemberItem]](
            status="success",
            data=items,
            timestamp=datetime.now(timezone.utc),
            meta={"total": len(items), "persistence": "database"},
        )

    items = get_my_projects(user=current_user)
    return StandardEnvelope[List[ProjectMemberItem]](
        status="success",
        data=items,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/projects/{project_id}",
    response_model=StandardEnvelope[ProjectItem],
    summary="Get Project Details",
)
async def get_project(
    project_id: str = Path(..., description="Project ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[ProjectItem]:
    if db is not None:
        repo = ExtendedRepository(db)
        p, owner_name, is_member = await repo.get_project_detail(
            project_id=project_id, user_id=current_user.id
        )
        res = ProjectItem(
            id=str(p.id),
            title=p.title,
            description=p.description,
            owner_id=str(p.owner_id),
            owner_name=owner_name,
            required_skills=list(p.required_skills or []),
            status=p.status,
            member_count=p.member_count,
            created_at=p.created_at.isoformat() if p.created_at else "",
            is_member=is_member,
        )
        return StandardEnvelope[ProjectItem](
            status="success",
            data=res,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    res = get_project_by_id(project_id=project_id, user=current_user)
    return StandardEnvelope[ProjectItem](
        status="success",
        data=res,
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/projects/{project_id}/join-requests",
    response_model=StandardEnvelope[ProjectMemberItem],
    status_code=status.HTTP_201_CREATED,
    summary="Apply to Join a Project",
)
async def apply_project(
    project_id: str = Path(..., description="Project ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[ProjectMemberItem]:
    if db is not None:
        repo = ExtendedRepository(db)
        m, project_title = await repo.join_project_request(
            project_id=project_id, user_id=current_user.id
        )
        record = ProjectMemberItem(
            id=str(m.id),
            project_id=str(m.project_id),
            project_title=project_title,
            user_id=str(m.user_id),
            role=m.role,
            status=m.status,
            created_at=m.created_at.isoformat() if m.created_at else "",
        )
        return StandardEnvelope[ProjectMemberItem](
            status="success",
            data=record,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    record = join_project_request(project_id=project_id, user=current_user)
    return StandardEnvelope[ProjectMemberItem](
        status="success",
        data=record,
        timestamp=datetime.now(timezone.utc),
    )


# -----------------------------------------------------------------------------
# MODULE 8: STARTUPS
# -----------------------------------------------------------------------------

@router.get(
    "/startups",
    response_model=StandardEnvelope[List[StartupItem]],
    summary="List Alumni and Student Startups",
)
async def get_startups(
    industry: Optional[str] = Query(None, description="Industry filter"),
    stage: Optional[str] = Query(None, description="Stage filter"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[StartupItem]]:
    if db is not None:
        repo = ExtendedRepository(db)
        rows, names_map = await repo.list_startups(
            industry=industry, stage=stage, limit=limit, offset=offset
        )
        items = [
            StartupItem(
                id=str(s.id),
                name=s.name,
                founder_id=str(s.founder_id),
                founder_name=names_map.get(str(s.founder_id), "MSGI Founder"),
                industry=s.industry,
                stage=s.stage,
                tagline=s.tagline,
                website_url=s.website_url,
                seeking_mentors=s.seeking_mentors,
                seeking_talent=s.seeking_talent,
                is_verified=s.is_verified,
                created_at=s.created_at.isoformat() if s.created_at else "",
            )
            for s in rows
        ]
        return StandardEnvelope[List[StartupItem]](
            status="success",
            data=items,
            timestamp=datetime.now(timezone.utc),
            meta={"total": len(items), "limit": limit, "offset": offset, "persistence": "database"},
        )

    items = list_startups(industry=industry, stage=stage)
    return StandardEnvelope[List[StartupItem]](
        status="success",
        data=items,
        timestamp=datetime.now(timezone.utc),
        meta={"total": len(items)},
    )


@router.get(
    "/startups/{startup_id}",
    response_model=StandardEnvelope[StartupItem],
    summary="Get Startup Details",
)
async def get_startup(
    startup_id: str = Path(..., description="Startup ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[StartupItem]:
    if db is not None:
        repo = ExtendedRepository(db)
        s, founder_name = await repo.get_startup_by_id(startup_id=startup_id)
        res = StartupItem(
            id=str(s.id),
            name=s.name,
            founder_id=str(s.founder_id),
            founder_name=founder_name,
            industry=s.industry,
            stage=s.stage,
            tagline=s.tagline,
            website_url=s.website_url,
            seeking_mentors=s.seeking_mentors,
            seeking_talent=s.seeking_talent,
            is_verified=s.is_verified,
            created_at=s.created_at.isoformat() if s.created_at else "",
        )
        return StandardEnvelope[StartupItem](
            status="success",
            data=res,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    res = get_startup_by_id(startup_id=startup_id)
    return StandardEnvelope[StartupItem](
        status="success",
        data=res,
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/startups/{startup_id}/connection-requests",
    response_model=StandardEnvelope[StartupConnectionItem],
    status_code=status.HTTP_201_CREATED,
    summary="Request Introduction to a Startup Founder",
)
async def request_startup_intro(
    startup_id: str = Path(..., description="Startup ID"),
    request: StartupConnectionRequest = ...,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[StartupConnectionItem]:
    if db is not None:
        repo = ExtendedRepository(db)
        conn, startup_name = await repo.create_startup_connection(
            startup_id=startup_id,
            user_id=current_user.id,
            intent=request.intent,
            message=request.message,
        )
        record = StartupConnectionItem(
            id=str(conn.id),
            startup_id=str(conn.startup_id),
            startup_name=startup_name,
            user_id=str(conn.user_id),
            intent=conn.intent,
            message=conn.message,
            status=conn.status,
            created_at=conn.created_at.isoformat() if conn.created_at else "",
        )
        return StandardEnvelope[StartupConnectionItem](
            status="success",
            data=record,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    record = create_startup_connection(
        startup_id=startup_id,
        intent=request.intent,
        message=request.message,
        user=current_user,
    )
    return StandardEnvelope[StartupConnectionItem](
        status="success",
        data=record,
        timestamp=datetime.now(timezone.utc),
    )


# -----------------------------------------------------------------------------
# MODULE 11: IMPACT
# -----------------------------------------------------------------------------

@router.get(
    "/impact/programmes",
    response_model=StandardEnvelope[List[ImpactProgrammeItem]],
    summary="List Social Impact & Volunteering Programmes",
)
async def get_programmes(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[ImpactProgrammeItem]]:
    if db is not None:
        repo = ExtendedRepository(db)
        rows, names_map, reg_ids = await repo.list_impact_programmes(
            user_id=current_user.id, limit=limit, offset=offset
        )
        items = [
            ImpactProgrammeItem(
                id=str(p.id),
                title=p.title,
                description=p.description,
                coordinator_name=names_map.get(str(p.coordinator_id), "MSGI Coordinator"),
                programme_type=p.programme_type,
                target_volunteers=p.target_volunteers,
                current_volunteers=p.current_volunteers,
                is_active=p.is_active,
                created_at=p.created_at.isoformat() if p.created_at else "",
                is_registered=str(p.id) in reg_ids,
            )
            for p in rows
        ]
        return StandardEnvelope[List[ImpactProgrammeItem]](
            status="success",
            data=items,
            timestamp=datetime.now(timezone.utc),
            meta={"total": len(items), "limit": limit, "offset": offset, "persistence": "database"},
        )

    items = list_impact_programmes(user=current_user)
    return StandardEnvelope[List[ImpactProgrammeItem]](
        status="success",
        data=items,
        timestamp=datetime.now(timezone.utc),
        meta={"total": len(items)},
    )


@router.get(
    "/impact/programmes/{programme_id}",
    response_model=StandardEnvelope[ImpactProgrammeItem],
    summary="Get Impact Programme Details",
)
async def get_programme_detail(
    programme_id: str = Path(..., description="Impact Programme ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[ImpactProgrammeItem]:
    if db is not None:
        repo = ExtendedRepository(db)
        p, coord_name, is_registered = await repo.get_impact_programme(
            programme_id=programme_id, user_id=current_user.id
        )
        res = ImpactProgrammeItem(
            id=str(p.id),
            title=p.title,
            description=p.description,
            coordinator_name=coord_name,
            programme_type=p.programme_type,
            target_volunteers=p.target_volunteers,
            current_volunteers=p.current_volunteers,
            is_active=p.is_active,
            created_at=p.created_at.isoformat() if p.created_at else "",
            is_registered=is_registered,
        )
        return StandardEnvelope[ImpactProgrammeItem](
            status="success",
            data=res,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    res = get_impact_programme(programme_id=programme_id, user=current_user)
    return StandardEnvelope[ImpactProgrammeItem](
        status="success",
        data=res,
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/impact/programmes/{programme_id}/volunteer-interest",
    response_model=StandardEnvelope[VolunteerInterestItem],
    status_code=status.HTTP_201_CREATED,
    summary="Register Volunteer Interest for a Programme",
)
async def express_volunteer_interest(
    programme_id: str = Path(..., description="Impact Programme ID"),
    request: VolunteerInterestRequest = ...,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[VolunteerInterestItem]:
    if db is not None:
        repo = ExtendedRepository(db)
        v, programme_title = await repo.register_volunteer_interest(
            programme_id=programme_id,
            user_id=current_user.id,
            interest_note=request.interest_note,
        )
        record = VolunteerInterestItem(
            id=str(v.id),
            programme_id=str(v.programme_id),
            programme_title=programme_title,
            user_id=str(v.user_id),
            interest_note=v.interest_note,
            status=v.status,
            created_at=v.created_at.isoformat() if v.created_at else "",
        )
        return StandardEnvelope[VolunteerInterestItem](
            status="success",
            data=record,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    record = register_volunteer_interest(
        programme_id=programme_id,
        interest_note=request.interest_note,
        user=current_user,
    )
    return StandardEnvelope[VolunteerInterestItem](
        status="success",
        data=record,
        timestamp=datetime.now(timezone.utc),
    )
