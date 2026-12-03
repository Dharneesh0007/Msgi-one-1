"""
MSGI One — Notifications API Router
Endpoints:
  GET   /api/v1/notifications
  GET   /api/v1/notifications/unread-count
  PATCH /api/v1/notifications/{id}/read
  POST  /api/v1/notifications/read-all
"""

from datetime import datetime, timezone
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import AuthenticatedUser, get_current_user
from src.db.session import get_optional_db
from src.repositories.notifications_repository import NotificationsRepository
from src.schemas.user import StandardEnvelope
from src.services.notifications_service import (
    NotificationRecord,
    get_my_notifications,
    get_unread_count,
    mark_all_as_read,
    mark_notification_as_read,
)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


def _to_notification_record(n: Any) -> NotificationRecord:
    payload = dict(n.payload or {})
    entity_id = getattr(n, "entity_id", None) or str(payload.get("entity_id") or n.id)
    return NotificationRecord(
        id=n.id,
        user_id=n.user_id,
        event_type=n.event_type,
        entity_id=entity_id,
        title=n.title,
        message=n.message,
        payload=payload,
        is_read=n.is_read,
        created_at=n.created_at.isoformat(),
        read_at=n.read_at.isoformat() if n.read_at else None,
    )


@router.get(
    "",
    response_model=StandardEnvelope[List[NotificationRecord]],
    summary="List In-App Notifications",
)
async def list_notifications(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[NotificationRecord]]:
    if db is not None:
        repo = NotificationsRepository(db)
        rows = await repo.get_user_notifications(user_id=current_user.id)
        items = [_to_notification_record(n) for n in rows]
        return StandardEnvelope[List[NotificationRecord]](
            status="success",
            data=items,
            timestamp=datetime.now(timezone.utc),
            meta={"total": len(items), "persistence": "database"},
        )

    items = get_my_notifications(user=current_user)
    return StandardEnvelope[List[NotificationRecord]](
        status="success",
        data=items,
        timestamp=datetime.now(timezone.utc),
        meta={"total": len(items)},
    )


@router.get(
    "/unread-count",
    response_model=StandardEnvelope[dict],
    summary="Get Unread Notification Count",
)
async def get_unread(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[dict]:
    if db is not None:
        repo = NotificationsRepository(db)
        rows = await repo.get_user_notifications(user_id=current_user.id, unread_only=True)
        return StandardEnvelope[dict](
            status="success",
            data={"unread_count": len(rows)},
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    count = get_unread_count(user=current_user)
    return StandardEnvelope[dict](
        status="success",
        data={"unread_count": count},
        timestamp=datetime.now(timezone.utc),
    )


@router.patch(
    "/{notification_id}/read",
    response_model=StandardEnvelope[NotificationRecord],
    summary="Mark Notification as Read",
)
async def mark_read(
    notification_id: str = Path(..., description="Notification ID"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[NotificationRecord]:
    if db is not None:
        repo = NotificationsRepository(db)
        n = await repo.mark_read(notification_id=notification_id, user_id=current_user.id)
        if not n:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": "Notification not found."},
            )
        record = _to_notification_record(n)
        return StandardEnvelope[NotificationRecord](
            status="success",
            data=record,
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    record = mark_notification_as_read(notification_id=notification_id, user=current_user)
    return StandardEnvelope[NotificationRecord](
        status="success",
        data=record,
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/read-all",
    response_model=StandardEnvelope[dict],
    summary="Mark All Notifications as Read",
)
async def mark_all_read(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[dict]:
    if db is not None:
        repo = NotificationsRepository(db)
        rows = await repo.get_user_notifications(user_id=current_user.id, unread_only=True)
        for n in rows:
            await repo.mark_read(notification_id=n.id, user_id=current_user.id)
        return StandardEnvelope[dict](
            status="success",
            data={"marked_read": len(rows)},
            timestamp=datetime.now(timezone.utc),
            meta={"persistence": "database"},
        )

    count = mark_all_as_read(user=current_user)
    return StandardEnvelope[dict](
        status="success",
        data={"marked_read": count},
        timestamp=datetime.now(timezone.utc),
    )
