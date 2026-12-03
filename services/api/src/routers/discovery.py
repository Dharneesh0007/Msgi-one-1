"""
MSGI One — Real Account Discovery Router
Endpoints:
  GET  /api/v1/discovery/members
  POST /api/v1/discovery/connect/{target_user_id}
  POST /api/v1/discovery/dismiss/{target_user_id}
"""

from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends, Query

from src.core.dependencies import AuthenticatedUser, get_current_user
from src.schemas.user import StandardEnvelope
from src.services.discovery_service import (
    connect_member,
    dismiss_recommendation,
    get_member_discovery,
)

router = APIRouter(prefix="/discovery", tags=["Member Discovery"])


@router.get(
    "/members",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Discover Verified & Real Members",
)
def list_discoverable_members(
    limit: int = Query(12, ge=1, le=50),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    data = get_member_discovery(viewer=current_user, limit=limit)
    return StandardEnvelope(
        status="success",
        data=data,
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/connect/{target_user_id}",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Connect / Follow a Member",
)
def connect_with_member(
    target_user_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    data = connect_member(actor=current_user, target_user_id=target_user_id)
    return StandardEnvelope(
        status="success",
        data=data,
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/dismiss/{target_user_id}",
    response_model=StandardEnvelope[Dict[str, Any]],
    summary="Dismiss a Member Recommendation",
)
def dismiss_member_recommendation(
    target_user_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    data = dismiss_recommendation(actor=current_user, target_user_id=target_user_id)
    return StandardEnvelope(
        status="success",
        data=data,
        timestamp=datetime.now(timezone.utc),
    )
