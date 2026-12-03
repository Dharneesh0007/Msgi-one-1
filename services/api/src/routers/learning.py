"""
MSGI One — Learning Academy API Router (Module 9)
Endpoints:
  GET   /api/v1/learning/resources
  GET   /api/v1/learning/resources/{id}
  POST  /api/v1/learning/enrollments
  GET   /api/v1/learning/me
  PATCH /api/v1/learning/progress/{id}
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import AuthenticatedUser, get_current_user
from src.db.session import get_optional_db
from src.repositories.learning_repository import LearningRepository
from src.schemas.extended import EnrollmentRequest, ProgressUpdateRequest
from src.schemas.user import StandardEnvelope
from src.services.external_learning_service import (
    get_ai_learning_advice,
    search_external_courses,
    toggle_course_bookmark,
)
from src.services.learning_service import (
    CourseEnrollmentItem,
    LearningResourceItem,
    enroll_in_course,
    get_learning_resource,
    get_my_learning,
    list_learning_resources,
    update_learning_progress,
)

router = APIRouter(prefix="/learning", tags=["Learning Academy"])


@router.get(
    "/resources",
    response_model=StandardEnvelope[List[LearningResourceItem]],
    summary="List Learning Courseware Resources",
)
async def get_resources(
    skill: Optional[str] = Query(None, description="Filter by skill or title"),
    difficulty: Optional[str] = Query(None, description="Filter by difficulty"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[LearningResourceItem]]:
    if db is not None:
        repo = LearningRepository(db)
        rows = await repo.list_by_skill_and_difficulty(target_skill=skill, difficulty=difficulty)
        items = [
            LearningResourceItem(
                resource_id=r.resource_id,
                title=r.title,
                provider=r.provider,
                target_skill=r.target_skill,
                difficulty=r.difficulty,
                duration_hours=float(r.duration_hours or 0),
                url=r.url,
                rating=float(r.rating or 4.5),
            )
            for r in rows
        ]
        return StandardEnvelope[List[LearningResourceItem]](
            status="success",
            data=items,
            timestamp=datetime.now(timezone.utc),
            meta={"total": len(items), "persistence": "database"},
        )

    items = list_learning_resources(skill=skill, difficulty=difficulty)
    return StandardEnvelope[List[LearningResourceItem]](
        status="success",
        data=items,
        timestamp=datetime.now(timezone.utc),
        meta={"total": len(items)},
    )


class LearningAdvisorRequest(BaseModel):
    goal: str = Field(..., min_length=3, max_length=300)


@router.get("/external", response_model=StandardEnvelope[Dict[str, Any]], summary="Search External Courses (Udemy, Coursera, edX, NPTEL)")
def get_external_courses(
    query: Optional[str] = Query(None),
    provider_name: Optional[str] = Query(None, alias="provider"),
    subject: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    saved_only: bool = Query(False),
    page: int = Query(1, ge=1),
    limit: int = Query(12, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    data = search_external_courses(
        viewer=current_user,
        query=query,
        provider_name=provider_name,
        subject=subject,
        difficulty=difficulty,
        category=category,
        saved_only=saved_only,
        page=page,
        limit=limit,
    )
    return StandardEnvelope(status="success", data=data, timestamp=datetime.now(timezone.utc))


@router.post("/bookmarks/{course_id}", response_model=StandardEnvelope[Dict[str, Any]], summary="Bookmark or Unbookmark External Course")
def post_bookmark_course(
    course_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=toggle_course_bookmark(current_user, course_id),
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/advisor", response_model=StandardEnvelope[Dict[str, Any]], summary="AI Learning Advisor Pathway")
def post_learning_advisor(
    body: LearningAdvisorRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=get_ai_learning_advice(current_user, body.goal),
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/resources/{resource_id}",
    response_model=StandardEnvelope[LearningResourceItem],
    summary="Get Learning Resource Details",
)
async def get_resource_details(
    resource_id: str = Path(..., description="Courseware resource ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[LearningResourceItem]:
    if db is not None:
        repo = LearningRepository(db)
        r = await repo.get_by_resource_id(resource_id)
        if not r:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Learning resource '{resource_id}' not found."},
            )
        res = LearningResourceItem(
            resource_id=r.resource_id,
            title=r.title,
            provider=r.provider,
            target_skill=r.target_skill,
            difficulty=r.difficulty,
            duration_hours=float(r.duration_hours or 0),
            url=r.url,
            rating=float(r.rating or 4.5),
        )
        return StandardEnvelope[LearningResourceItem](
            status="success",
            data=res,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    res = get_learning_resource(resource_id=resource_id)
    return StandardEnvelope[LearningResourceItem](
        status="success",
        data=res,
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/enrollments",
    response_model=StandardEnvelope[CourseEnrollmentItem],
    status_code=status.HTTP_201_CREATED,
    summary="Enroll in a Learning Resource",
)
async def create_enrollment(
    request: EnrollmentRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[CourseEnrollmentItem]:
    if db is not None:
        repo = LearningRepository(db)
        existing = await repo.get_enrollment(user_id=current_user.id, resource_id=request.resource_id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "DUPLICATE_ENROLLMENT", "message": "Already enrolled in this resource."},
            )
        enr = await repo.enroll(user_id=current_user.id, resource_id=request.resource_id)
        record = CourseEnrollmentItem(
            id=str(enr.id),
            user_id=str(enr.user_id),
            resource_id=enr.resource_id,
            course_title=getattr(enr, "course_title", None) or "",
            status=enr.status,
            progress_percentage=enr.progress_percentage,
            enrolled_at=enr.enrolled_at.isoformat() if enr.enrolled_at else "",
            completed_at=enr.completed_at.isoformat() if getattr(enr, "completed_at", None) else None,
            updated_at=enr.updated_at.isoformat() if getattr(enr, "updated_at", None) else (enr.enrolled_at.isoformat() if enr.enrolled_at else ""),
        )
        return StandardEnvelope[CourseEnrollmentItem](
            status="success",
            data=record,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    record = enroll_in_course(resource_id=request.resource_id, user=current_user)
    return StandardEnvelope[CourseEnrollmentItem](
        status="success",
        data=record,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/me",
    response_model=StandardEnvelope[List[CourseEnrollmentItem]],
    summary="Get My Active Enrollments and Progress",
)
async def get_my_enrollments(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[CourseEnrollmentItem]]:
    if db is not None:
        repo = LearningRepository(db)
        rows = await repo.get_user_enrollments_with_titles(user_id=current_user.id)
        items = [
            CourseEnrollmentItem(
                id=str(e.id),
                user_id=str(e.user_id),
                resource_id=e.resource_id,
                course_title=course_title or "",
                progress_percentage=e.progress_percentage,
                status=e.status,
                enrolled_at=e.enrolled_at.isoformat() if e.enrolled_at else "",
                completed_at=e.completed_at.isoformat() if e.completed_at else None,
                updated_at=e.updated_at.isoformat() if e.updated_at else "",
            )
            for e, course_title in rows
        ]
        return StandardEnvelope[List[CourseEnrollmentItem]](
            status="success",
            data=items,
            timestamp=datetime.now(timezone.utc),
            meta={"enrolled_count": len(items), "persistence": "database"},
        )

    items = get_my_learning(user=current_user)
    return StandardEnvelope[List[CourseEnrollmentItem]](
        status="success",
        data=items,
        timestamp=datetime.now(timezone.utc),
        meta={"enrolled_count": len(items)},
    )


@router.patch(
    "/progress/{enrollment_id}",
    response_model=StandardEnvelope[CourseEnrollmentItem],
    summary="Update Course Progress Percentage",
)
async def update_progress(
    enrollment_id: str = Path(..., description="Enrollment record ID"),
    request: ProgressUpdateRequest = ...,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[CourseEnrollmentItem]:
    if db is not None:
        repo = LearningRepository(db)
        updated = await repo.update_progress(
            enrollment_id=enrollment_id,
            user_id=current_user.id,
            progress_percentage=request.progress_percentage,
        )
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Enrollment '{enrollment_id}' not found."},
            )
        enr, course_title = updated
        record = CourseEnrollmentItem(
            id=str(enr.id),
            user_id=str(enr.user_id),
            resource_id=enr.resource_id,
            course_title=course_title or "",
            progress_percentage=enr.progress_percentage,
            status=enr.status,
            enrolled_at=enr.enrolled_at.isoformat() if enr.enrolled_at else "",
            completed_at=enr.completed_at.isoformat() if enr.completed_at else None,
            updated_at=enr.updated_at.isoformat() if enr.updated_at else "",
        )
        return StandardEnvelope[CourseEnrollmentItem](
            status="success",
            data=record,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    record = update_learning_progress(
        enrollment_id=enrollment_id,
        progress_percentage=request.progress_percentage,
        user=current_user,
    )
    return StandardEnvelope[CourseEnrollmentItem](
        status="success",
        data=record,
        timestamp=datetime.now(timezone.utc),
    )
