"""
MSGI One — Alumni Discovery Domain Service
Implements: Search, filtering, privacy masking (FERPA/GDPR compliance).
Provides Phase 3 Tool Contract: search_alumni(filters, authenticated_user)
"""

import re
import time
from typing import Any, Dict, List

from fastapi import HTTPException, status

from src.core.dependencies import AuthenticatedUser
from src.schemas.business import AlumniDetailResponse, AlumniDirectoryItem
from src.services.synthetic_directory_data import (
    build_synthetic_alumni_records,
    build_synthetic_student_records,
)

# In-memory development repository populated with synthetic seed data (1,000 Alumni + 1,000 Students)
_BASE_SYNTHETIC_ALUMNI_STORE: List[Dict[str, Any]] = [
    {
        "id": "alumni-kenji-sato",
        "user_id": "user-kenji-001",
        "db_id": "8df49472-e52b-4ae2-8edd-6e61a32b3f05",
        "db_user_id": "53e6a936-b9a4-431e-aedc-3bf90dc63c3c",
        "full_name": "Kenji Sato",
        "avatar_url": None,
        "graduation_year": 2021,
        "degree": "B.Tech",
        "major": "Information Technology",
        "headline": "Staff AI Engineer at Rakuten Symphony",
        "current_company": "Rakuten Symphony",
        "current_title": "Staff AI Engineer",
        "industry": "Artificial Intelligence",
        "country": "Japan",
        "city": "Tokyo",
        "skills": ["Python", "Machine Learning", "PyTorch", "FastAPI", "Distributed Systems"],
        "is_verified": True,
        "mentor_opt_in": True,
        "is_profile_public": True,
        "bio": "Specialising in distributed deep learning infrastructure and large language model serving.",
        "advisory_topics": ["AI Career Pathways", "Transitioning to Industry in Japan", "Graduate Studies"],
    },
    {
        "id": "alumni-ananya-sharma",
        "user_id": "user-ananya-002",
        "db_id": "f5e5d95b-9bdb-4ce7-8045-2640dcaa714b",
        "db_user_id": "2003cfcc-0883-4b9b-99f3-21d35769ac78",
        "full_name": "Ananya Sharma",
        "avatar_url": None,
        "graduation_year": 2019,
        "degree": "B.Tech",
        "major": "Computer Science",
        "headline": "Senior Product Manager at Microsoft",
        "current_company": "Microsoft",
        "current_title": "Senior Product Manager",
        "industry": "Cloud Computing",
        "country": "India",
        "city": "Bengaluru",
        "skills": ["Product Strategy", "Cloud Architecture", "Azure", "AI Ops", "Agile"],
        "is_verified": True,
        "mentor_opt_in": True,
        "is_profile_public": True,
        "bio": "Guiding next-generation engineers in transitioning from code to technical product ownership.",
        "advisory_topics": ["Product Management", "Enterprise Cloud Strategy", "Resume Review"],
    },
    {
        "id": "alumni-david-chen",
        "user_id": "user-david-003",
        "db_id": "ae0952b1-7398-4c53-a12a-e03d78c5c99b",
        "db_user_id": "40ad6af6-4833-4646-a60d-c98d5b8d8d9a",
        "full_name": "David Chen",
        "avatar_url": None,
        "graduation_year": 2022,
        "degree": "B.Tech",
        "major": "Information Technology",
        "headline": "Founding Robotics Engineer at Stealth Robotics",
        "current_company": "Stealth Robotics",
        "current_title": "Robotics Engineer",
        "industry": "Artificial Intelligence",
        "country": "United States",
        "city": "San Francisco",
        "skills": ["Python", "ROS 2", "Embedded C++", "Computer Vision", "Machine Learning"],
        "is_verified": True,
        "mentor_opt_in": False,
        "is_profile_public": True,
        "bio": "Autonomous mobile robotics navigation and visual SLAM pipeline developer.",
        "advisory_topics": [],
    },
    {
        "id": "alumni-aditya-kulkarni",
        "user_id": "demo-berlin-1",
        "full_name": "Aditya Kulkarni (Demo)",
        "avatar_url": None,
        "graduation_year": 2021,
        "degree": "M.S. Autonomous Systems (TU Munich)",
        "major": "Computer Science",
        "headline": "Autonomous Systems Engineer at Bosch Mobility • M.S. TU Munich",
        "current_company": "Bosch Mobility",
        "current_title": "Autonomous Systems Engineer",
        "industry": "Automotive & AI",
        "country": "Germany",
        "city": "Berlin",
        "skills": ["C++", "Control Systems", "Python", "ROS 2"],
        "is_verified": True,
        "mentor_opt_in": True,
        "is_profile_public": True,
        "bio": "Pursued Master's in Germany after MSEC; mentoring students on MS applications and European automotive AI.",
        "advisory_topics": ["Higher Studies", "MS in Germany", "Autonomous Systems"],
    },
    {
        "id": "alumni-neha-iyer",
        "user_id": "demo-sg-1",
        "full_name": "Neha Iyer (Demo)",
        "avatar_url": None,
        "graduation_year": 2022,
        "degree": "B.Tech",
        "major": "Information Technology",
        "headline": "Co-Founder & Cloud Solutions Architect at Grab Partner Startup",
        "current_company": "Grab",
        "current_title": "Co-Founder & Cloud Architect",
        "industry": "Mobility & Cloud",
        "country": "Singapore",
        "city": "Singapore",
        "skills": ["AWS", "Go", "Geo-Spatial", "Kubernetes"],
        "is_verified": True,
        "mentor_opt_in": True,
        "is_profile_public": True,
        "bio": "Entrepreneur and geo-spatial SaaS builder mentoring student founders.",
        "advisory_topics": ["Startups", "Entrepreneurship", "Cloud Architecture"],
    },
    {
        "id": "alumni-yuki-tanaka",
        "user_id": "user-yuki-004",
        "db_id": "f657068c-55b6-473f-abf4-37a04f61746a",
        "db_user_id": "3354cd49-3a64-459d-9d42-4e02af6528ad",
        "full_name": "Yuki Tanaka",
        "avatar_url": None,
        "graduation_year": 2020,
        "degree": "B.Tech",
        "major": "Information Technology",
        "headline": "Full-Stack Tech Lead at Mercari",
        "current_company": "Mercari",
        "current_title": "Tech Lead",
        "industry": "E-Commerce",
        "country": "Japan",
        "city": "Tokyo",
        "skills": ["Go", "TypeScript", "Microservices", "GCP", "Kubernetes"],
        "is_verified": True,
        "mentor_opt_in": True,
        "is_profile_public": True,
        "bio": "High-throughput marketplace architectures and backend developer enablement.",
        "advisory_topics": ["Backend Engineering in Tokyo", "Microservices Patterns"],
    },
    {
        "id": "alumni-unverified-test",
        "user_id": "user-unverified-005",
        "full_name": "Unverified Alumnus",
        "avatar_url": None,
        "graduation_year": 2023,
        "degree": "B.Tech",
        "major": "Information Technology",
        "headline": "Software Intern",
        "current_company": "Startup",
        "current_title": "Intern",
        "industry": "Technology",
        "country": "India",
        "city": "Chennai",
        "skills": ["Java"],
        "is_verified": False,
        "mentor_opt_in": False,
        "is_profile_public": True,
    },
    {
        "id": "alumni-private-test",
        "user_id": "user-private-006",
        "full_name": "Private Alumnus",
        "avatar_url": None,
        "graduation_year": 2018,
        "degree": "B.Tech",
        "major": "Information Technology",
        "headline": "Confidential Staff",
        "current_company": "Defense Tech",
        "current_title": "Researcher",
        "industry": "Security",
        "country": "Japan",
        "city": "Tokyo",
        "skills": ["Cryptography"],
        "is_verified": True,
        "mentor_opt_in": False,
        "is_profile_public": False,  # Opted out of public directory
    },
]

