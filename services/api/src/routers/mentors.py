"""
MSGI One — MentorMatch API Router
Endpoints: GET /api/v1/mentors, GET /api/v1/mentors/{id}, POST /api/v1/mentor-requests,
           GET /api/v1/me/mentor-requests, PATCH /api/v1/mentor-requests/{id}
"""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import AuthenticatedUser, get_current_user
from src.db.session import get_optional_db
from src.repositories.mentor_repository import MentorRepository
from src.schemas.business import (
    MentorProfileResponse,
    MentorRequestCreate,
    MentorRequestResponse,
    MentorRequestStatusUpdate,
)
from src.schemas.user import StandardEnvelope
from src.services.mentor_service import (
    create_mentor_request,
    get_mentor_by_id,
    get_my_mentor_requests,
    search_mentors,
    update_mentor_request_status,
)

router = APIRouter(tags=["MentorMatch"])


def _mentor_name(m) -> str:
    if m and getattr(m, "user", None):
        name = f"{m.user.first_name or ''} {m.user.last_name or ''}".strip()
        if name:
            return name
    return "Verified Mentor"


def _mentor_company(m) -> str:
    if m and getattr(m, "alumni_profile", None) and m.alumni_profile.current_company:
        return m.alumni_profile.current_company
    return "MSGI Alumni Network"


def _mentor_title(m) -> str:
    if m and getattr(m, "alumni_profile", None) and m.alumni_profile.current_title:
        return m.alumni_profile.current_title
    return "Mentor"


def _to_mentor_response(m, country_override: Optional[str] = None) -> MentorProfileResponse:
    return MentorProfileResponse(
        id=m.id,
        user_id=m.user_id,
        full_name=_mentor_name(m),
        headline=m.bio or (m.alumni_profile.headline if getattr(m, "alumni_profile", None) and m.alumni_profile.headline else "Institutional Mentor"),
        current_company=_mentor_company(m),
        current_title=_mentor_title(m),
        country=country_override or "Global",
        advisory_topics=list(m.advisory_topics or []),
        is_accepting_requests=m.is_accepting_requests,
        max_active_mentees=m.max_active_mentees,
        current_active_mentees=m.current_active_mentees,
        available_slots=max(0, m.max_active_mentees - m.current_active_mentees),
    )


