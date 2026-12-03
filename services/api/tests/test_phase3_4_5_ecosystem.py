"""
MSGI One — Phases 3, 4 & 5 Tests:
  - External Learning Discovery (Udemy, Coursera, edX, NPTEL) + Bookmarks + AI Advisor
  - Global Connect 3D Avatar Persistence & Opt-In Location Consent / Revocation
  - Flagship Goal-to-Outcome Cross-Module AI Orchestration
"""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from src.core.config import settings
from src.main import app


def _token(user_id: str, email: str, roles: list[str]) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=1)).timestamp()),
        "is_verified": True,
        "is_active": True,
        "user_metadata": {"first_name": "Alex", "last_name": "Rivera"},
        "app_metadata": {"roles": roles},
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm="HS256")


def test_external_learning_bookmarks_and_advisor():
    client = TestClient(app)
    tok = _token("learn-u1", "alex@msec.edu.in", ["student"])

    res = client.get("/api/v1/learning/external?provider=NPTEL", headers={"Authorization": f"Bearer {tok}"})
    assert res.status_code == 200
    data = res.json()["data"]
    assert len(data["courses"]) >= 1
    assert all(c["provider"] == "NPTEL" for c in data["courses"])
    assert len(data["provider_search_links"]) == 4

    cid = data["courses"][0]["id"]
    bm = client.post(f"/api/v1/learning/bookmarks/{cid}", headers={"Authorization": f"Bearer {tok}"})
    assert bm.status_code == 200
    assert bm.json()["data"]["is_saved"] is True

    adv = client.post(
        "/api/v1/learning/advisor",
        headers={"Authorization": f"Bearer {tok}"},
        json={"goal": "Become an AI Engineer"},
    )
    assert adv.status_code == 200
    assert len(adv.json()["data"]["recommended_pathway"]) >= 1


def test_global_avatar_and_opt_in_location_privacy():
    client = TestClient(app)
    tok = _token("globe-u1", "alex@msec.edu.in", ["student"])

    # Default location must be hidden
    lp0 = client.get("/api/v1/global/location-preferences", headers={"Authorization": f"Bearer {tok}"})
    assert lp0.status_code == 200
    assert lp0.json()["data"]["sharing_mode"] == "hidden"

    # Save custom 3D avatar
    av = client.put(
        "/api/v1/global/avatar",
        headers={"Authorization": f"Bearer {tok}"},
        json={"base_style": "engineer", "outfit_color": "#C9A227", "accessory": "grad_cap", "show_on_globe": True},
    )
    assert av.status_code == 200
    assert av.json()["data"]["accessory"] == "grad_cap"

    # Opt-in city-level location
    lp1 = client.put(
        "/api/v1/global/location-preferences",
        headers={"Authorization": f"Bearer {tok}"},
        json={"sharing_mode": "city", "paused": False, "consent_granted": True, "city": "Tokyo"},
    )
    assert lp1.status_code == 200
    assert lp1.json()["data"]["latitude"] == 35.7  # Rounded city precision

    pins = client.get("/api/v1/global/map-pins", headers={"Authorization": f"Bearer {tok}"}).json()["data"]
    assert any(p.get("user_id") == "globe-u1" for p in pins)

    # Revoke consent -> pin must disappear immediately
    lp2 = client.put(
        "/api/v1/global/location-preferences",
        headers={"Authorization": f"Bearer {tok}"},
        json={"sharing_mode": "hidden", "paused": False, "consent_granted": False},
    )
    assert lp2.status_code == 200
    pins_after = client.get("/api/v1/global/map-pins", headers={"Authorization": f"Bearer {tok}"}).json()["data"]
    assert not any(p.get("user_id") == "globe-u1" for p in pins_after)


def test_goal_to_outcome_cross_module_orchestration():
    client = TestClient(app)
    tok = _token("g2o-u1", "alex@msec.edu.in", ["student"])

    res = client.post(
        "/api/v1/ai/goal-to-outcome",
        headers={"Authorization": f"Bearer {tok}"},
        json={"goal": "I want to become an AI engineer within one year."},
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["trace_id"].startswith("g2o-")
    assert len(data["milestones"]) == 4
    assert len(data["traces"]) == 7
    assert "learning_advisor" in data["modules"]
    assert "career_recommendation" in data["modules"]
    assert "mentor_matching" in data["modules"]
    assert "community" in data["modules"]
    assert all(m["status"] == "success" for m in data["modules"].values())