_SYNTHETIC_ALUMNI_STORE: List[Dict[str, Any]] = build_synthetic_alumni_records(
    _BASE_SYNTHETIC_ALUMNI_STORE, target_total=1000
)
_SYNTHETIC_STUDENT_STORE: List[Dict[str, Any]] = build_synthetic_student_records(target_total=1000)

_HIGHER_STUDIES_RE = re.compile(r"ms|m\.s|m\.tech|phd|mba|graduate studies|master", re.IGNORECASE)
_ENTREPRENEUR_RE = re.compile(r"founder|co-founder|founding|ceo|startup|entrepreneur", re.IGNORECASE)


def search_alumni(
    filters: Dict[str, Any],
    authenticated_user: AuthenticatedUser,
) -> Dict[str, Any]:
    """
    Core Domain Service & Phase 3 Tool Contract.
    Searches 1,000+ alumni records using SOP-compliant AND/OR multi-parameter filtering,
    deduplication, privacy enforcement, sorting, facets, and pagination.
    """
    t0 = time.perf_counter()
    query = (filters.get("query") or "").strip().lower()
    department = (filters.get("department") or "").strip().lower()
    industry = (filters.get("industry") or "").strip().lower()
    country = (filters.get("country") or "").strip().lower()
    location = (filters.get("location") or "").strip().lower()
    company = (filters.get("company") or "").strip().lower()
    designation = (filters.get("designation") or "").strip().lower()
    skill = (filters.get("skill") or "").strip().lower()
    graduation_year = filters.get("graduation_year")
    higher_studies = bool(filters.get("higher_studies", False))
    entrepreneur = bool(filters.get("entrepreneur", False))
    mentor_opt_in = bool(filters.get("mentor_opt_in", False))
    logic = str(filters.get("logic") or "AND").strip().upper()
    if logic not in ("AND", "OR"):
        logic = "AND"
    sort_mode = str(filters.get("sort") or "relevance").strip().lower()
    verified_only = filters.get("verified_only", True)
    page = max(1, int(filters.get("page", 1)))
    limit = min(50, max(1, int(filters.get("limit", 20))))

    filtered: List[AlumniDirectoryItem] = []
    seen_ids = set()
    facet_years = set()
    facet_depts = set()
    facet_industries = set()

    for item in _SYNTHETIC_ALUMNI_STORE:
        # Privacy guard: Hide profiles that have opted out of public directory
        if not item.get("is_profile_public", True):
            continue

        # Verification check
        if verified_only and not item.get("is_verified", False):
            continue

        # Deduplicate records
        rec_id = str(item.get("id", "")).lower()
        if rec_id in seen_ids:
            continue
        seen_ids.add(rec_id)

        if item.get("graduation_year"):
            facet_years.add(int(item["graduation_year"]))
        if item.get("major"):
            facet_depts.add(item["major"])
        if item.get("industry"):
            facet_industries.add(item["industry"])

        # Free-text keyword search
        if query:
            searchable = (
                f"{item['full_name']} {item.get('headline', '')} {item.get('current_company', '')} "
                f"{item.get('current_title', '')} {item.get('major', '')} {item.get('city', '')} "
                f"{item.get('country', '')} {' '.join(item.get('skills', []))}"
            ).lower()
            if query not in searchable:
                continue

        # Structured SOP filters (combined via AND / OR)
        checks: List[bool] = []
        if department:
            checks.append(department in item.get("major", "").lower())
        if industry:
            checks.append(industry in item.get("industry", "").lower())
        if country:
            checks.append(country in item.get("country", "").lower())
        if location:
            loc_txt = f"{item.get('city', '')} {item.get('country', '')}".lower()
            checks.append(location in loc_txt)
        if company:
            checks.append(company in (item.get("current_company") or "").lower())
        if designation:
            des_txt = f"{item.get('current_title', '')} {item.get('headline', '')}".lower()
            checks.append(designation in des_txt)
        if graduation_year:
            try:
                checks.append(int(graduation_year) == item.get("graduation_year"))
            except (TypeError, ValueError):
                checks.append(False)
        if skill:
            checks.append(any(skill in s.lower() for s in item.get("skills", [])))
        if higher_studies:
            hs_txt = f"{item.get('degree', '')} {item.get('headline', '')} {item.get('bio', '')} {' '.join(item.get('advisory_topics', []))}"
            checks.append(bool(item.get("is_higher_studies") or _HIGHER_STUDIES_RE.search(hs_txt)))
        if entrepreneur:
            ent_txt = f"{item.get('current_title', '')} {item.get('headline', '')} {item.get('current_company', '')} {item.get('bio', '')}"
            checks.append(bool(item.get("is_entrepreneur") or _ENTREPRENEUR_RE.search(ent_txt)))
        if mentor_opt_in:
            checks.append(bool(item.get("mentor_opt_in", False)))

        if checks:
            matched = all(checks) if logic == "AND" else any(checks)
            if not matched:
                continue

        # Return privacy-masked DTO (no emails, phone numbers, or exact residential coordinates)
        filtered.append(
            AlumniDirectoryItem(
                id=item["id"],
                user_id=item["user_id"],
                full_name=item["full_name"],
                avatar_url=item.get("avatar_url"),
                graduation_year=item["graduation_year"],
                degree=item["degree"],
                major=item["major"],
                headline=item.get("headline"),
                current_company=item.get("current_company"),
                current_title=item.get("current_title"),
                industry=item.get("industry"),
                country=item.get("country"),
                city=item.get("city"),
                skills=item.get("skills", []),
                is_verified=item.get("is_verified", False),
                mentor_opt_in=item.get("mentor_opt_in", False),
            )
        )

    if sort_mode == "name_asc":
        filtered.sort(key=lambda x: (x.full_name or "").lower())
    elif sort_mode == "year_desc":
        filtered.sort(key=lambda x: -(x.graduation_year or 0))
    elif sort_mode == "year_asc":
        filtered.sort(key=lambda x: x.graduation_year or 9999)
    elif sort_mode == "company_asc":
        filtered.sort(key=lambda x: (x.current_company or "zzz").lower())

    total_records = len(filtered)
    start_idx = (page - 1) * limit
    end_idx = start_idx + limit
    paginated_items = filtered[start_idx:end_idx]
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

    return {
        "items": paginated_items,
        "total": total_records,
        "page": page,
        "limit": limit,
        "total_pages": (total_records + limit - 1) // limit if total_records > 0 else 0,
        "elapsed_ms": elapsed_ms,
        "facets": {
            "years": sorted(facet_years, reverse=True),
            "departments": sorted(facet_depts),
            "industries": sorted(facet_industries),
        },
    }


