"""
MSGI One — Alumni Network API Router
Endpoints: GET /api/v1/alumni, GET /api/v1/alumni/search, GET /api/v1/alumni/{id}
"""

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import AuthenticatedUser, get_current_user, require_role
from src.db.models.core import Job
from src.db.models.user import AlumniProfile, StudentProfile, User
from src.db.session import get_optional_db
from src.repositories.alumni_repository import AlumniRepository
from src.schemas.business import AlumniDetailResponse, AlumniDirectoryItem
from src.schemas.user import StandardEnvelope
from src.services.alumni_service import get_alumni_by_id, search_alumni, search_msec_students

router = APIRouter(prefix="/alumni", tags=["Alumni Network"])


@router.get(
    "",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Search Alumni Directory",
    description="Multi-parameter search over alumni profiles with FERPA/GDPR contact masking.",
)
@router.get(
    "/search",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Search Alumni Directory (Alias)",
    include_in_schema=False,
)
async def list_alumni(
    query: Optional[str] = Query(None, description="Free-text search by name, company, skill"),
    department: Optional[str] = Query(None, description="Department or major filter"),
    industry: Optional[str] = Query(None, description="Industry filter"),
    country: Optional[str] = Query(None, description="Country filter"),
    location: Optional[str] = Query(None, description="City or country filter"),
    company: Optional[str] = Query(None, description="Company filter"),
    designation: Optional[str] = Query(None, description="Title or designation filter"),
    skill: Optional[str] = Query(None, description="Skill filter"),
    graduation_year: Optional[int] = Query(None, description="Graduation year filter"),
    higher_studies: bool = Query(False, description="Filter alumni who pursued MS/M.Tech/PhD/MBA"),
    entrepreneur: bool = Query(False, description="Filter founders / entrepreneurs"),
    mentor_opt_in: bool = Query(False, description="Filter mentors available"),
    logic: str = Query("AND", description="Combine structured filters with AND or OR"),
    sort: str = Query("relevance", description="Sort: relevance, name_asc, year_desc, year_asc, company_asc"),
    verified_only: bool = Query(True, description="Filter for institutional verified status"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=50),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[Dict[str, Any]]:
    """Search and filter directory records."""
    filters = {
        "query": query,
        "department": department,
        "industry": industry,
        "country": country,
        "location": location,
        "company": company,
        "designation": designation,
        "skill": skill,
        "graduation_year": graduation_year,
        "higher_studies": higher_studies,
        "entrepreneur": entrepreneur,
        "mentor_opt_in": mentor_opt_in,
        "logic": logic,
        "sort": sort,
        "verified_only": verified_only,
        "page": page,
        "limit": limit,
    }
    if db is not None:
        repo = AlumniRepository(db)
        rows, total = await repo.search_directory(
            query=query,
            department=department,
            industry=industry,
            country=country,
            location=location,
            company=company,
            designation=designation,
            skill=skill,
            graduation_year=graduation_year,
            higher_studies=higher_studies,
            entrepreneur=entrepreneur,
            mentor_opt_in=mentor_opt_in,
            logic=logic,
            sort=sort,
            verified_only=verified_only,
            page=page,
            limit=limit,
        )
        items = []
        for ap in rows:
            loc = ap.user.location if ap.user and ap.user.location and ap.user.location.is_public else None
            email_val = ap.user.email if ap.user else ""
            provenance = "synthetic_demo" if email_val.endswith("@example.msgi.edu") else (
                "institutional_verified" if (ap.user and ap.user.is_verified) else "user_registered"
            )
            item = AlumniDirectoryItem(
                id=ap.id,
                user_id=ap.user_id,
                full_name=f"{ap.user.first_name or ''} {ap.user.last_name or ''}".strip() or "Verified Alumnus",
                avatar_url=ap.user.avatar_url if ap.user else None,
                graduation_year=ap.graduation_year,
                degree=ap.degree,
                major=ap.major,
                headline=ap.headline,
                current_company=ap.current_company,
                current_title=ap.current_title,
                industry=ap.industry,
                city=loc.city if loc else None,
                country=loc.country_name if loc else None,
                is_verified=ap.user.is_verified if ap.user else False,
            ).model_dump()
            item["provenance"] = provenance
            # Expose synthetic demo email for local pitch demo; keep real user emails masked unless self
            if ap.user and ap.user.email and (ap.user.email.endswith("@synthetic.msgi.local") or ap.user_id == current_user.id):
                item["email"] = ap.user.email
            item["bio"] = ap.bio
            items.append(item)
        result = {"items": items, "total": total, "page": page, "limit": limit}
        return StandardEnvelope(
            status="success",
            data=result,
            error=None,
            meta={"filters": {k: v for k, v in filters.items() if v is not None}, "persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    result = search_alumni(filters=filters, authenticated_user=current_user)
    return StandardEnvelope(
        status="success",
        data=result,
        error=None,
        meta={"filters": {k: v for k, v in filters.items() if v is not None}},
        timestamp=datetime.now(timezone.utc),
    )


def _normalize_company_key(raw_name: str) -> str:
    cleaned = re.sub(r"[,\.]", " ", raw_name.strip().lower())
    cleaned = re.sub(r"\b(inc|incorporated|corp|corporation|ltd|limited|llc|pvt)\b", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


@router.get(
    "/companies",
    response_model=StandardEnvelope[List[Dict[str, Any]]],
    summary="List Verified Alumni Companies",
    description="Aggregates normalized companies from verified alumni profiles and active CareerBridge jobs.",
)
async def list_alumni_companies(
    query: Optional[str] = Query(None, description="Filter companies by name or industry"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[Dict[str, Any]]]:
    if db is None:
        return StandardEnvelope(status="success", data=[], timestamp=datetime.now(timezone.utc), meta={"total": 0})

    ap_stmt = (
        select(AlumniProfile, User)
        .join(User, AlumniProfile.user_id == User.id)
        .where(
            User.is_active == True,
            User.is_verified == True,
            User.deleted_at.is_(None),
            AlumniProfile.current_company.isnot(None),
        )
    )
    ap_rows = (await db.execute(ap_stmt)).all()

    job_stmt = select(Job).where(Job.is_active == True)
    job_rows = (await db.execute(job_stmt)).scalars().all()

    grouped: Dict[str, Dict[str, Any]] = {}
    for ap, u in ap_rows:
        comp_name = (ap.current_company or "").strip()
        if not comp_name:
            continue
        key = _normalize_company_key(comp_name)
        entry = grouped.setdefault(
            key,
            {
                "key": key,
                "name": comp_name,
                "industries": set(),
                "alumni_user_ids": set(),
                "alumni": [],
                "jobs": [],
                "locations": set(),
            },
        )
        if len(comp_name) < len(entry["name"]):
            entry["name"] = comp_name
        if ap.industry:
            entry["industries"].add(ap.industry)
        uid = str(u.id)
        if uid not in entry["alumni_user_ids"]:
            entry["alumni_user_ids"].add(uid)
            entry["alumni"].append(
                {
                    "id": str(ap.id),
                    "user_id": uid,
                    "full_name": f"{u.first_name or ''} {u.last_name or ''}".strip() or "Verified Alumnus",
                    "current_title": ap.current_title,
                    "graduation_year": ap.graduation_year,
                    "major": ap.major,
                }
            )

    for job in job_rows:
        comp_name = (job.company or "").strip()
        if not comp_name:
            continue
        key = _normalize_company_key(comp_name)
        entry = grouped.setdefault(
            key,
            {
                "key": key,
                "name": comp_name,
                "industries": set(),
                "alumni_user_ids": set(),
                "alumni": [],
                "jobs": [],
                "locations": set(),
            },
        )
        if job.location:
            entry["locations"].add(job.location)
        entry["jobs"].append(
            {
                "id": str(job.id),
                "title": job.title,
                "location": job.location,
                "opportunity_type": job.opportunity_type,
            }
        )

    q = (query or "").strip().lower()
    results = []
    for entry in grouped.values():
        if len(entry["alumni_user_ids"]) == 0:
            continue
        industries_list = sorted(entry["industries"])
        if q and q not in entry["name"].lower() and not any(q in ind.lower() for ind in industries_list):
            continue
        results.append(
            {
                "key": entry["key"],
                "name": entry["name"],
                "industry": industries_list[0] if industries_list else "Technology & Institutional Partner",
                "industries": industries_list,
                "alumni_count": len(entry["alumni_user_ids"]),
                "job_count": len(entry["jobs"]),
                "locations": sorted(entry["locations"]),
                "alumni": entry["alumni"],
                "jobs": entry["jobs"],
            }
        )

    results.sort(key=lambda x: (-x["alumni_count"], -x["job_count"], x["name"].lower()))
    return StandardEnvelope(
        status="success",
        data=results,
        timestamp=datetime.now(timezone.utc),
        meta={"total": len(results), "persistence": "database"},
    )


@router.get(
    "/msec-students",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="List MSEC Students for Alumni",
    description="Returns MSEC student directory rows with year of study, department, roll number, and interests.",
)
async def list_msec_students(
    query: Optional[str] = Query(None, description="Search name, department, roll number, or year"),
    department: Optional[str] = Query(None, description="Filter by department"),
    year_of_study: Optional[str] = Query(None, description="Filter by year of study (1st-4th Year)"),
    expected_graduation_year: Optional[int] = Query(None, description="Filter by expected graduation batch"),
    skill: Optional[str] = Query(None, description="Filter by student skill"),
    career_goal: Optional[str] = Query(None, description="Filter by career goal"),
    logic: str = Query("AND", description="Combine filters with AND or OR"),
    sort: str = Query("relevance", description="Sort: relevance, name_asc, year_desc, year_asc"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=50),
    current_user: AuthenticatedUser = Depends(require_role(["alumni", "admin"])),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[Dict[str, Any]]:
    """Return paginated MSEC students with SOP filtering for alumni networking."""
    if db is None:
        result = search_msec_students(
            {
                "query": query,
                "department": department,
                "year_of_study": year_of_study,
                "expected_graduation_year": expected_graduation_year,
                "skill": skill,
                "career_goal": career_goal,
                "logic": logic,
                "sort": sort,
                "page": page,
                "limit": limit,
            }
        )
        return StandardEnvelope(
            status="success",
            data=result,
            timestamp=datetime.now(timezone.utc),
        )

    stmt = (
        select(StudentProfile, User)
        .join(User, StudentProfile.user_id == User.id)
        .where(User.is_active.is_(True), User.deleted_at.is_(None))
    )

    if department:
        stmt = stmt.where(StudentProfile.department.ilike(f"%{department.strip()}%"))

    if query and query.strip():
        q = f"%{query.strip()}%"
        stmt = stmt.where(
            or_(
                User.first_name.ilike(q),
                User.last_name.ilike(q),
                StudentProfile.department.ilike(q),
                StudentProfile.roll_number.ilike(q),
                StudentProfile.degree_program.ilike(q),
            )
        )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = int((await db.execute(count_stmt)).scalar() or 0)

    offset = (page - 1) * limit
    rows = (
        await db.execute(
            stmt.order_by(
                StudentProfile.enrollment_year.asc(),
                StudentProfile.department.asc(),
                User.first_name.asc(),
            )
            .offset(offset)
            .limit(limit)
        )
    ).all()

    ordinal_map = {1: "1st Year", 2: "2nd Year", 3: "3rd Year", 4: "4th Year"}
    items = []
    for sp, u in rows:
        year_num = max(1, min(4, 2027 - int(sp.enrollment_year)))
        year_label = ordinal_map.get(year_num, f"{year_num} Year")
        full_name = f"{u.first_name} {u.last_name}".strip()
        email_val = u.email if ("admin" in current_user.roles and (u.email or "").endswith("@synthetic.msgi.local")) else None
        items.append(
            {
                "id": str(sp.id),
                "user_id": str(u.id),
                "full_name": full_name,
                "email": email_val,
                "institution": "MSEC",
                "roll_number": sp.roll_number,
                "department": sp.department,
                "year_of_study": year_label,
                "enrollment_year": sp.enrollment_year,
                "expected_graduation_year": sp.expected_graduation_year,
                "degree_program": sp.degree_program,
                "skills": list(sp.career_interests or []),
                "is_verified": bool(u.is_verified),
            }
        )

    return StandardEnvelope(
        status="success",
        data={"items": items, "total": total, "page": page, "limit": limit},
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/{alumni_id}",
    response_model=StandardEnvelope[AlumniDetailResponse],
    summary="Get Detailed Alumni Profile",
    description="Retrieves public professional biography, skills, and mentoring topics without private contact info.",
)
async def get_alumni(
    alumni_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[AlumniDetailResponse]:
    """Retrieve individual profile by ID."""
    if db is not None:
        repo = AlumniRepository(db)
        ap = await repo.get_by_user_or_profile_id(alumni_id)
        if not ap or not ap.user or not ap.user.is_active or ap.user.deleted_at is not None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Alumni profile '{alumni_id}' not found."},
            )
        detail = AlumniDetailResponse(
            id=ap.id,
            user_id=ap.user_id,
            full_name=f"{ap.user.first_name or ''} {ap.user.last_name or ''}".strip() or "Verified Alumnus",
            avatar_url=ap.user.avatar_url,
            graduation_year=ap.graduation_year,
            degree=ap.degree,
            major=ap.major,
            headline=ap.headline,
            current_company=ap.current_company,
            current_title=ap.current_title,
            industry=ap.industry,
            bio=ap.bio,
            is_verified=ap.user.is_verified,
        )
        return StandardEnvelope(
            status="success",
            data=detail,
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    result = get_alumni_by_id(alumni_id=alumni_id, authenticated_user=current_user)
    return StandardEnvelope(
        status="success",
        data=result,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )
