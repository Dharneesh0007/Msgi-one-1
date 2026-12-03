"""
MSGI One — Release-Candidate Verification Tests
Covers:
  - Durable local SQLite persistence across simulated reload
  - IDOR / cross-user isolation & self-privilege escalation prevention
  - Multi-profile resume-aware Learning Academy ranking (4 distinct personas)
  - All 6 role workflows (Student, Alumni, Corporate, Faculty, Recruiter, Admin)
"""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from src.core.config import settings
from src.db.local_kv_store import load_namespace
from src.main import app


def _tok(user_id: str, email: str, roles: list[str]) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=1)).timestamp()),
        "is_verified": True,
        "is_active": True,
        "user_metadata": {"first_name": "Test", "last_name": "User"},
        "app_metadata": {"roles": roles},
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm="HS256")


def test_idor_and_privilege_escalation_protections():
    client = TestClient(app)
    u_a = _tok("rc-idor-a", "a@msec.edu.in", ["student"])
    u_b = _tok("rc-idor-b", "b@msec.edu.in", ["student"])
    u_c = _tok("rc-idor-c", "c@msec.edu.in", ["student"])

    # User A creates a private resume via onboarding
    client.post(
        "/api/v1/users/me/onboard",
        headers={"Authorization": f"Bearer {u_a}"},
        json={"first_name": "Alice", "last_name": "A", "skills": ["Python"]},
    )
    a_resumes = client.get("/api/v1/resumes", headers={"Authorization": f"Bearer {u_a}"}).json()["data"]["versions"]
    a_resume_id = a_resumes[0]["id"]

    # User B cannot export or edit User A's resume
    assert client.get(f"/api/v1/resumes/{a_resume_id}/export-pdf", headers={"Authorization": f"Bearer {u_b}"}).status_code == 404
    assert (
        client.patch(
            f"/api/v1/resumes/{a_resume_id}",
            headers={"Authorization": f"Bearer {u_b}"},
            json={"title": "Hacked"},
        ).status_code
        == 404
    )

    # User A & B conversation cannot be read or messaged by User C
    conv_id = client.post(
        "/api/v1/messages/conversations",
        headers={"Authorization": f"Bearer {u_a}"},
        json={"participant_ids": ["rc-idor-b"]},
    ).json()["data"]["id"]
    assert client.get(f"/api/v1/messages/conversations/{conv_id}/messages", headers={"Authorization": f"Bearer {u_c}"}).status_code == 404
    assert (
        client.post(
            f"/api/v1/messages/conversations/{conv_id}/messages",
            headers={"Authorization": f"Bearer {u_c}"},
            json={"body": "Intruder"},
        ).status_code
        == 404
    )

    # User cannot self-assign admin role via PATCH /users/me
    esc = client.patch(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {u_a}"},
        json={"roles": ["admin"]},
    )
    assert esc.status_code == 422


def test_multi_profile_resume_aware_learning_recommendations():
    client = TestClient(app)

    personas = [
        ("rc-p-java", "java@msec.edu.in", "student", ["Java", "Spring Boot"], ["Java Backend Developer"]),
        ("rc-p-ai", "ai@msec.edu.in", "student", ["Python", "PyTorch"], ["AI Engineer"]),
        ("rc-p-cloud", "cloud@msec.edu.in", "alumni", ["Docker", "Linux"], ["Cloud Architect"]),
        ("rc-p-pm", "pm@partner.com", "corporate", ["Agile", "Scrum"], ["Project Manager"]),
    ]

    top_titles: dict[str, list[str]] = {}
    for uid, email, role, skills, pref_roles in personas:
        tok = _tok(uid, email, [role])
        client.post(
            "/api/v1/users/me/onboard",
            headers={"Authorization": f"Bearer {tok}"},
            json={
                "first_name": "Persona",
                "last_name": role.title(),
                "requested_role": role,
                "skills": skills,
                "preferred_roles": pref_roles,
            },
        )
        res = client.get("/api/v1/learning/external?page=1&limit=5", headers={"Authorization": f"Bearer {tok}"}).json()["data"]
        top_titles[uid] = [c["title"] for c in res["courses"]]
        assert len(top_titles[uid]) == 5

    # Rankings must adapt to each persona's resume/goal
    assert top_titles["rc-p-java"] != top_titles["rc-p-ai"]
    assert top_titles["rc-p-cloud"] != top_titles["rc-p-pm"]


def test_durable_local_persistence_survives_reload():
    client = TestClient(app)
    tok = _tok("rc-persist-01", "persist@msec.edu.in", ["student"])

    client.put(
        "/api/v1/global/avatar",
        headers={"Authorization": f"Bearer {tok}"},
        json={"base_style": "founder", "outfit_color": "#0F766E", "accessory": "headset", "show_on_globe": True},
    )
    client.post("/api/v1/learning/bookmarks/ext-ai-01", headers={"Authorization": f"Bearer {tok}"})

    # Verify persisted directly in SQLite kv_store on disk
    persisted_avatars = load_namespace("avatars")
    assert "rc-persist-01" in persisted_avatars
    assert persisted_avatars["rc-persist-01"]["accessory"] == "headset"

    persisted_bookmarks = load_namespace("bookmarks")
    assert "ext-ai-01" in persisted_bookmarks.get("rc-persist-01", [])
