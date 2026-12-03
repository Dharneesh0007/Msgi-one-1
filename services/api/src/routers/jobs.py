"""
MSGI One — CareerBridge API Router
Endpoints: GET /api/v1/jobs, GET /api/v1/jobs/{id}, POST /api/v1/jobs,
           POST /api/v1/jobs/{id}/applications, GET /api/v1/me/applications
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import AuthenticatedUser, get_current_user
from src.db.session import get_optional_db
from src.repositories.jobs_repository import JobsRepository
from src.schemas.business import (
    JobApplicationRequest,
    JobApplicationResponse,
    JobCreateRequest,
    JobResponse,
)
from src.schemas.user import StandardEnvelope
from src.services.jobs_service import (
    create_job,
    get_job_by_id,
    get_student_applications,
    search_jobs,
    submit_job_application,
)

router = APIRouter(tags=["CareerBridge"])


@router.get(
    "/jobs/referrals",
    response_model=StandardEnvelope[List[Dict[str, Any]]],
    summary="List Dedicated Alumni Referral Offers",
    description="Returns alumni-offered referral opportunities separate from general job board postings.",
)
async def list_alumni_referrals(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[List[Dict[str, Any]]]:
    referrals = [
        {
            "id": "ref-rakuten-001",
            "target_role": "ML Platform & LLM Infrastructure Engineer",
            "company": "Rakuten Symphony",
            "location": "Tokyo, Japan (Hybrid)",
            "referrer_name": "Kenji Sato",
            "referrer_title": "Staff AI Engineer",
            "referrer_grad_year": 2021,
            "slots_remaining": 3,
            "skills_sought": ["PyTorch", "FastAPI", "Rust", "Kubernetes"],
            "note": "Direct engineering team referral for MSEC graduates & final-year honors students.",
            "is_synthetic": False,
        },
        {
            "id": "ref-zoho-002",
            "target_role": "Backend & Cloud Systems Engineer",
            "company": "Zoho Corp",
            "location": "Chennai, India (Onsite)",
            "referrer_name": "Karthik Subramanian (Demo)",
            "referrer_title": "Lead Architect",
            "referrer_grad_year": 2018,
            "slots_remaining": 4,
            "skills_sought": ["Java", "System Design", "AWS", "Microservices"],
            "note": "Fast-track referral for core distributed systems & platform engineering tracks.",
            "is_synthetic": True,
        },
        {
            "id": "ref-monzo-003",
            "target_role": "Platform Security & Cloud Engineer",
            "company": "Monzo Bank",
            "location": "London, UK (Hybrid)",
            "referrer_name": "Lakshmi Venkat (Demo)",
            "referrer_title": "Cloud Security Lead",
            "referrer_grad_year": 2018,
            "slots_remaining": 2,
            "skills_sought": ["Kubernetes", "Terraform", "Go", "Zero Trust"],
            "note": "Alumni referral for cloud infrastructure and FinTech security roles.",
            "is_synthetic": True,
        },
        {
            "id": "ref-grab-004",
            "target_role": "Geo-Spatial Data & Streaming Engineer",
            "company": "Grab",
            "location": "Singapore (Hybrid)",
            "referrer_name": "Neha Iyer (Demo)",
            "referrer_title": "Cloud Solutions Architect",
            "referrer_grad_year": 2022,
            "slots_remaining": 3,
            "skills_sought": ["Go", "AWS", "Kafka", "Geo-Spatial"],
            "note": "Referral for real-time routing, maps, and streaming data infrastructure.",
            "is_synthetic": True,
        },
    ]
    return StandardEnvelope(
        status="success",
        data=referrals,
        timestamp=datetime.now(timezone.utc),
        meta={"total": len(referrals)},
    )


@router.get(
    "/jobs",
    response_model=StandardEnvelope[List[JobResponse]],
    summary="List Career Opportunities",
    description="Search active jobs and internships with automatic skill match analysis.",
)
async def list_jobs(
    opportunity_type: Optional[str] = Query(None, description="internship, full_time, contract"),
    country: Optional[str] = Query(None, description="Country filter"),
    workplace_type: Optional[str] = Query(None, description="remote, hybrid, onsite"),
    skill: Optional[str] = Query(None, description="Filter by required skill"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[JobResponse]]:
    if db is not None:
        repo = JobsRepository(db)
        rows = await repo.search_active_jobs(
            opportunity_type=opportunity_type,
            country=country,
            workplace_type=workplace_type,
        )
        jobs = [
            JobResponse(
                id=j.id,
                title=j.title,
                company=j.company,
                location=j.location,
                country=j.country,
                opportunity_type=j.opportunity_type,
                workplace_type=j.workplace_type,
                description=j.description,
                requirements=list(j.requirements or []),
                required_skills=list(j.required_skills or []),
                application_deadline=j.application_deadline,
                is_active=j.is_active,
                is_verified_listing=j.is_verified_listing,
                created_at=j.created_at,
            )
            for j in rows
            if not skill or any(skill.lower() in s.lower() for s in (j.required_skills or []))
        ]
        return StandardEnvelope(
            status="success",
            data=jobs,
            error=None,
            meta={"total": len(jobs), "persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    from src.services.discovery_service import _REAL_MEMBER_STORE
    from src.services.resume_service import _RESUME_VERSIONS_STORE

    resume_skills: List[str] = []
    resumes = _RESUME_VERSIONS_STORE.get(current_user.id, [])
    if resumes:
        inp = resumes[0].get("input_profile", {})
        resume_skills = [
            *inp.get("technical_skills", []),
            *inp.get("programming_languages", []),
            *inp.get("tools", []),
        ]
    member_skills = _REAL_MEMBER_STORE.get(current_user.id, {}).get("skills", [])
    resolved_skills = list(dict.fromkeys([*resume_skills, *member_skills])) or ["Python", "Machine Learning"]

    filters = {
        "opportunity_type": opportunity_type,
        "country": country,
        "workplace_type": workplace_type,
        "skill": skill,
        "student_skills": resolved_skills,
    }
    jobs = search_jobs(filters=filters, authenticated_user=current_user)
    return StandardEnvelope(
        status="success",
        data=jobs,
        error=None,
        meta={"total": len(jobs)},
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/jobs/{job_id}",
    response_model=StandardEnvelope[JobResponse],
    summary="Get Job Opportunity Details",
)
async def get_job(
    job_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[JobResponse]:
    if db is not None:
        repo = JobsRepository(db)
        j = await repo.get_by_id(job_id)
        if not j or not j.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Job '{job_id}' not found."},
            )
        job = JobResponse(
            id=j.id,
            title=j.title,
            company=j.company,
            location=j.location,
            country=j.country,
            opportunity_type=j.opportunity_type,
            workplace_type=j.workplace_type,
            description=j.description,
            requirements=list(j.requirements or []),
            required_skills=list(j.required_skills or []),
            application_deadline=j.application_deadline,
            is_active=j.is_active,
            is_verified_listing=j.is_verified_listing,
            created_at=j.created_at,
        )
        return StandardEnvelope(
            status="success",
            data=job,
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    job = get_job_by_id(job_id=job_id, authenticated_user=current_user)
    return StandardEnvelope(
        status="success",
        data=job,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/jobs",
    response_model=StandardEnvelope[JobResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create New Job Opportunity",
    description="Restricted to verified alumni and administrators.",
)
async def post_job(
    job_data: JobCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[JobResponse]:
    if db is not None:
        if not any(r in ("alumni", "admin") for r in current_user.roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "PERMISSION_DENIED", "message": "Only alumni or admins can post job referrals and opportunities."},
            )
        repo = JobsRepository(db)
        j = await repo.create_job(
            creator_id=current_user.id,
            title=job_data.title,
            company=job_data.company,
            location=job_data.location,
            country=job_data.country,
            opportunity_type=job_data.opportunity_type,
            workplace_type=job_data.workplace_type,
            description=job_data.description,
            requirements=job_data.requirements,
            required_skills=job_data.required_skills,
            application_deadline=job_data.application_deadline,
        )
        new_job = JobResponse(
            id=j.id,
            title=j.title,
            company=j.company,
            location=j.location,
            country=j.country,
            opportunity_type=j.opportunity_type,
            workplace_type=j.workplace_type,
            description=j.description,
            requirements=list(j.requirements or []),
            required_skills=list(j.required_skills or []),
            application_deadline=j.application_deadline,
            is_active=j.is_active,
            is_verified_listing=j.is_verified_listing,
            created_at=j.created_at,
        )
        return StandardEnvelope(
            status="success",
            data=new_job,
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    new_job = create_job(job_data=job_data, creator=current_user)
    return StandardEnvelope(
        status="success",
        data=new_job,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/jobs/{job_id}/applications",
    response_model=StandardEnvelope[JobApplicationResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Submit Application to Opportunity",
    description="Submits an application to an active job. Rejects duplicate submissions with HTTP 409.",
)
async def apply_to_job(
    job_id: str,
    application_data: JobApplicationRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[JobApplicationResponse]:
    if db is not None:
        repo = JobsRepository(db)
        job = await repo.get_by_id(job_id)
        if not job or not job.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Job '{job_id}' not found."},
            )
        existing = await repo.get_application(job_id=job_id, applicant_id=current_user.id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "DUPLICATE_APPLICATION", "message": "You have already applied to this opportunity."},
            )
        app_row = await repo.create_application(
            job_id=job_id,
            applicant_id=current_user.id,
            resume_url=application_data.resume_url,
            cover_note=application_data.cover_note,
        )
        application = JobApplicationResponse(
            id=app_row.id,
            job_id=app_row.job_id,
            job_title=job.title,
            company=job.company,
            applicant_id=app_row.applicant_id,
            status=app_row.status,
            cover_note=app_row.cover_note,
            submitted_at=app_row.created_at,
        )
        return StandardEnvelope(
            status="success",
            data=application,
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    application = submit_job_application(
        job_id=job_id,
        application_data=application_data,
        applicant=current_user,
    )
    return StandardEnvelope(
        status="success",
        data=application,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/me/applications",
    response_model=StandardEnvelope[List[JobApplicationResponse]],
    summary="Get My Submitted Job Applications",
)
async def list_my_applications(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[JobApplicationResponse]]:
    if db is not None:
        repo = JobsRepository(db)
        rows = await repo.get_user_applications(applicant_id=current_user.id)
        apps = [
            JobApplicationResponse(
                id=a.id,
                job_id=a.job_id,
                job_title=a.job.title if a.job else "",
                company=a.job.company if a.job else "",
                applicant_id=a.applicant_id,
                status=a.status,
                cover_note=a.cover_note,
                submitted_at=a.created_at,
            )
            for a in rows
        ]
        return StandardEnvelope(
            status="success",
            data=apps,
            error=None,
            meta={"total": len(apps), "persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    apps = get_student_applications(applicant=current_user)
    return StandardEnvelope(
        status="success",
        data=apps,
        error=None,
        meta={"total": len(apps)},
        timestamp=datetime.now(timezone.utc),
    )
