"""
MSGI One — Phase 1 Tests: Real Member Discovery, Notifications, Privacy & Resume Builder
"""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from src.core.config import settings
from src.main import app


def _make_token(user_id: str, email: str, roles: list[str], first_name: str = "", last_name: str = "") -> str:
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


def test_real_member_discovery_notifications_and_privacy():
    client = TestClient(app)

    peer_token = _make_token("real-peer-01", "peer1@msec.edu.in", ["student"], "Ananya", "Rao")
    opted_out_token = _make_token("real-peer-02", "peer2@msec.edu.in", ["student"], "Vikram", "Nair")
    newcomer_token = _make_token("real-new-03", "newcomer@msec.edu.in", ["student"])
    private_token = _make_token("real-priv-04", "private@msec.edu.in", ["student"])

    # Peer 1 opts in (default)
    r1 = client.post(
        "/api/v1/users/me/onboard",
        headers={"Authorization": f"Bearer {peer_token}"},
        json={
            "first_name": "Ananya",
            "last_name": "Rao",
            "department": "Computer Science",
            "skills": ["Python", "AI"],
        },
    )
    assert r1.status_code == 200

    # Peer 2 opts out of new member notifications
    r2 = client.post(
        "/api/v1/users/me/onboard",
        headers={"Authorization": f"Bearer {opted_out_token}"},
        json={
            "first_name": "Vikram",
            "last_name": "Nair",
            "department": "Computer Science",
        },
    )
    assert r2.status_code == 200
    client.patch(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {opted_out_token}"},
        json={
            "preferences": {
                "theme": "system",
                "push_notifications_enabled": True,
                "email_digests_enabled": True,
                "profile_visibility": "institution_only",
                "discoverable": True,
                "new_member_notifications": False,
            }
        },
    )

    # Newcomer completes onboarding -> should notify Peer 1, NOT Peer 2
    r3 = client.post(
        "/api/v1/users/me/onboard",
        headers={"Authorization": f"Bearer {newcomer_token}"},
        json={
            "first_name": "Meera",
            "last_name": "Krishnan",
            "department": "Computer Science",
            "skills": ["Python", "LangGraph"],
            "profile_visibility": "institution_only",
            "discoverable": True,
        },
    )
    assert r3.status_code == 200

    # Private user completes onboarding -> must NOT appear in discovery
    r4 = client.post(
        "/api/v1/users/me/onboard",
        headers={"Authorization": f"Bearer {private_token}"},
        json={
            "first_name": "Hidden",
            "last_name": "Member",
            "department": "Computer Science",
            "profile_visibility": "private",
            "discoverable": False,
        },
    )
    assert r4.status_code == 200

    # Check Peer 1 discovery feed
    disc = client.get("/api/v1/discovery/members", headers={"Authorization": f"Bearer {peer_token}"})
    assert disc.status_code == 200
    data = disc.json()["data"]
    recent_ids = [m["user_id"] for m in data["recently_joined"]]
    assert "real-new-03" in recent_ids
    assert "real-priv-04" not in recent_ids
    # Ensure no private email leaked in discovery card
    newcomer_card = next(m for m in data["recently_joined"] if m["user_id"] == "real-new-03")
    assert "email" not in newcomer_card
    assert newcomer_card["is_synthetic"] is False

    # Check notifications: Peer 1 received new member notification, Peer 2 did not
    n1 = client.get("/api/v1/notifications", headers={"Authorization": f"Bearer {peer_token}"}).json()["data"]
    assert any(n["event_type"] == "new_member_joined" and "Meera Krishnan" in n["message"] for n in n1)
    n2 = client.get("/api/v1/notifications", headers={"Authorization": f"Bearer {opted_out_token}"}).json()["data"]
    assert not any(n["event_type"] == "new_member_joined" and "Meera Krishnan" in n["message"] for n in n2)

    # Connect & Dismiss
    conn = client.post("/api/v1/discovery/connect/real-new-03", headers={"Authorization": f"Bearer {peer_token}"})
    assert conn.status_code == 200
    assert conn.json()["data"]["connected"] is True

    dism = client.post("/api/v1/discovery/dismiss/real-peer-02", headers={"Authorization": f"Bearer {peer_token}"})
    assert dism.status_code == 200
    disc_after = client.get("/api/v1/discovery/members", headers={"Authorization": f"Bearer {peer_token}"}).json()["data"]
    assert all(m["user_id"] != "real-peer-02" for m in disc_after["people_you_may_know"])


def test_resume_generation_versioning_and_pdf_export():
    client = TestClient(app)
    token = _make_token("resume-user-01", "student@msec.edu.in", ["student"], "Karthik", "Subramanian")

    profile_payload = {
        "full_name": "Karthik Subramanian",
        "email": "student@msec.edu.in",
        "institution": "Meenakshi Sundararajan Engineering College",
        "department": "Computer Science & Engineering",
        "degree": "B.E. CSE",
        "graduation_year": 2026,
        "technical_skills": ["FastAPI", "React Native"],
        "programming_languages": ["Python", "TypeScript"],
        "projects": [
            {
                "title": "MSGI AI Mentor",
                "description": "Built a multi-agent career advisor.",
                "technologies": ["Python", "LangGraph"],
            }
        ],
    }

    gen = client.post(
        "/api/v1/resumes/generate",
        headers={"Authorization": f"Bearer {token}"},
        json={"profile": profile_payload, "template_id": "classic_ats"},
    )
    assert gen.status_code == 200
    gen_data = gen.json()["data"]
    assert gen_data["completeness_score"] > 0
    assert "Karthik Subramanian" in gen_data["content"]["professional_summary"]

    # Save primary resume
    save1 = client.post(
        "/api/v1/resumes",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "AI Engineer Resume",
            "template_id": "classic_ats",
            "is_primary": True,
            "confirm_replace": False,
            "input_profile": profile_payload,
            "content": gen_data["content"],
        },
    )
    assert save1.status_code == 200
    resume_id = save1.json()["data"]["id"]

    # Saving another primary without confirm_replace=True must return 409
    save_conflict = client.post(
        "/api/v1/resumes",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Backend Resume",
            "template_id": "modern_executive",
            "is_primary": True,
            "confirm_replace": False,
            "input_profile": profile_payload,
            "content": gen_data["content"],
        },
    )
    assert save_conflict.status_code == 409

    # Regenerate summary section
    regen = client.post(
        f"/api/v1/resumes/{resume_id}/regenerate-section",
        headers={"Authorization": f"Bearer {token}"},
        json={"section": "professional_summary"},
    )
    assert regen.status_code == 200

    # Export valid PDF binary
    pdf_res = client.get(
        f"/api/v1/resumes/{resume_id}/export-pdf",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-1.4")
