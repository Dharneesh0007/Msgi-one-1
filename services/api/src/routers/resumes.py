"""
MSGI One — Resume Builder & Workspace API Router
Endpoints:
  GET  /api/v1/resumes
  POST /api/v1/resumes/generate
  POST /api/v1/resumes
  PATCH /api/v1/resumes/{resume_id}
  POST /api/v1/resumes/{resume_id}/regenerate-section
  GET  /api/v1/resumes/{resume_id}/export-pdf
"""

from datetime import datetime, timezone
from typing import Any, Dict, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field

from src.core.dependencies import AuthenticatedUser, get_current_user
from src.schemas.user import StandardEnvelope
from src.services.resume_service import (
    _RESUME_VERSIONS_STORE,
    ResumeProfileInput,
    StructuredResumeContent,
    build_ats_pdf_bytes,
    generate_resume_preview,
    list_user_resumes,
    regenerate_resume_section,
    save_resume_version,
    update_resume_version,
)

router = APIRouter(prefix="/resumes", tags=["Resume Workspace"])


class ResumeGenerateRequest(BaseModel):
    profile: ResumeProfileInput
    template_id: Literal["classic_ats", "modern_executive", "academic_cv"] = "classic_ats"


class ResumeSaveRequest(BaseModel):
    title: str = Field(default="Primary Resume", min_length=1, max_length=120)
    template_id: Literal["classic_ats", "modern_executive", "academic_cv"] = "classic_ats"
    target_role: Optional[str] = Field(default=None, max_length=120)
    visibility: Literal["private", "recruiters_only", "public"] = "private"
    is_primary: bool = True
    confirm_replace: bool = False
    input_profile: ResumeProfileInput
    content: StructuredResumeContent


class ResumeUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=120)
    template_id: Optional[Literal["classic_ats", "modern_executive", "academic_cv"]] = None
    visibility: Optional[Literal["private", "recruiters_only", "public"]] = None
    content: Optional[StructuredResumeContent] = None


class RegenerateSectionRequest(BaseModel):
    section: Literal["summary", "professional_summary", "skills_grouped", "experience_bullets", "project_bullets"]


@router.get(
    "",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="List User Resume Versions & Templates",
)
def get_my_resumes(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=list_user_resumes(current_user),
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/generate",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Generate Structured Resume Preview via Gemini",
)
def generate_resume(
    body: ResumeGenerateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    _ = current_user
    preview = generate_resume_preview(body.profile, template_id=body.template_id)
    return StandardEnvelope(
        status="success",
        data=preview,
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Save Approved Resume Version",
)
def save_resume(
    body: ResumeSaveRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    saved = save_resume_version(
        user=current_user,
        title=body.title,
        template_id=body.template_id,
        input_profile=body.input_profile,
        content=body.content,
        target_role=body.target_role,
        visibility=body.visibility,
        is_primary=body.is_primary,
        confirm_replace=body.confirm_replace,
    )
    return StandardEnvelope(
        status="success",
        data=saved,
        timestamp=datetime.now(timezone.utc),
    )


@router.patch(
    "/{resume_id}",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Edit Saved Resume Sections or Visibility",
)
def patch_resume(
    resume_id: str,
    body: ResumeUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    updated = update_resume_version(
        user=current_user,
        resume_id=resume_id,
        title=body.title,
        template_id=body.template_id,
        visibility=body.visibility,
        content=body.content,
    )
    return StandardEnvelope(
        status="success",
        data=updated,
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/{resume_id}/regenerate-section",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Regenerate a Selected Resume Section",
)
def post_regenerate_section(
    resume_id: str,
    body: RegenerateSectionRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    updated = regenerate_resume_section(current_user, resume_id, body.section)
    return StandardEnvelope(
        status="success",
        data=updated,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/{resume_id}/export-pdf",
    summary="Export ATS-Friendly Resume PDF",
)
def export_resume_pdf(
    resume_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> Response:
    versions = _RESUME_VERSIONS_STORE.get(current_user.id, [])
    target = next((v for v in versions if v["id"] == resume_id), None)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "RESUME_NOT_FOUND", "message": "Resume version not found."},
        )
    pdf_bytes = build_ats_pdf_bytes(target)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="msgi_resume_{resume_id[:8]}.pdf"'},
    )