def search_msec_students(filters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Search 1,000+ MSEC student records for Alumni login with SOP-compliant AND/OR filtering,
    deduplication, sorting, facets, and pagination.
    """
    t0 = time.perf_counter()
    query = (filters.get("query") or "").strip().lower()
    department = (filters.get("department") or "").strip().lower()
    year_of_study = (filters.get("year_of_study") or "").strip().lower()
    skill = (filters.get("skill") or "").strip().lower()
    career_goal = (filters.get("career_goal") or "").strip().lower()
    expected_graduation_year = filters.get("expected_graduation_year")
    logic = str(filters.get("logic") or "AND").strip().upper()
    if logic not in ("AND", "OR"):
        logic = "AND"
    sort_mode = str(filters.get("sort") or "relevance").strip().lower()
    page = max(1, int(filters.get("page", 1)))
    limit = min(50, max(1, int(filters.get("limit", 20))))

    filtered: List[Dict[str, Any]] = []
    seen_ids = set()
    facet_depts = set()
    facet_years = set()
    facet_grad_years = set()

    for stu in _SYNTHETIC_STUDENT_STORE:
        rec_id = str(stu.get("id", "")).lower()
        if rec_id in seen_ids:
            continue
        seen_ids.add(rec_id)

        if stu.get("department"):
            facet_depts.add(stu["department"])
        if stu.get("year_of_study"):
            facet_years.add(stu["year_of_study"])
        if stu.get("expected_graduation_year"):
            facet_grad_years.add(int(stu["expected_graduation_year"]))

        if query:
            searchable = (
                f"{stu['full_name']} {stu['department']} {stu['roll_number']} "
                f"{stu['year_of_study']} {stu.get('career_goal', '')} {' '.join(stu.get('skills', []))}"
            ).lower()
            if query not in searchable:
                continue

        checks: List[bool] = []
        if department:
            checks.append(department in stu.get("department", "").lower())
        if year_of_study:
            checks.append(year_of_study in stu.get("year_of_study", "").lower())
        if skill:
            checks.append(any(skill in s.lower() for s in stu.get("skills", [])))
        if career_goal:
            checks.append(career_goal in stu.get("career_goal", "").lower())
        if expected_graduation_year:
            try:
                checks.append(int(expected_graduation_year) == int(stu.get("expected_graduation_year", 0)))
            except (TypeError, ValueError):
                checks.append(False)

        if checks:
            matched = all(checks) if logic == "AND" else any(checks)
            if not matched:
                continue

        filtered.append(stu)

    if sort_mode == "name_asc":
        filtered.sort(key=lambda x: (x.get("full_name") or "").lower())
    elif sort_mode == "year_desc":
        filtered.sort(key=lambda x: -(x.get("expected_graduation_year") or 0))
    elif sort_mode == "year_asc":
        filtered.sort(key=lambda x: x.get("expected_graduation_year") or 9999)

    total_records = len(filtered)
    start_idx = (page - 1) * limit
    paginated_items = filtered[start_idx:start_idx + limit]
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

    return {
        "items": paginated_items,
        "total": total_records,
        "page": page,
        "limit": limit,
        "total_pages": (total_records + limit - 1) // limit if total_records > 0 else 0,
        "elapsed_ms": elapsed_ms,
        "facets": {
            "departments": sorted(facet_depts),
            "years_of_study": sorted(facet_years),
            "graduation_years": sorted(facet_grad_years),
        },
    }


def get_alumni_by_id(
    alumni_id: str,
    authenticated_user: AuthenticatedUser,
) -> AlumniDetailResponse:
    """Retrieve individual alumni profile with public details."""
    match = next(
        (
            item for item in _SYNTHETIC_ALUMNI_STORE
            if item["id"] == alumni_id
            or item.get("alias_id") == alumni_id
            or item.get("user_id") == alumni_id
            or item.get("db_id") == alumni_id
            or item.get("db_user_id") == alumni_id
        ),
        None,
    )
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ENTITY_NOT_FOUND", "message": f"Alumni with ID '{alumni_id}' was not found."},
        )

    if not match.get("is_profile_public", True) and authenticated_user.id != match["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "PROFILE_PRIVATE", "message": "This alumni profile is private."},
        )

    return AlumniDetailResponse(
        id=match["id"],
        user_id=match["user_id"],
        full_name=match["full_name"],
        avatar_url=match.get("avatar_url"),
        graduation_year=match["graduation_year"],
        degree=match["degree"],
        major=match["major"],
        headline=match.get("headline"),
        current_company=match.get("current_company"),
        current_title=match.get("current_title"),
        industry=match.get("industry"),
        country=match.get("country"),
        city=match.get("city"),
        skills=match.get("skills", []),
        is_verified=match.get("is_verified", False),
        mentor_opt_in=match.get("mentor_opt_in", False),
        bio=match.get("bio"),
        advisory_topics=match.get("advisory_topics", []),
    )
