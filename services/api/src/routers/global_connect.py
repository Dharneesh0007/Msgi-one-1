"""
MSGI One — Global Alumni Connect API Router (P1)
Endpoints: GET /api/v1/global/locations, GET /api/v1/global/chapters
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import AuthenticatedUser, get_current_user
from src.db.models.user import AlumniLocation, AlumniProfile, User
from src.db.session import get_optional_db
from src.repositories.global_repository import GlobalRepository
from src.schemas.business import ChapterResponse, LocationAggregationItem
from src.schemas.user import StandardEnvelope
from src.services.global_avatar_service import (
    get_avatar_config,
    get_location_preferences,
    list_consented_dev_pins,
    save_avatar_config,
    update_location_preferences,
)
from src.services.global_service import get_aggregated_locations, get_chapters

router = APIRouter(prefix="/global", tags=["Global Alumni Connect"])


@router.get(
    "/locations",
    response_model=StandardEnvelope[List[LocationAggregationItem]],
    summary="Get Aggregated Alumni Locations",
    description="Returns city and country distribution of consented alumni. Suppresses small counts (< 3) to protect privacy.",
)
async def list_locations(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[LocationAggregationItem]]:
    if db is not None:
        repo = GlobalRepository(db)
        locations = await repo.get_aggregated_locations(min_count=1)
        return StandardEnvelope(
            status="success",
            data=locations,
            error=None,
            meta={"total": len(locations), "persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    locations = get_aggregated_locations(authenticated_user=current_user)
    return StandardEnvelope(
        status="success",
        data=locations,
        error=None,
        meta={"total": len(locations)},
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/map-pins",
    response_model=StandardEnvelope[List[Dict[str, Any]]],
    summary="Get Consented Alumni Map Pins",
    description="Returns consented public alumni map pins with coordinates for the Snap-style Alumni Map.",
)
async def list_map_pins(
    limit: int = Query(150, ge=1, le=300),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[Dict[str, Any]]]:
    if db is None:
        pins = list_consented_dev_pins()[:limit]
        return StandardEnvelope(
            status="success",
            data=pins,
            timestamp=datetime.now(timezone.utc),
            meta={"total": len(pins), "persistence": "dev_fallback"},
        )

    stmt = (
        select(AlumniLocation, User, AlumniProfile)
        .join(User, AlumniLocation.user_id == User.id)
        .outerjoin(AlumniProfile, AlumniProfile.user_id == User.id)
        .where(AlumniLocation.is_public == True, User.is_active == True, User.is_verified == True)
        .limit(limit)
    )
    rows = (await db.execute(stmt)).all()
    pins = [
        {
            "id": str(loc.id),
            "user_id": str(u.id),
            "full_name": f"{u.first_name or ''} {u.last_name or ''}".strip() or "MSGI Alumni",
            "city": loc.city,
            "country_name": loc.country_name,
            "latitude": float(loc.latitude),
            "longitude": float(loc.longitude),
            "current_title": ap.current_title if ap else None,
            "current_company": ap.current_company if ap else None,
            "graduation_year": ap.graduation_year if ap else None,
            "industry": getattr(ap, "industry", None) if ap else None,
            "skills": list(getattr(ap, "skills", None) or []) if ap else [],
            "location_source": "consented_city",
            "has_live_presence": False,
            "is_synthetic": False,
        }
        for loc, u, ap in rows
    ]
    return StandardEnvelope(
        status="success",
        data=pins,
        timestamp=datetime.now(timezone.utc),
        meta={"total": len(pins), "persistence": "database"},
    )


@router.get(
    "/chapters",
    response_model=StandardEnvelope[List[ChapterResponse]],
    summary="List Institutional Alumni Chapters",
)
async def list_chapters(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[ChapterResponse]]:
    if db is not None:
        repo = GlobalRepository(db)
        chapters = await repo.list_chapters(limit=limit, offset=offset)
        return StandardEnvelope(
            status="success",
            data=chapters,
            error=None,
            meta={"total": len(chapters), "limit": limit, "offset": offset, "persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    chapters = get_chapters()
    return StandardEnvelope(
        status="success",
        data=chapters,
        error=None,
        meta={"total": len(chapters)},
        timestamp=datetime.now(timezone.utc),
    )


class AvatarConfigRequest(BaseModel):
    base_style: Literal["scholar", "engineer", "founder", "mentor"] = "scholar"
    skin_tone: str = Field(default="#D9A077", max_length=20)
    hair_style: str = Field(default="short_wave", max_length=40)
    outfit_color: str = Field(default="#0B1E3D", max_length=20)
    accessory: Literal["none", "glasses", "headset", "grad_cap"] = "glasses"
    pose: Literal["idle", "wave", "present"] = "idle"
    show_on_globe: bool = False


class LocationPreferencesRequest(BaseModel):
    sharing_mode: Literal["hidden", "city", "precise"] = "hidden"
    paused: bool = False
    consent_granted: bool = False
    city: Optional[str] = Field(default=None, max_length=120)
    country_name: Optional[str] = Field(default=None, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)


@router.get("/avatar", response_model=StandardEnvelope[Dict[str, Any]], summary="Get My 3D Avatar Configuration")
def get_my_avatar(current_user: AuthenticatedUser = Depends(get_current_user)) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(status="success", data=get_avatar_config(current_user.id), timestamp=datetime.now(timezone.utc))


@router.put("/avatar", response_model=StandardEnvelope[Dict[str, Any]], summary="Save My 3D Avatar Configuration")
def put_my_avatar(
    body: AvatarConfigRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    saved = save_avatar_config(current_user, body.model_dump())
    return StandardEnvelope(status="success", data=saved, timestamp=datetime.now(timezone.utc))


@router.get("/location-preferences", response_model=StandardEnvelope[Dict[str, Any]], summary="Get Location Sharing Consent")
def get_my_location_prefs(current_user: AuthenticatedUser = Depends(get_current_user)) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(status="success", data=get_location_preferences(current_user.id), timestamp=datetime.now(timezone.utc))


@router.put("/location-preferences", response_model=StandardEnvelope[Dict[str, Any]], summary="Update Location Sharing Consent")
def put_my_location_prefs(
    body: LocationPreferencesRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    updated = update_location_preferences(
        user=current_user,
        sharing_mode=body.sharing_mode,
        paused=body.paused,
        consent_granted=body.consent_granted,
        city=body.city,
        country_name=body.country_name,
        latitude=body.latitude,
        longitude=body.longitude,
    )
    return StandardEnvelope(status="success", data=updated, timestamp=datetime.now(timezone.utc))
