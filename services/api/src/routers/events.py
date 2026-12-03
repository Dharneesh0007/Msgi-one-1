"""
MSGI One — Events and Reunions API Router
Endpoints: GET /api/v1/events, GET /api/v1/events/{id}, POST /api/v1/events,
           POST /api/v1/events/{id}/registrations, GET /api/v1/me/event-registrations,
           DELETE /api/v1/events/{id}/registrations
"""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import AuthenticatedUser, get_current_user
from src.db.session import get_optional_db
from src.repositories.events_repository import EventsRepository
from src.schemas.business import (
    EventRegistrationResponse,
    EventResponse,
)
from src.schemas.user import StandardEnvelope
from src.services.events_service import (
    cancel_event_registration,
    get_event_by_id,
    get_user_event_registrations,
    register_for_event,
    search_events,
)

router = APIRouter(tags=["Events & Reunions"])


@router.get(
    "/events",
    response_model=StandardEnvelope[List[EventResponse]],
    summary="List Institutional Events",
    description="Retrieve published events, webinars, and reunions with capacity counters.",
)
async def list_events(
    event_type: Optional[str] = Query(None, description="webinar, reunion, workshop, career_fair"),
    is_virtual: Optional[bool] = Query(None, description="Filter for virtual events"),
    include_past: bool = Query(False, description="Include past published events"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[EventResponse]]:
    if db is not None:
        repo = EventsRepository(db)
        rows = await repo.list_upcoming_events(event_type=event_type, include_past=include_past)
        user_regs = await repo.get_user_registrations(current_user.id)
        registered_ids = {r.event_id for r in user_regs}
        events = [
            EventResponse(
                id=e.id,
                title=e.title,
                event_type=e.event_type,
                description=e.description,
                location=e.location,
                is_virtual=e.is_virtual,
                meeting_url=e.meeting_url,
                start_time=e.start_time,
                end_time=e.end_time,
                max_capacity=e.max_capacity,
                current_registrations=e.current_registrations,
                available_seats=max(0, e.max_capacity - e.current_registrations),
                is_published=e.is_published,
                is_registered=e.id in registered_ids,
                organizer_name="MSGI Institutional Events",
            )
            for e in rows
            if is_virtual is None or e.is_virtual == is_virtual
        ]
        return StandardEnvelope(
            status="success",
            data=events,
            error=None,
            meta={"total": len(events), "persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    filters = {"event_type": event_type, "is_virtual": is_virtual}
    events = search_events(filters=filters, authenticated_user=current_user)
    return StandardEnvelope(
        status="success",
        data=events,
        error=None,
        meta={"total": len(events)},
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/events/{event_id}",
    response_model=StandardEnvelope[EventResponse],
    summary="Get Event Details",
)
async def get_event(
    event_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[EventResponse]:
    if db is not None:
        repo = EventsRepository(db)
        e = await repo.get_by_id(event_id)
        if not e or not e.is_published:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Event '{event_id}' not found."},
            )
        reg = await repo.get_registration(event_id=event_id, user_id=current_user.id)
        event = EventResponse(
            id=e.id,
            title=e.title,
            event_type=e.event_type,
            description=e.description,
            location=e.location,
            is_virtual=e.is_virtual,
            meeting_url=e.meeting_url,
            start_time=e.start_time,
            end_time=e.end_time,
            max_capacity=e.max_capacity,
            current_registrations=e.current_registrations,
            available_seats=max(0, e.max_capacity - e.current_registrations),
            is_published=e.is_published,
            is_registered=bool(reg and reg.status != "cancelled"),
            organizer_name="MSGI Institutional Events",
        )
        return StandardEnvelope(
            status="success",
            data=event,
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    event = get_event_by_id(event_id=event_id, authenticated_user=current_user)
    return StandardEnvelope(
        status="success",
        data=event,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/events/{event_id}/registrations",
    response_model=StandardEnvelope[EventRegistrationResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register for Event",
    description="Atomically books a seat and generates a ticket code. Rejects overbooking and duplicate registrations.",
)
async def register_event(
    event_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[EventRegistrationResponse]:
    if db is not None:
        repo = EventsRepository(db)
        event = await repo.get_by_id(event_id)
        if not event or not event.is_published:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": f"Event '{event_id}' not found."},
            )
        if event.current_registrations >= event.max_capacity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "EVENT_CAPACITY_FULL", "message": "Event has reached maximum capacity."},
            )
        existing = await repo.get_registration(event_id=event_id, user_id=current_user.id)
        if existing and existing.status != "cancelled":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "DUPLICATE_REGISTRATION", "message": "You are already registered for this event."},
            )
        reg = await repo.register_user(event_id=event_id, user_id=current_user.id)
        registration = EventRegistrationResponse(
            id=reg.id,
            event_id=reg.event_id,
            event_title=event.title,
            user_id=reg.user_id,
            status=reg.status,
            ticket_code=reg.ticket_code,
            registered_at=reg.created_at,
        )
        return StandardEnvelope(
            status="success",
            data=registration,
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    registration = register_for_event(event_id=event_id, user=current_user)
    return StandardEnvelope(
        status="success",
        data=registration,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/me/event-registrations",
    response_model=StandardEnvelope[List[EventRegistrationResponse]],
    summary="Get My Event Registrations",
)
async def list_my_registrations(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[EventRegistrationResponse]]:
    if db is not None:
        repo = EventsRepository(db)
        rows = await repo.get_user_registrations(user_id=current_user.id)
        registrations = [
            EventRegistrationResponse(
                id=r.id,
                event_id=r.event_id,
                event_title=r.event.title if r.event else "",
                user_id=r.user_id,
                status=r.status,
                ticket_code=r.ticket_code,
                registered_at=r.created_at,
            )
            for r in rows
        ]
        return StandardEnvelope(
            status="success",
            data=registrations,
            error=None,
            meta={"total": len(registrations), "persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    registrations = get_user_event_registrations(user=current_user)
    return StandardEnvelope(
        status="success",
        data=registrations,
        error=None,
        meta={"total": len(registrations)},
        timestamp=datetime.now(timezone.utc),
    )


@router.delete(
    "/events/{event_id}/registrations",
    summary="Cancel Event Registration",
)
async def cancel_registration(
    event_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
):
    if db is not None:
        repo = EventsRepository(db)
        reg = await repo.cancel_registration(event_id=event_id, user_id=current_user.id)
        if not reg:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENTITY_NOT_FOUND", "message": "Active registration not found."},
            )
        return StandardEnvelope(
            status="success",
            data={"event_id": event_id, "status": "cancelled"},
            error=None,
            meta={"persistence": "database"},
            timestamp=datetime.now(timezone.utc),
        )

    result = cancel_event_registration(event_id=event_id, user=current_user)
    return StandardEnvelope(
        status="success",
        data=result,
        error=None,
        meta={},
        timestamp=datetime.now(timezone.utc),
    )
