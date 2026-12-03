"""
MSGI One — Direct Messaging & Real-Time WebRTC Signaling Router
Endpoints:
  GET  /api/v1/messages/conversations
  POST /api/v1/messages/conversations
  GET  /api/v1/messages/conversations/{conv_id}/messages
  POST /api/v1/messages/conversations/{conv_id}/messages
  POST /api/v1/messages/conversations/{conv_id}/read
  GET  /api/v1/messages/conversations/{conv_id}/calls
  POST /api/v1/messages/conversations/{conv_id}/calls
  POST /api/v1/messages/presence
  POST /api/v1/messages/block/{target_user_id}
  WS   /api/v1/messages/ws
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from src.core.dependencies import AuthenticatedUser, get_current_user
from src.core.security import verify_jwt_token
from src.schemas.user import StandardEnvelope
from src.services.messaging_service import (
    block_user,
    broadcast_to_users,
    create_conversation,
    get_messages,
    list_call_history,
    list_conversations,
    mark_conversation_read,
    record_call_event,
    register_socket,
    send_message,
    set_presence,
    unregister_socket,
)

router = APIRouter(prefix="/messages", tags=["Messages & Calls"])


class CreateConversationRequest(BaseModel):
    participant_ids: List[str] = Field(..., min_length=1)
    title: Optional[str] = Field(default=None, max_length=120)
    participant_names: Dict[str, str] = Field(default_factory=dict)


class SendMessageRequest(BaseModel):
    body: str = Field(..., min_length=1, max_length=4000)
    attachment: Optional[Dict[str, str]] = None


class CallEventRequest(BaseModel):
    call_type: Literal["audio", "video"] = "video"
    status: Literal["started", "ended", "missed", "scheduled"] = "started"
    scheduled_for: Optional[str] = None


class PresenceRequest(BaseModel):
    presence: Literal["online", "busy", "offline"]


@router.get("/conversations", response_model=StandardEnvelope[List[Dict[str, Any]]])
def get_my_conversations(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[List[Dict[str, Any]]]:
    return StandardEnvelope(
        status="success",
        data=list_conversations(current_user),
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/conversations", response_model=StandardEnvelope[Dict[str, Any]])
def post_create_conversation(
    body: CreateConversationRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    conv = create_conversation(
        creator=current_user,
        participant_ids=body.participant_ids,
        title=body.title,
        participant_names=body.participant_names,
    )
    return StandardEnvelope(status="success", data=conv, timestamp=datetime.now(timezone.utc))


@router.get("/conversations/{conv_id}/messages", response_model=StandardEnvelope[List[Dict[str, Any]]])
def get_conversation_messages(
    conv_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[List[Dict[str, Any]]]:
    return StandardEnvelope(
        status="success",
        data=get_messages(conv_id=conv_id, user=current_user),
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/conversations/{conv_id}/messages", response_model=StandardEnvelope[Dict[str, Any]])
async def post_send_message(
    conv_id: str,
    body: SendMessageRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    msg = await send_message(conv_id=conv_id, sender=current_user, body=body.body, attachment=body.attachment)
    return StandardEnvelope(status="success", data=msg, timestamp=datetime.now(timezone.utc))


@router.post("/conversations/{conv_id}/read", response_model=StandardEnvelope[Dict[str, Any]])
def post_mark_read(
    conv_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=mark_conversation_read(conv_id=conv_id, user=current_user),
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/conversations/{conv_id}/calls", response_model=StandardEnvelope[List[Dict[str, Any]]])
def get_calls(
    conv_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[List[Dict[str, Any]]]:
    return StandardEnvelope(
        status="success",
        data=list_call_history(conv_id=conv_id, user=current_user),
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/conversations/{conv_id}/calls", response_model=StandardEnvelope[Dict[str, Any]])
def post_call_event(
    conv_id: str,
    body: CallEventRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    rec = record_call_event(
        conv_id=conv_id,
        actor=current_user,
        call_type=body.call_type,
        event_status=body.status,
        scheduled_for=body.scheduled_for,
    )
    return StandardEnvelope(status="success", data=rec, timestamp=datetime.now(timezone.utc))


@router.post("/presence", response_model=StandardEnvelope[Dict[str, Any]])
def post_presence(
    body: PresenceRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=set_presence(current_user.id, body.presence),
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/block/{target_user_id}", response_model=StandardEnvelope[Dict[str, Any]])
def post_block_user(
    target_user_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[Dict[str, Any]]:
    return StandardEnvelope(
        status="success",
        data=block_user(actor=current_user, target_user_id=target_user_id),
        timestamp=datetime.now(timezone.utc),
    )


@router.websocket("/ws")
async def messaging_websocket(
    websocket: WebSocket,
    token: str = Query(..., description="Bearer JWT access token"),
) -> None:
    """Real-time messaging & WebRTC signaling channel authenticated via JWT."""
    try:
        claims = verify_jwt_token(token)
        user_id = claims["sub"]
    except Exception:
        await websocket.close(code=4401)
        return

    await register_socket(user_id, websocket)
    try:
        while True:
            payload = await websocket.receive_json()
            msg_type = payload.get("type")
            target_user_id = payload.get("target_user_id")
            if msg_type in ("call_offer", "call_answer", "ice_candidate", "call_hangup", "call_reject") and target_user_id:
                await broadcast_to_users(
                    [target_user_id],
                    {
                        "type": msg_type,
                        "from_user_id": user_id,
                        "conversation_id": payload.get("conversation_id"),
                        "call_type": payload.get("call_type", "video"),
                        "sdp": payload.get("sdp"),
                        "candidate": payload.get("candidate"),
                    },
                )
    except WebSocketDisconnect:
        unregister_socket(user_id, websocket)
