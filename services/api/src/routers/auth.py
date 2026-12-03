"""
MSGI One — Authentication & Bootstrap Router
Endpoints: POST /api/v1/auth/bootstrap, POST /api/v1/auth/dev-login, POST /api/v1/auth/dev-register
"""

import json
import logging
import time
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Literal, Optional

import httpx
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.core.dependencies import AuthenticatedUser, get_current_user
from src.db.session import get_optional_db
from src.repositories.user_repository import UserRepository
from src.routers.users import get_my_profile_route
from src.schemas.user import StandardEnvelope, UserProfileResponse

router = APIRouter(prefix="/auth", tags=["Authentication & Identity"])
logger = logging.getLogger(__name__)

_DEMO_RATE_LIMIT_WINDOW_SEC = 60
_DEMO_RATE_LIMIT_MAX_REQUESTS = 30
_DEMO_RATE_LIMIT_BUCKETS: Dict[str, list[float]] = defaultdict(list)

_DEMO_ROLE_TO_EMAIL: Dict[str, str] = {
    "student": "alex.rivera@example.msgi.edu",
    "alumni": "kenji.sato@example.msgi.edu",
    "admin": "sarah.jenkins@example.msgi.edu",
}

_DEV_ACCOUNTS: Dict[str, Dict[str, Any]] = {
    "alex.rivera@example.msgi.edu": {
        "id": "00000000-0000-0000-0000-000000000001",
        "email": "alex.rivera@example.msgi.edu",
        "first_name": "Alex",
        "last_name": "Rivera",
        "roles": ["student"],
        "is_verified": True,
    },
    "kenji.sato@example.msgi.edu": {
        "id": "00000000-0000-0000-0000-000000000002",
        "email": "kenji.sato@example.msgi.edu",
        "first_name": "Kenji",
        "last_name": "Sato",
        "roles": ["alumni"],
        "is_verified": True,
    },
    "sarah.jenkins@example.msgi.edu": {
        "id": "00000000-0000-0000-0000-000000000003",
        "email": "sarah.jenkins@example.msgi.edu",
        "first_name": "Sarah",
        "last_name": "Jenkins",
        "roles": ["admin"],
        "is_verified": True,
    },
}


class DevLoginRequest(BaseModel):
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=1)


class DevRegisterRequest(BaseModel):
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=1)
    requested_role: str = Field(default="student")
    full_name: Optional[str] = None


class DemoLoginRequest(BaseModel):
    role: Literal["student", "alumni", "admin"]


def _ensure_dev_auth_enabled() -> None:
    if settings.ENVIRONMENT.strip().lower() != "development" or not settings.DEBUG:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "DEV_AUTH_DISABLED", "message": "Local development auth is disabled in this environment."},
        )


def _ensure_demo_auth_enabled(request: Request) -> None:
    if (
        settings.ENVIRONMENT.strip().lower() != "development"
        or not settings.DEBUG
        or not settings.ENABLE_DEMO_AUTH
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "DEMO_AUTH_DISABLED",
                "message": "Synthetic demo authentication is disabled in this environment.",
            },
        )
    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = _DEMO_RATE_LIMIT_BUCKETS[client_ip]
    _DEMO_RATE_LIMIT_BUCKETS[client_ip] = [ts for ts in bucket if now - ts < _DEMO_RATE_LIMIT_WINDOW_SEC]
    if len(_DEMO_RATE_LIMIT_BUCKETS[client_ip]) >= _DEMO_RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "code": "RATE_LIMIT_EXCEEDED",
                "message": "Too many demo login attempts. Please wait a minute and try again.",
            },
        )
    _DEMO_RATE_LIMIT_BUCKETS[client_ip].append(now)


def _is_supabase_configured_backend() -> bool:
    return bool(
        settings.SUPABASE_URL
        and not settings.SUPABASE_URL.startswith("https://placeholder")
        and "your-project-id" not in settings.SUPABASE_URL
        and settings.SUPABASE_ANON_KEY
        and not settings.SUPABASE_ANON_KEY.startswith("placeholder")
        and settings.SUPABASE_SERVICE_ROLE_KEY
        and not settings.SUPABASE_SERVICE_ROLE_KEY.startswith("placeholder")
    )