@router.get(
    "/mentors",
    response_model=StandardEnvelope[List[MentorProfileResponse]],
    summary="Discover Verified Alumni Mentors",
    description="Lists verified alumni who have opted in to mentoring with open capacity.",
)
async def list_mentors(
    topic: Optional[str] = Query(None, description="Advisory topic filter"),
    country: Optional[str] = Query(None, description="Country filter"),
    student_goal: Optional[str] = Query("AI Engineer", description="Student career target for ranking"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[MentorProfileResponse]]:
    if db is not None:
        repo = MentorRepository(db)
        rows = await repo.list_available_mentors(topic=topic)
        mentors = [
            _to_mentor_response(m, country_override=country)
            for m in rows
            if not topic or any(topic.lower() in t.lower() for t in (m.advisory_topics or []))
        ]
        return StandardEnvelope(
            status="success",
            data=mentors,
            error=None,
            meta={"total": len(mentors), "persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    filters = {
        "topic": topic,
        "country": country,
        "student_goal": student_goal,
    }
    mentors = search_mentors(filters=filters, authenticated_user=current_user)
    return StandardEnvelope(
        status="success",
        data=mentors,
        error=None,
        meta={"total": len(mentors)},
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/mentors/{mentor_id}",
    response_model=StandardEnvelope[MentorProfileResponse],
    summary="Get Mentor Profile Details",
)
async def get_mentor(
    mentor_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[MentorProfileResponse]:
    if db is not None:
        repo = MentorRepository(db)
        m = await repo.get_by_id(mentor_id)
        if not m:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Mentor '{mentor_id}' not found."},
            )
        mentor = MentorProfileResponse(
            id=m.id,
            user_id=m.user_id,
            full_name="Verified Mentor",
            headline=m.bio or "Institutional Mentor",
            current_company="MSGI Alumni Network",
            current_title="Mentor",
            country="Global",
            advisory_topics=list(m.advisory_topics or []),
            is_accepting_requests=m.is_accepting_requests,
            max_active_mentees=m.max_active_mentees,
            current_active_mentees=m.current_active_mentees,
            available_slots=max(0, m.max_active_mentees - m.current_active_mentees),
        )
        return StandardEnvelope(
            status="success",
            data=mentor,
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    mentor = get_mentor_by_id(mentor_id=mentor_id, authenticated_user=current_user)
    return StandardEnvelope(
        status="success",
        data=mentor,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/mentor-requests",
    response_model=StandardEnvelope[MentorRequestResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Submit Mentorship Request",
    description="Submits a request to an available mentor. Rejects if mentor capacity is full or request already pending.",
)
async def submit_mentor_request(
    request_data: MentorRequestCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[MentorRequestResponse]:
    if db is not None:
        repo = MentorRepository(db)
        mentor = await repo.get_by_id(request_data.mentor_id)
        if not mentor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Mentor '{request_data.mentor_id}' not found."},
            )
        if not mentor.is_accepting_requests or mentor.current_active_mentees >= mentor.max_active_mentees:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "MENTOR_CAPACITY_FULL", "message": "Mentor is not accepting new requests or is at full capacity."},
            )
        existing = await repo.get_active_request(mentor_id=mentor.id, student_id=current_user.id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "DUPLICATE_REQUEST", "message": "You already have a pending request with this mentor."},
            )
        req = await repo.create_request(
            mentor_id=mentor.id,
            student_id=current_user.id,
            topic=request_data.topic,
            career_goal=request_data.career_goal,
            message=request_data.message,
        )
        created_request = MentorRequestResponse(
            id=req.id,
            mentor_id=req.mentor_id,
            mentor_name="Verified Mentor",
            mentor_company="MSGI Alumni Network",
            student_id=req.student_id,
            student_name=f"{current_user.first_name or ''} {current_user.last_name or ''}".strip() or current_user.email,
            topic=req.topic,
            career_goal=req.career_goal,
            message=req.message,
            status=req.status,
            mentor_notes=req.mentor_notes,
            created_at=req.created_at,
            updated_at=req.updated_at,
        )
        return StandardEnvelope(
            status="success",
            data=created_request,
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    created_request = create_mentor_request(request_data=request_data, student=current_user)
    return StandardEnvelope(
        status="success",
        data=created_request,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/me/mentor-requests",
    response_model=StandardEnvelope[List[MentorRequestResponse]],
    summary="Get My Mentorship Requests",
    description="Returns all requests where the authenticated user is either the student or the mentor.",
)
async def list_my_mentor_requests(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[MentorRequestResponse]]:
    if db is not None:
        repo = MentorRepository(db)
        rows = await repo.get_user_requests(user_id=current_user.id)
        requests = [
            MentorRequestResponse(
                id=r.id,
                mentor_id=r.mentor_id,
                mentor_name=_mentor_name(r.mentor),
                mentor_company=_mentor_company(r.mentor),
                student_id=r.student_id,
                student_name=(
                    f"{r.student.first_name or ''} {r.student.last_name or ''}".strip() or r.student.email
                    if getattr(r, "student", None)
                    else current_user.email
                ),
                topic=r.topic,
                career_goal=r.career_goal,
                message=r.message,
                status=r.status,
                mentor_notes=r.mentor_notes,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
            for r in rows
        ]
        return StandardEnvelope(
            status="success",
            data=requests,
            error=None,
            meta={"total": len(requests), "persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    requests = get_my_mentor_requests(user=current_user)
    return StandardEnvelope(
        status="success",
        data=requests,
        error=None,
        meta={"total": len(requests)},
        timestamp=datetime.now(timezone.utc),
    )


@router.patch(
    "/mentor-requests/{request_id}",
    response_model=StandardEnvelope[MentorRequestResponse],
    summary="Update Mentorship Request Status",
    description="Allows mentors to accept/reject, or students to cancel pending requests.",
)
async def modify_mentor_request(
    request_id: str,
    status_data: MentorRequestStatusUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[MentorRequestResponse]:
    if db is not None:
        repo = MentorRepository(db)
        req = await repo.get_request_by_id(request_id)
        if not req:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Mentor request '{request_id}' not found."},
            )
        is_mentor_owner = req.mentor is not None and req.mentor.user_id == current_user.id
        is_student_owner = req.student_id == current_user.id
        if status_data.status == "cancelled":
            if not is_student_owner and "admin" not in current_user.roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail={"code": "FORBIDDEN_ACTION", "message": "Only the requesting student can cancel."},
                )
        elif not is_mentor_owner and "admin" not in current_user.roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN_ACTION", "message": "Only the assigned mentor can accept or reject requests."},
            )
        req = await repo.update_request_status(req, status_data.status, status_data.mentor_notes)
        updated = MentorRequestResponse(
            id=req.id,
            mentor_id=req.mentor_id,
            mentor_name="Verified Mentor",
            mentor_company="MSGI Alumni Network",
            student_id=req.student_id,
            student_name=req.student_id,
            topic=req.topic,
            career_goal=req.career_goal,
            message=req.message,
            status=req.status,
            mentor_notes=req.mentor_notes,
            created_at=req.created_at,
            updated_at=req.updated_at,
        )
        return StandardEnvelope(
            status="success",
            data=updated,
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    updated = update_mentor_request_status(
        request_id=request_id,
        status_update=status_data,
        user=current_user,
    )
    return StandardEnvelope(
        status="success",
        data=updated,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )
