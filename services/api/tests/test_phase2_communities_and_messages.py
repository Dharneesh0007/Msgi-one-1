"""
MSGI One — Phase 2 Tests: Communities Discussions & Real-Time Messages / WebRTC Signaling
"""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from src.core.config import settings
from src.main import app


def _token(user_id: str, email: str, roles: list[str], first_name: str, last_name: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=1)).timestamp()),
        "is_verified": True,
        "is_active": True,
        "user_metadata": {"first_name": first_name, "last_name": last_name},
        "app_metadata": {"roles": roles},
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm="HS256")


def test_communities_reddit_style_discussions_and_moderation():
    client = TestClient(app)
    student_tok = _token("stu-comm-01", "stu1@msec.edu.in", ["student"], "Divya", "Menon")
    admin_tok = _token("adm-comm-01", "adm1@msec.edu.in", ["admin"], "Sarah", "Jenkins")

    # Create a poll + discussion post
    created = client.post(
        "/api/v1/communities/posts",
        headers={"Authorization": f"Bearer {student_tok}"},
        json={
            "title": "Best LangGraph pattern for multi-agent handoffs?",
            "body": "Comparing supervisor routing vs state-machine subgraphs for our final-year project.",
            "topic": "Artificial Intelligence",
            "post_type": "poll",
            "poll_options": ["Supervisor Graph", "Event-Driven Mesh"],
        },
    )
    assert created.status_code == 200
    post_id = created.json()["data"]["id"]
    opt_id = created.json()["data"]["poll_options"][0]["id"]

    # Upvote, vote poll, save post
    v = client.post(
        f"/api/v1/communities/posts/{post_id}/vote",
        headers={"Authorization": f"Bearer {student_tok}"},
        json={"direction": 1},
    )
    assert v.status_code == 200
    pv = client.post(
        f"/api/v1/communities/posts/{post_id}/poll-vote",
        headers={"Authorization": f"Bearer {student_tok}"},
        json={"option_id": opt_id},
    )
    assert pv.status_code == 200
    assert pv.json()["data"]["poll_options"][0]["votes"] == 1

    sv = client.post(
        f"/api/v1/communities/posts/{post_id}/save",
        headers={"Authorization": f"Bearer {student_tok}"},
    )
    assert sv.status_code == 200
    assert sv.json()["data"]["is_saved"] is True

    # Comment & nested reply
    c1 = client.post(
        f"/api/v1/communities/posts/{post_id}/comments",
        headers={"Authorization": f"Bearer {student_tok}"},
        json={"body": "Supervisor graph is easier to audit with HITL gates."},
    )
    assert c1.status_code == 200
    cmt_id = c1.json()["data"]["id"]

    c2 = client.post(
        f"/api/v1/communities/posts/{post_id}/comments",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"body": "Agreed, especially for institutional audit logs.", "parent_comment_id": cmt_id},
    )
    assert c2.status_code == 200
    assert c2.json()["data"]["parent_comment_id"] == cmt_id

    # AI assist
    ai_res = client.post(
        "/api/v1/communities/posts/ai-assist",
        headers={"Authorization": f"Bearer {student_tok}"},
        json={"title": "LangGraph multi-agent handoffs", "body": "How to build AI agents?", "post_id": post_id},
    )
    assert ai_res.status_code == 200
    assert ai_res.json()["data"]["suggested_topic"] == "Artificial Intelligence"

    # Report & admin moderation
    rep = client.post(
        f"/api/v1/communities/posts/{post_id}/report",
        headers={"Authorization": f"Bearer {student_tok}"},
        json={"reason": "Test moderation check"},
    )
    assert rep.status_code == 200
    rep_id = rep.json()["data"]["id"]

    # Student cannot view moderation queue
    forbidden_q = client.get("/api/v1/communities/moderation/reports", headers={"Authorization": f"Bearer {student_tok}"})
    assert forbidden_q.status_code == 403

    res = client.post(
        f"/api/v1/communities/moderation/reports/{rep_id}/resolve",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"action": "dismiss"},
    )
    assert res.status_code == 200
    assert res.json()["data"]["status"] == "resolved"


def test_messages_conversations_realtime_ws_and_webrtc_signaling():
    client = TestClient(app)
    u1_tok = _token("msg-u1", "u1@msec.edu.in", ["student"], "Alex", "Rivera")
    u2_tok = _token("msg-u2", "u2@msec.edu.in", ["alumni"], "Kenji", "Sato")

    conv = client.post(
        "/api/v1/messages/conversations",
        headers={"Authorization": f"Bearer {u1_tok}"},
        json={"participant_ids": ["msg-u2"], "participant_names": {"msg-u2": "Kenji Sato"}},
    )
    assert conv.status_code == 200
    conv_id = conv.json()["data"]["id"]

    # Real-time WebSocket delivery & WebRTC signaling between 2 separate user sessions
    with client.websocket_connect(f"/api/v1/messages/ws?token={u2_tok}") as ws_u2:
        sent = client.post(
            f"/api/v1/messages/conversations/{conv_id}/messages",
            headers={"Authorization": f"Bearer {u1_tok}"},
            json={"body": "Hi Kenji, ready for our video mentoring call?"},
        )
        assert sent.status_code == 200
        pushed = ws_u2.receive_json()
        assert pushed["type"] == "new_message"
        assert pushed["data"]["body"] == "Hi Kenji, ready for our video mentoring call?"

        with client.websocket_connect(f"/api/v1/messages/ws?token={u1_tok}") as ws_u1:
            ws_u1.send_json(
                {
                    "type": "call_offer",
                    "target_user_id": "msg-u2",
                    "conversation_id": conv_id,
                    "call_type": "video",
                    "sdp": {"type": "offer", "sdp": "v=0..."},
                }
            )
            offer = ws_u2.receive_json()
            assert offer["type"] == "call_offer"
            assert offer["from_user_id"] == "msg-u1"
            assert offer["call_type"] == "video"

    # Call history & read receipts
    call_log = client.post(
        f"/api/v1/messages/conversations/{conv_id}/calls",
        headers={"Authorization": f"Bearer {u1_tok}"},
        json={"call_type": "video", "status": "started"},
    )
    assert call_log.status_code == 200

    read_res = client.post(
        f"/api/v1/messages/conversations/{conv_id}/read",
        headers={"Authorization": f"Bearer {u2_tok}"},
    )
    assert read_res.status_code == 200
    assert read_res.json()["data"]["marked_read"] == 1