def _issue_dev_session(account: Dict[str, Any]) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    exp = now + timedelta(hours=24)
    user_metadata = {
        "first_name": account.get("first_name"),
        "last_name": account.get("last_name"),
    }
    app_metadata = {
        "roles": account.get("roles", ["student"]),
    }
    payload = {
        "sub": account["id"],
        "email": account["email"],
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "is_verified": account.get("is_verified", True),
        "is_active": True,
        "user_metadata": user_metadata,
        "app_metadata": app_metadata,
    }
    access_token = jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm="HS256")
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_at": int(exp.timestamp()),
        "user": {
            "id": account["id"],
            "email": account["email"],
            "user_metadata": user_metadata,
            "app_metadata": app_metadata,
        },
    }


async def _provision_db_identity(
    db: Optional[AsyncSession],
    user_id: str,
    email: str,
    first_name: Optional[str],
    last_name: Optional[str],
    requested_role: str,
    roles: list[str],
    is_verified: bool,
) -> None:
    """Idempotently provision auth.users (PG) and public.users + roles + preferences."""
    if db is None:
        return
    bind = db.bind
    if bind is not None and bind.dialect.name == "postgresql":
        await db.execute(
            text(
                """
                INSERT INTO auth.users (
                    id, email, role, aud, created_at, updated_at,
                    email_confirmed_at, raw_app_meta_data, raw_user_meta_data
                )
                VALUES (
                    CAST(:uid AS uuid), :email, 'authenticated', 'authenticated',
                    NOW(), NOW(), NOW(), CAST(:app_meta AS jsonb), CAST(:user_meta AS jsonb)
                )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "uid": user_id,
                "email": email,
                "app_meta": json.dumps({"roles": roles}),
                "user_meta": json.dumps({"first_name": first_name, "last_name": last_name, "requested_role": requested_role}),
            },
        )
    repo = UserRepository(db)
    await repo.ensure_user(
        user_id=user_id,
        email=email,
        first_name=first_name,
        last_name=last_name,
        requested_role=requested_role,
        is_verified=is_verified,
    )


@router.post(
    "/dev-login",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Local Development Sign In",
    description="Issues a signed HS256 session JWT for synthetic/local development and provisions DB identity.",
)
async def dev_login(
    body: DevLoginRequest,
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[Dict[str, Any]]:
    _ensure_dev_auth_enabled()
    email = body.email.strip().lower()
    account = _DEV_ACCOUNTS.get(email)
    if not account:
        local_part = email.split("@")[0]
        parts = [p.capitalize() for p in local_part.replace("_", ".").split(".") if p]
        account = {
            "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, email)),
            "email": email,
            "first_name": parts[0] if len(parts) >= 1 else "User",
            "last_name": parts[1] if len(parts) >= 2 else "Demo",
            "roles": ["student"],
            "is_verified": True,
        }
        _DEV_ACCOUNTS[email] = account

    await _provision_db_identity(
        db=db,
        user_id=account["id"],
        email=account["email"],
        first_name=account.get("first_name"),
        last_name=account.get("last_name"),
        requested_role=account["roles"][0] if account.get("roles") else "student",
        roles=account.get("roles", ["student"]),
        is_verified=account.get("is_verified", True),
    )

    return StandardEnvelope(
        status="success",
        data=_issue_dev_session(account),
        error=None,
        meta={"mode": "local_dev"},
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/dev-register",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Local Development Register",
    description="Registers a new local account, provisions DB profile/role/verification, and issues session JWT.",
)
async def dev_register(
    body: DevRegisterRequest,
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[Dict[str, Any]]:
    _ensure_dev_auth_enabled()
    email = body.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_EMAIL", "message": "Please enter a valid email address."},
        )
    if len(body.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "WEAK_PASSWORD", "message": "Password must contain at least 8 characters."},
        )

    # Never allow self-assignment of admin or legacy roles during registration
    raw_role = (body.requested_role or "student").strip().lower()
    if raw_role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "ADMIN_SELF_ASSIGNMENT_FORBIDDEN",
                "message": "Administrator accounts cannot be self-assigned during registration.",
            },
        )
    if raw_role not in ("student", "alumni"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "INVALID_ROLE",
                "message": "Registration only accepts 'student' or 'alumni' roles.",
            },
        )
    requested_role = raw_role

    if db is not None:
        existing_user = await UserRepository(db).get_by_email(email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "EMAIL_EXISTS", "message": "An account with this email already exists."},
            )
    elif email in _DEV_ACCOUNTS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "EMAIL_EXISTS", "message": "An account with this email already exists."},
        )

    if body.full_name and body.full_name.strip():
        parts = [p for p in body.full_name.strip().split() if p]
    else:
        local_part = email.split("@")[0]
        parts = [p.capitalize() for p in local_part.replace("_", ".").split(".") if p]
    account = {
        "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, email)),
        "email": email,
        "first_name": parts[0] if len(parts) >= 1 else None,
        "last_name": parts[1] if len(parts) >= 2 else None,
        "roles": ["student"],
        "is_verified": requested_role == "student",
    }
    _DEV_ACCOUNTS[email] = account

    await _provision_db_identity(
        db=db,
        user_id=account["id"],
        email=account["email"],
        first_name=account["first_name"],
        last_name=account["last_name"],
        requested_role=requested_role,
        roles=["student"],
        is_verified=account["is_verified"],
    )

    return StandardEnvelope(
        status="success",
        data=_issue_dev_session(account),
        error=None,
        meta={"mode": "local_dev", "requested_role": requested_role},
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/demo-login",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Controlled Development-Only Synthetic Demo Sign In",
    description="Issues a real Supabase session for a pre-provisioned synthetic demo account when ENABLE_DEMO_AUTH is enabled in development.",
)
async def demo_login(
    body: DemoLoginRequest,
    request: Request,
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[Dict[str, Any]]:
    _ensure_demo_auth_enabled(request)
    email = _DEMO_ROLE_TO_EMAIL[body.role]
    client_ip = request.client.host if request.client else "unknown"
    logger.info("[AUDIT] demo-login requested role=%s email=%s ip=%s", body.role, email, client_ip)

    if _is_supabase_configured_backend():
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                gen_res = await client.post(
                    f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/admin/generate_link",
                    headers={
                        "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
                        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={"type": "magiclink", "email": email},
                )
                if gen_res.status_code != 200:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail={
                            "code": "DEMO_PROVISIONING_REQUIRED",
                            "message": f"Synthetic demo account {email} is not provisioned in Supabase Auth.",
                        },
                    )
                gen_data = gen_res.json()
                token_hash = gen_data.get("properties", {}).get("hashed_token") or gen_data.get("hashed_token")
                if not token_hash:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail={
                            "code": "DEMO_SESSION_ERROR",
                            "message": "Supabase Auth did not return a verification token for the demo account.",
                        },
                    )
                verify_res = await client.post(
                    f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/verify",
                    headers={
                        "apikey": settings.SUPABASE_ANON_KEY,
                        "Content-Type": "application/json",
                    },
                    json={"type": "magiclink", "token_hash": token_hash},
                )
                if verify_res.status_code != 200:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail={
                            "code": "DEMO_SESSION_ERROR",
                            "message": "Failed to establish a Supabase session for the synthetic demo account.",
                        },
                    )
                session_data = verify_res.json()
                return StandardEnvelope(
                    status="success",
                    data=session_data,
                    error=None,
                    meta={"mode": "supabase_demo", "role": body.role},
                    timestamp=datetime.now(timezone.utc),
                )
        except HTTPException:
            raise
        except httpx.HTTPError as exc:
            logger.warning("Supabase demo-login HTTP error: %s", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "code": "SUPABASE_UNREACHABLE",
                    "message": "Unable to reach Supabase Auth to initialize demo session.",
                },
            )

    # Offline/unit-test fallback when Supabase is not configured
    account = _DEV_ACCOUNTS[email]
    await _provision_db_identity(
        db=db,
        user_id=account["id"],
        email=account["email"],
        first_name=account.get("first_name"),
        last_name=account.get("last_name"),
        requested_role=body.role,
        roles=account.get("roles", [body.role]),
        is_verified=True,
    )
    return StandardEnvelope(
        status="success",
        data=_issue_dev_session(account),
        error=None,
        meta={"mode": "local_dev_demo", "role": body.role},
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/bootstrap",
    response_model=StandardEnvelope[UserProfileResponse],
    summary="Bootstrap Authenticated User",
    description="Idempotent endpoint ensuring public.users record exists for authenticated Supabase session.",
)
async def bootstrap_user(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[UserProfileResponse]:
    """Idempotently bootstrap user state and return authenticated profile."""
    return await get_my_profile_route(current_user=current_user, db=db)
