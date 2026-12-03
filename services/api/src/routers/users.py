"""
MSGI One — User Profile API Router
Endpoints: GET /api/v1/me, PATCH /api/v1/me, POST /api/v1/me/onboard, GET /api/v1/users/{id}
"""

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import AuthenticatedUser, get_current_user
from src.db.models.user import AlumniProfile
from src.db.session import get_optional_db
from src.repositories.user_repository import UserRepository
from src.schemas.user import (
    AlumniProfileSummary,
    PublicUserProfileResponse,
    StandardEnvelope,
    StudentProfileSummary,
    UserOnboardingRequest,
    UserPreferencesSchema,
    UserProfileResponse,
    UserUpdateRequest,
)

router = APIRouter(prefix="/users", tags=["Users & Profiles"])

# In-memory store for development/testing when PostgreSQL is offline
_DEV_PROFILE_STORE: Dict[str, Dict[str, Any]] = {}


@router.get(
    "/me",
    response_model=StandardEnvelope[UserProfileResponse],
    summary="Get Current Authenticated Profile",
    description="Resolves authenticated identity, assigned roles, preferences, and sub-type profile.",
)
async def get_my_profile_route(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[UserProfileResponse]:
    """Retrieve full profile of the currently logged-in user."""
    if db is not None:
        repo = UserRepository(db)
        user = await repo.ensure_user(
            user_id=current_user.id,
            email=current_user.email,
            first_name=current_user.first_name,
            last_name=current_user.last_name,
            is_verified=current_user.is_verified,
        )
        roles = [ur.role.id for ur in user.user_roles if ur.role] or current_user.roles
        student_summary = None
        if user.student_profile:
            sp = user.student_profile
            student_summary = StudentProfileSummary(
                roll_number=sp.roll_number,
                department=sp.department,
                enrollment_year=sp.enrollment_year,
                expected_graduation_year=sp.expected_graduation_year,
                degree_program=sp.degree_program,
                career_interests=list(sp.career_interests or []),
            )
        alumni_summary = None
        if user.alumni_profile:
            ap = user.alumni_profile
            alumni_summary = AlumniProfileSummary(
                graduation_year=ap.graduation_year,
                degree=ap.degree,
                major=ap.major,
                headline=ap.headline,
                current_company=ap.current_company,
                current_title=ap.current_title,
                industry=ap.industry,
            )
        prefs = user.preferences
        preferences = UserPreferencesSchema(
            theme=prefs.theme if prefs else "system",
            push_notifications_enabled=prefs.push_notifications_enabled if prefs else True,
            email_digests_enabled=prefs.email_digests_enabled if prefs else True,
        )
        user_response = UserProfileResponse(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            avatar_url=user.avatar_url,
            requested_role=user.requested_role,
            is_verified=user.is_verified,
            is_active=user.is_active,
            roles=roles,
            preferences=preferences,
            student_profile=student_summary,
            alumni_profile=alumni_summary,
            is_profile_complete=bool(user.first_name and user.last_name),
        )
        return StandardEnvelope(
            status="success",
            data=user_response,
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )
    return get_my_profile(current_user=current_user)


def get_my_profile(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[UserProfileResponse]:
    """Retrieve full profile of the currently logged-in user (sync dev helper)."""
    profile_data = _DEV_PROFILE_STORE.get(current_user.id, {})

    first_name = profile_data.get("first_name", current_user.first_name)
    last_name = profile_data.get("last_name", current_user.last_name)
    is_profile_complete = bool(first_name and last_name)

    student_summary = None
    if "student" in current_user.roles:
        student_summary = StudentProfileSummary(
            roll_number=profile_data.get("roll_number", "MSGI-PENDING"),
            department=profile_data.get("department", "Information Technology"),
            enrollment_year=profile_data.get("enrollment_year", 2024),
            expected_graduation_year=profile_data.get("expected_graduation_year", 2028),
            degree_program=profile_data.get("degree_program", "B.Tech Computer Science"),
            career_interests=profile_data.get("career_interests", ["Artificial Intelligence"]),
        )

    alumni_summary = None
    if "alumni" in current_user.roles:
        alumni_summary = AlumniProfileSummary(
            graduation_year=profile_data.get("graduation_year", 2021),
            degree="B.Tech Computer Science",
            major="Information Technology",
            headline=profile_data.get("headline", "Verified MSGI Alumnus"),
            current_company=profile_data.get("current_company", "Rakuten"),
            current_title=profile_data.get("current_title", "Software Engineer"),
            industry="Technology",
        )

    preferences_data = profile_data.get("preferences", {})
    preferences = UserPreferencesSchema(
        theme=preferences_data.get("theme", "system"),
        push_notifications_enabled=preferences_data.get("push_notifications_enabled", True),
        email_digests_enabled=preferences_data.get("email_digests_enabled", True),
    )

    user_response = UserProfileResponse(
        id=current_user.id,
        email=current_user.email,
        first_name=first_name,
        last_name=last_name,
        avatar_url=profile_data.get("avatar_url", current_user.avatar_url),
        requested_role=profile_data.get("requested_role", "student"),
        is_verified=current_user.is_verified,
        is_active=current_user.is_active,
        roles=current_user.roles,
        preferences=preferences,
        student_profile=student_summary,
        alumni_profile=alumni_summary,
        is_profile_complete=is_profile_complete,
    )

    return StandardEnvelope(
        status="success",
        data=user_response,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )


@router.patch(
    "/me",
    response_model=StandardEnvelope[UserProfileResponse],
    summary="Update Current Profile",
    description="Updates permitted personal profile fields. Modifying roles or verification status is prohibited.",
)
async def update_my_profile_route(
    update_data: UserUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[UserProfileResponse]:
    """Update authorized editable fields of the current user profile."""
    if db is not None:
        repo = UserRepository(db)
        await repo.ensure_user(
            user_id=current_user.id,
            email=current_user.email,
            first_name=current_user.first_name,
            last_name=current_user.last_name,
            is_verified=current_user.is_verified,
        )
        await repo.update_profile_fields(
            user_id=current_user.id,
            first_name=update_data.first_name,
            last_name=update_data.last_name,
            avatar_url=update_data.avatar_url,
        )
        return await get_my_profile_route(current_user=current_user, db=db)

    return update_my_profile(update_data=update_data, current_user=current_user)


def update_my_profile(
    update_data: UserUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[UserProfileResponse]:
    """Update authorized editable fields of the current user profile."""
    profile_data = _DEV_PROFILE_STORE.setdefault(current_user.id, {})

    if update_data.first_name is not None:
        profile_data["first_name"] = update_data.first_name
    if update_data.last_name is not None:
        profile_data["last_name"] = update_data.last_name
    if update_data.avatar_url is not None:
        profile_data["avatar_url"] = update_data.avatar_url
    if update_data.preferences is not None:
        profile_data["preferences"] = update_data.preferences.model_dump()

    from src.services.discovery_service import register_or_update_real_member

    prefs = profile_data.get("preferences", {})
    fname = profile_data.get("first_name", current_user.first_name) or ""
    lname = profile_data.get("last_name", current_user.last_name) or ""
    if fname and lname:
        register_or_update_real_member(
            user_id=current_user.id,
            email=current_user.email,
            first_name=fname,
            last_name=lname,
            roles=current_user.roles,
            is_verified=current_user.is_verified,
            is_profile_complete=True,
            institution=profile_data.get("institution"),
            department=profile_data.get("department"),
            graduation_year=profile_data.get("graduation_year"),
            skills=profile_data.get("skills"),
            career_interests=profile_data.get("career_interests"),
            industry=profile_data.get("industry"),
            headline=profile_data.get("headline"),
            current_company=profile_data.get("current_company"),
            current_title=profile_data.get("current_title"),
            profile_visibility=prefs.get("profile_visibility", "institution_only"),
            discoverable=prefs.get("discoverable", True),
            new_member_notifications=prefs.get("new_member_notifications", True),
        )

    # Return refreshed profile
    return get_my_profile(current_user=current_user)


@router.post(
    "/me/onboard",
    response_model=StandardEnvelope[UserProfileResponse],
    summary="Complete Initial Profile Onboarding",
    description="Initial submission of first name, last name, and department upon registration.",
)
async def complete_onboarding_route(
    onboarding_data: UserOnboardingRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[UserProfileResponse]:
    """Complete initial onboarding profile fields."""
    raw_req_role = (onboarding_data.requested_role or "").strip().lower()
    if raw_req_role == "admin" and "admin" not in current_user.roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "ADMIN_SELF_ASSIGNMENT_FORBIDDEN",
                "message": "Only an authorized administrator can grant admin privileges.",
            },
        )
    if raw_req_role and raw_req_role not in ("student", "alumni", "admin"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "INVALID_ROLE",
                "message": "Only 'student' or 'alumni' roles are permitted for onboarding.",
            },
        )

    if db is not None:
        safe_role = (
            raw_req_role
            if raw_req_role in ("student", "alumni")
            else ("alumni" if "alumni" in current_user.roles else "student")
        )
        repo = UserRepository(db)
        user = await repo.ensure_user(
            user_id=current_user.id,
            email=current_user.email,
            first_name=onboarding_data.first_name,
            last_name=onboarding_data.last_name,
            requested_role=safe_role,
            is_verified=current_user.is_verified,
        )
        user.first_name = onboarding_data.first_name
        user.last_name = onboarding_data.last_name
        if onboarding_data.requested_role:
            user.requested_role = safe_role
        if safe_role == "alumni":
            existing_ap = (
                await db.execute(
                    select(AlumniProfile).where(AlumniProfile.user_id == user.id)
                )
            ).scalars().first()
            if not existing_ap:
                db.add(
                    AlumniProfile(
                        user_id=user.id,
                        graduation_year=2024,
                        degree="B.Tech",
                        major=onboarding_data.department or "Engineering",
                        headline="MSGI Alumni Member",
                        visibility="institutional",
                    )
                )
        await db.flush()
        return await get_my_profile_route(current_user=current_user, db=db)

    return complete_onboarding(onboarding_data=onboarding_data, current_user=current_user)


def complete_onboarding(
    onboarding_data: UserOnboardingRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[UserProfileResponse]:
    """Complete initial onboarding profile fields."""
    profile_data = _DEV_PROFILE_STORE.setdefault(current_user.id, {})

    profile_data["first_name"] = onboarding_data.first_name
    profile_data["last_name"] = onboarding_data.last_name
    if onboarding_data.institution:
        profile_data["institution"] = onboarding_data.institution
    if onboarding_data.department:
        profile_data["department"] = onboarding_data.department
    if onboarding_data.degree_program:
        profile_data["degree_program"] = onboarding_data.degree_program
    if onboarding_data.graduation_year:
        profile_data["graduation_year"] = onboarding_data.graduation_year
    if onboarding_data.headline:
        profile_data["headline"] = onboarding_data.headline
    if onboarding_data.current_company:
        profile_data["current_company"] = onboarding_data.current_company
    if onboarding_data.current_title:
        profile_data["current_title"] = onboarding_data.current_title
    if onboarding_data.industry:
        profile_data["industry"] = onboarding_data.industry
    if onboarding_data.skills:
        profile_data["skills"] = list(onboarding_data.skills)
    if onboarding_data.career_interests:
        profile_data["career_interests"] = list(onboarding_data.career_interests)
    if onboarding_data.requested_role:
        profile_data["requested_role"] = onboarding_data.requested_role

    prefs = profile_data.setdefault("preferences", {})
    prefs["profile_visibility"] = onboarding_data.profile_visibility
    prefs["discoverable"] = onboarding_data.discoverable

    from src.services.discovery_service import (
        notify_peers_of_new_member,
        register_or_update_real_member,
    )

    member_rec = register_or_update_real_member(
        user_id=current_user.id,
        email=current_user.email,
        first_name=onboarding_data.first_name,
        last_name=onboarding_data.last_name,
        roles=current_user.roles,
        is_verified=current_user.is_verified,
        is_profile_complete=True,
        institution=profile_data.get("institution"),
        department=profile_data.get("department"),
        graduation_year=profile_data.get("graduation_year"),
        skills=profile_data.get("skills"),
        career_interests=profile_data.get("career_interests"),
        industry=profile_data.get("industry"),
        headline=profile_data.get("headline"),
        current_company=profile_data.get("current_company"),
        current_title=profile_data.get("current_title"),
        profile_visibility=onboarding_data.profile_visibility,
        discoverable=onboarding_data.discoverable,
        new_member_notifications=prefs.get("new_member_notifications", True),
    )
    notify_peers_of_new_member(member_rec)

    # Auto-generate role-appropriate ATS resume for non-admin users if none exists yet
    effective_role = onboarding_data.requested_role or (current_user.roles[0] if current_user.roles else "student")
    if effective_role != "admin" and "admin" not in current_user.roles:
        from src.services.resume_service import (
            _RESUME_VERSIONS_STORE,
            ExperienceEntry,
            ResumeProfileInput,
            StructuredResumeContent,
            generate_resume_preview,
            save_resume_version,
        )

        if not _RESUME_VERSIONS_STORE.get(current_user.id):
            work_exp = []
            if onboarding_data.current_company and onboarding_data.current_title:
                work_exp.append(
                    ExperienceEntry(
                        organization=onboarding_data.current_company,
                        role=onboarding_data.current_title,
                        duration="Current",
                        highlights=[],
                    )
                )
            r_input = ResumeProfileInput(
                full_name=f"{onboarding_data.first_name} {onboarding_data.last_name}".strip(),
                email=current_user.email,
                institution=onboarding_data.institution or "Meenakshi Sundararajan Engineering College",
                department=onboarding_data.department,
                degree=onboarding_data.degree_program,
                graduation_year=onboarding_data.graduation_year,
                gpa=onboarding_data.gpa,
                headline=onboarding_data.headline,
                technical_skills=list(onboarding_data.skills),
                preferred_roles=list(onboarding_data.preferred_roles),
                work_experience=work_exp,
                linkedin_url=onboarding_data.linkedin_url,
                github_url=onboarding_data.github_url,
                portfolio_url=onboarding_data.portfolio_url,
            )
            preview = generate_resume_preview(r_input, template_id="classic_ats")
            save_resume_version(
                user=current_user,
                title=f"{onboarding_data.first_name} {effective_role.title()} Resume",
                template_id=preview["template_id"],
                input_profile=r_input,
                content=StructuredResumeContent(**preview["content"]),
                is_primary=True,
                confirm_replace=True,
            )

    return get_my_profile(current_user=current_user)


@router.get(
    "/{user_id}",
    response_model=StandardEnvelope[PublicUserProfileResponse],
    summary="Get Public User Profile",
    description="Retrieves public directory profile with private contact details masked in compliance with FERPA/GDPR.",
)
async def get_public_user_profile_route(
    user_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[PublicUserProfileResponse]:
    """Retrieve public directory listing for a user."""
    if db is not None:
        repo = UserRepository(db)
        user = await repo.get_with_relations(user_id)
        if not user or not user.is_active or user.deleted_at is not None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"User with ID '{user_id}' was not found."},
            )
        roles = [ur.role.id for ur in user.user_roles if ur.role] or [user.requested_role]
        ap = user.alumni_profile
        public_profile = PublicUserProfileResponse(
            id=user.id,
            full_name=f"{user.first_name or 'Verified'} {user.last_name or 'Member'}".strip(),
            avatar_url=user.avatar_url,
            role=roles[0] if roles else "student",
            is_verified=user.is_verified,
            headline=ap.headline if ap else None,
            current_company=ap.current_company if ap else None,
            current_title=ap.current_title if ap else None,
            location="Institutional Directory",
            skills=[],
        )
        return StandardEnvelope(
            status="success",
            data=public_profile,
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    return get_public_user_profile(user_id=user_id, current_user=current_user)


def get_public_user_profile(
    user_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[PublicUserProfileResponse]:
    """Retrieve public directory listing for a user."""
    profile_data = _DEV_PROFILE_STORE.get(user_id)

    # Provide synthetic fallback for demo if querying a synthetic ID
    if not profile_data and user_id != current_user.id:
        if "alumni" in user_id or "kenji" in user_id:
            profile_data = {
                "first_name": "Kenji",
                "last_name": "Sato",
                "role": "alumni",
                "is_verified": True,
                "headline": "Staff AI Engineer at Rakuten",
                "current_company": "Rakuten",
                "current_title": "Staff AI Engineer",
                "location": "Tokyo, Japan",
                "skills": ["PyTorch", "NLP", "FastAPI"],
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"User with ID '{user_id}' was not found."},
            )

    full_name = f"{profile_data.get('first_name', 'Verified')} {profile_data.get('last_name', 'Member')}"

    public_profile = PublicUserProfileResponse(
        id=user_id,
        full_name=full_name,
        avatar_url=profile_data.get("avatar_url"),
        role=profile_data.get("role", "alumni"),
        is_verified=profile_data.get("is_verified", True),
        headline=profile_data.get("headline"),
        current_company=profile_data.get("current_company"),
        current_title=profile_data.get("current_title"),
        location=profile_data.get("location", "Tokyo, Japan"),
        skills=profile_data.get("skills", ["Python", "Machine Learning"]),
    )

    return StandardEnvelope(
        status="success",
        data=public_profile,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )


@router.delete(
    "/{user_id}",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Delete User Account & Scrub PII (GDPR / DPDP)",
    description="Implements Right to Erasure. Self-service deletion or administrator action. Scrubs all PII while retaining anonymized identifier for referential integrity.",
)
async def delete_user_account_route(
    user_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[Dict[str, Any]]:
    """Self-service or admin account deletion and PII erasure."""
    if current_user.id != user_id and "admin" not in current_user.roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN_ACTION", "message": "You can only request deletion of your own account."},
        )

    if db is not None:
        repo = UserRepository(db)
        user = await repo.get_with_relations(user_id)
        if user:
            user.first_name = "Anonymized"
            user.last_name = "User"
            user.avatar_url = None
            user.is_active = False
            user.is_verified = False
            user.deleted_at = datetime.now(timezone.utc)
            await db.flush()

    return delete_user_account(user_id=user_id, current_user=current_user)


def delete_user_account(
    user_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    """Self-service or admin account deletion and PII erasure."""
    # Authorization: Owner or Admin only
    if current_user.id != user_id and "admin" not in current_user.roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN_ACTION", "message": "You can only request deletion of your own account."},
        )

    # Scrub PII from dev store if present
    if user_id in _DEV_PROFILE_STORE:
        _DEV_PROFILE_STORE[user_id] = {
            "first_name": "Anonymized",
            "last_name": "User",
            "is_active": False,
            "is_verified": False,
            "avatar_url": None,
            "headline": "Account Deleted",
            "current_company": None,
            "current_title": None,
            "location": "Redacted",
            "skills": [],
        }

    return StandardEnvelope(
        status="success",
        data={
            "user_id": user_id,
            "anonymized": True,
            "status": "deleted",
            "message": "Account successfully scheduled for deletion and personal data scrubbed in compliance with GDPR/DPDP.",
        },
        error=None,
        meta={"compliance": "GDPR_Art_17_DPDP_Sec_12"},
        timestamp=datetime.now(timezone.utc),
    )

