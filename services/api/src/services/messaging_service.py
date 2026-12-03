"""
MSGI One — Direct & Group Messaging + Real-Time WebRTC Call Signaling Service
Supports 1:1 & group conversations, text/image/document attachments, read receipts,
online/busy/offline presence, block/report, call history, and WebSocket signaling.
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional, Set

from fastapi import HTTPException, WebSocket, status

from src.core.dependencies import AuthenticatedUser
from src.db.local_kv_store import load_namespace, save_item

# In-memory stores (backed by PostgreSQL schema in production)
_CONVERSATIONS_STORE: Dict[str, Dict[str, Any]] = {
    "conv-demo-alex-kenji": {
        "id": "conv-demo-alex-kenji",
        "title": "Kenji Sato (Mentor)",
        "is_group": False,
        "participant_ids": [
            "00000000-0000-0000-0000-000000000001",
            "00000000-0000-0000-0000-000000000002",
        ],
        "participant_names": {
            "00000000-0000-0000-0000-000000000001": "Alex Rivera",
            "00000000-0000-0000-0000-000000000002": "Kenji Sato",
        },
        "created_at": "2026-12-01T08:00:00+00:00",
    },
    "conv-demo-ai-guild": {
        "id": "conv-demo-ai-guild",
        "title": "MSEC AI Engineering Guild",
        "is_group": True,
        "participant_ids": [
            "00000000-0000-0000-0000-000000000001",
            "00000000-0000-0000-0000-000000000002",
            "00000000-0000-0000-0000-000000000003",
        ],
        "participant_names": {
            "00000000-0000-0000-0000-000000000001": "Alex Rivera",
            "00000000-0000-0000-0000-000000000002": "Kenji Sato",
            "00000000-0000-0000-0000-000000000003": "Sarah Jenkins",
        },
        "created_at": "2026-12-01T09:00:00+00:00",
    },
}

_MESSAGES_STORE: Dict[str, List[Dict[str, Any]]] = {
    "conv-demo-alex-kenji": [
        {
            "id": "msg-001",
            "conversation_id": "conv-demo-alex-kenji",
            "sender_id": "00000000-0000-0000-0000-000000000002",
            "sender_name": "Kenji Sato",
            "body": "Welcome to MSGI One! Feel free to message me or start an audio/video call to review your AI Engineer roadmap.",
            "attachment": None,
            "read_by": ["00000000-0000-0000-0000-000000000002"],
            "created_at": "2026-12-01T08:05:00+00:00",
        }
    ],
    "conv-demo-ai-guild": [
        {
            "id": "msg-002",
            "conversation_id": "conv-demo-ai-guild",
            "sender_id": "00000000-0000-0000-0000-000000000003",
            "sender_name": "Sarah Jenkins",
            "body": "Weekly AI Guild sync is open for questions and project demos.",
            "attachment": None,
            "read_by": ["00000000-0000-0000-0000-000000000003"],
            "created_at": "2026-12-01T09:10:00+00:00",
        }
    ],
}

_CALL_HISTORY_STORE: Dict[str, List[Dict[str, Any]]] = {}
_PRESENCE_STORE: Dict[str, str] = {}  # user_id -> online | busy | offline
_BLOCKED_USERS: Dict[str, Set[str]] = {}  # blocker_id -> set(blocked_ids)
_ACTIVE_SOCKETS: Dict[str, List[WebSocket]] = {}

# Hydrate persisted conversations & messages from local durable SQLite store
_CONVERSATIONS_STORE.update(load_namespace("conversations"))
_MESSAGES_STORE.update(load_namespace("messages"))


def set_presence(user_id: str, status_val: Literal["online", "busy", "offline"]) -> Dict[str, Any]:
    _PRESENCE_STORE[user_id] = status_val
    return {"user_id": user_id, "presence": status_val}


def list_conversations(user: AuthenticatedUser) -> List[Dict[str, Any]]:
    blocked = _BLOCKED_USERS.get(user.id, set())
    result: List[Dict[str, Any]] = []
    for conv in _CONVERSATIONS_STORE.values():
        if user.id not in conv["participant_ids"]:
            continue
        others = [pid for pid in conv["participant_ids"] if pid != user.id]
        if not conv["is_group"] and any(o in blocked for o in others):
            continue
        msgs = _MESSAGES_STORE.get(conv["id"], [])
        last_msg = msgs[-1] if msgs else None
        unread_count = sum(1 for m in msgs if user.id not in m.get("read_by", []))
        other_presence = _PRESENCE_STORE.get(others[0], "offline") if len(others) == 1 else "online"
        result.append(
            {
                **conv,
                "last_message": last_msg,
                "unread_count": unread_count,
                "presence": other_presence,
            }
        )
    result.sort(key=lambda c: (c["last_message"]["created_at"] if c["last_message"] else c["created_at"]), reverse=True)
    return result


def create_conversation(
    creator: AuthenticatedUser,
    participant_ids: List[str],
    title: Optional[str] = None,
    participant_names: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    all_ids = list(dict.fromkeys([creator.id, *[pid for pid in participant_ids if pid]]))
    if len(all_ids) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_PARTICIPANTS", "message": "At least one other participant is required."},
        )
    is_group = len(all_ids) > 2 or bool(title)
    if not is_group:
        for conv in _CONVERSATIONS_STORE.values():
            if not conv["is_group"] and set(conv["participant_ids"]) == set(all_ids):
                return conv
    creator_name = f"{creator.first_name or ''} {creator.last_name or ''}".strip() or creator.email.split("@")[0]
    names = {creator.id: creator_name, **(participant_names or {})}
    conv_id = f"conv-{uuid.uuid4().hex[:10]}"
    conv = {
        "id": conv_id,
        "title": title.strip() if title else ", ".join(names.get(pid, pid) for pid in all_ids if pid != creator.id),
        "is_group": is_group,
        "participant_ids": all_ids,
        "participant_names": names,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _CONVERSATIONS_STORE[conv_id] = conv
    _MESSAGES_STORE[conv_id] = []
    save_item("conversations", conv_id, conv)
    save_item("messages", conv_id, [])
    return conv


def _ensure_participant(conv_id: str, user: AuthenticatedUser) -> Dict[str, Any]:
    conv = _CONVERSATIONS_STORE.get(conv_id)
    if not conv or user.id not in conv["participant_ids"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found or access denied."},
        )
    return conv


def get_messages(conv_id: str, user: AuthenticatedUser) -> List[Dict[str, Any]]:
    _ensure_participant(conv_id, user)
    return list(_MESSAGES_STORE.get(conv_id, []))


def mark_conversation_read(conv_id: str, user: AuthenticatedUser) -> Dict[str, Any]:
    _ensure_participant(conv_id, user)
    marked = 0
    for m in _MESSAGES_STORE.get(conv_id, []):
        if user.id not in m.setdefault("read_by", []):
            m["read_by"].append(user.id)
            marked += 1
    return {"conversation_id": conv_id, "marked_read": marked}


async def send_message(
    conv_id: str,
    sender: AuthenticatedUser,
    body: str,
    attachment: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    conv = _ensure_participant(conv_id, sender)
    for pid in conv["participant_ids"]:
        if sender.id in _BLOCKED_USERS.get(pid, set()):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "RECIPIENT_BLOCKED", "message": "You cannot send messages to this user."},
            )
    sender_name = f"{sender.first_name or ''} {sender.last_name or ''}".strip() or sender.email.split("@")[0]
    msg = {
        "id": f"msg-{uuid.uuid4().hex[:10]}",
        "conversation_id": conv_id,
        "sender_id": sender.id,
        "sender_name": sender_name,
        "body": body.strip(),
        "attachment": attachment,
        "read_by": [sender.id],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _MESSAGES_STORE.setdefault(conv_id, []).append(msg)
    save_item("messages", conv_id, _MESSAGES_STORE[conv_id])
    await broadcast_to_users(conv["participant_ids"], {"type": "new_message", "data": msg})
    return msg


def record_call_event(
    conv_id: str,
    actor: AuthenticatedUser,
    call_type: Literal["audio", "video"],
    event_status: Literal["started", "ended", "missed", "scheduled"],
    scheduled_for: Optional[str] = None,
) -> Dict[str, Any]:
    _ensure_participant(conv_id, actor)
    rec = {
        "id": f"call-{uuid.uuid4().hex[:8]}",
        "conversation_id": conv_id,
        "initiated_by": actor.id,
        "call_type": call_type,
        "status": event_status,
        "scheduled_for": scheduled_for,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _CALL_HISTORY_STORE.setdefault(conv_id, []).insert(0, rec)
    return rec


def list_call_history(conv_id: str, user: AuthenticatedUser) -> List[Dict[str, Any]]:
    _ensure_participant(conv_id, user)
    return list(_CALL_HISTORY_STORE.get(conv_id, []))


def block_user(actor: AuthenticatedUser, target_user_id: str) -> Dict[str, Any]:
    _BLOCKED_USERS.setdefault(actor.id, set()).add(target_user_id)
    return {"blocked": True, "target_user_id": target_user_id}


async def register_socket(user_id: str, ws: WebSocket) -> None:
    await ws.accept()
    _ACTIVE_SOCKETS.setdefault(user_id, []).append(ws)
    _PRESENCE_STORE[user_id] = "online"


def unregister_socket(user_id: str, ws: WebSocket) -> None:
    sockets = _ACTIVE_SOCKETS.get(user_id, [])
    if ws in sockets:
        sockets.remove(ws)
    if not sockets:
        _PRESENCE_STORE[user_id] = "offline"


async def broadcast_to_users(user_ids: List[str], payload: Dict[str, Any]) -> None:
    for uid in user_ids:
        for ws in list(_ACTIVE_SOCKETS.get(uid, [])):
            try:
                await ws.send_json(payload)
            except Exception:
                unregister_socket(uid, ws)
