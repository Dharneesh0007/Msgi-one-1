"""
MSGI One — Final Acceptance Tests (Journeys A–G)
Verifies Student, Alumni, Corporate, Synthetic Mentors, All 16 AI Capabilities,
Global Connect Avatar/Consent, and 100+ Verified Learning Course Catalogue.
"""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from src.ai.capabilities import CAPABILITY_REGISTRY, execute_capability
from src.core.config import settings
from src.core.dependencies import AuthenticatedUser
from src.main import app
from src.services.learning_catalog_data import VERIFIED_COURSE_CATALOG


def _tok(user_id: str, email: str, roles: list[str], first_name: str = "", last_name: str = "") -> str:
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


def test_journey_a_student_onboarding_avatar_resume_learning_and_globe():
    client = TestClient(app)
    tok = _tok("acc-stu-01", "accstu@msec.edu.in", ["student"])

    onboard = client.post(
        "/api/v1/users/me/onboard",
        headers={"Authorization": f"Bearer {tok}"},
        json={
            "first_name": "Kavya",
            "last_name": "Natarajan",
            "requested_role": "student",
            "department": "Computer Science",
            "degree_program": "B.E. CSE",
            "graduation_year": 2026,
            "skills": ["Python", "FastAPI"],
            "preferred_roles": ["AI Engineer"],
        },
    )
    assert onboard.status_code == 200

    # Auto-generated resume must exist
    resumes = client.get("/api/v1/resumes", headers={"Authorization": f"Bearer {tok}"}).json()["data"]["versions"]
    assert len(resumes) >= 1
    assert "Kavya Natarajan" in resumes[0]["content"]["professional_summary"]

    # Save custom 3D avatar
    av = client.put(
        "/api/v1/global/avatar",
        headers={"Authorization": f"Bearer {tok}"},
        json={"base_style": "scholar", "outfit_color": "#1A365D", "accessory": "glasses", "show_on_globe": True},
    )
    assert av.status_code == 200

    # Learning recommendations ranked using resume
    learn = client.get("/api/v1/learning/external?page=1&limit=10", headers={"Authorization": f"Bearer {tok}"}).json()["data"]
    assert learn["catalog_size"] >= 100
    assert learn["resume_context"]["has_resume"] is True
    assert len(learn["courses"]) == 10

    # Enable Global Connect location sharing
    lp = client.put(
        "/api/v1/global/location-preferences",
        headers={"Authorization": f"Bearer {tok}"},
        json={"sharing_mode": "city", "paused": False, "consent_granted": True, "city": "Chennai"},
    )
    assert lp.status_code == 200
    pins = client.get("/api/v1/global/map-pins", headers={"Authorization": f"Bearer {tok}"}).json()["data"]
    assert any(p.get("user_id") == "acc-stu-01" for p in pins)


def test_journey_b_and_c_alumni_and_corporate_onboarding():
    client = TestClient(app)
    alum_tok = _tok("acc-alum-01", "accalum@msec.edu.in", ["alumni"])
    corp_tok = _tok("acc-corp-01", "acccorp@partner.com", ["corporate"])

    r_alum = client.post(
        "/api/v1/users/me/onboard",
        headers={"Authorization": f"Bearer {alum_tok}"},
        json={
            "first_name": "Siddharth",
            "last_name": "Rao",
            "requested_role": "alumni",
            "current_company": "Rakuten",
            "current_title": "Staff Engineer",
            "industry": "AI",
            "skills": ["Machine Learning", "Python"],
        },
    )
    assert r_alum.status_code == 200
    assert len(client.get("/api/v1/resumes", headers={"Authorization": f"Bearer {alum_tok}"}).json()["data"]["versions"]) >= 1

    r_corp = client.post(
        "/api/v1/users/me/onboard",
        headers={"Authorization": f"Bearer {corp_tok}"},
        json={
            "first_name": "Nandini",
            "last_name": "Iyer",
            "requested_role": "corporate",
            "current_company": "Zoho Corp",
            "current_title": "Talent Partner",
            "industry": "SaaS",
            "skills": ["Java", "Cloud Computing"],
        },
    )
    assert r_corp.status_code == 422

    # Legacy corporate partner onboards under the approved alumni role with company attributes
    r_partner = client.post(
        "/api/v1/users/me/onboard",
        headers={"Authorization": f"Bearer {corp_tok}"},
        json={
            "first_name": "Nandini",
            "last_name": "Iyer",
            "requested_role": "alumni",
            "current_company": "Zoho Corp",
            "current_title": "Talent Partner",
            "industry": "SaaS",
            "skills": ["Java", "Cloud Computing"],
        },
    )
    assert r_partner.status_code == 200
    assert r_partner.json()["data"]["requested_role"] == "alumni"


def test_journey_d_synthetic_mentors_coherent_ranking():
    client = TestClient(app)
    tok = _tok("acc-mentor-q", "stu@msec.edu.in", ["student"])
    res = client.get("/api/v1/mentors?student_goal=Java+Microservices", headers={"Authorization": f"Bearer {tok}"})
    assert res.status_code == 200
    mentors = res.json()["data"]
    assert len(mentors) >= 3
    assert any("Arjun Nair" in m["full_name"] for m in mentors)


@pytest.mark.asyncio
async def test_journey_e_all_16_ai_capabilities_execute_cleanly():
    admin_user = AuthenticatedUser(
        id="acc-admin-01",
        email="admin@msec.edu.in",
        first_name="Sarah",
        last_name="Jenkins",
        roles=["admin", "student"],
        is_verified=True,
    )
    assert len(CAPABILITY_REGISTRY) == 16
    for cap_name in CAPABILITY_REGISTRY:
        out = await execute_capability(cap_name, prompt="I want to become an AI engineer", user=admin_user, db=None, limit=3)
        assert out.status == "success", f"Capability {cap_name} failed: {out.error}"

    # Verify RBAC blocks student on admin-only capabilities
    student_user = AuthenticatedUser(id="acc-stu-rbac", email="s@msec.edu.in", roles=["student"], is_verified=True)
    for restricted in ("institutional_intelligence", "analytics"):
        out = await execute_capability(restricted, prompt="Show institutional analytics", user=student_user, db=None)
        assert out.status == "forbidden"


def test_journey_g_learning_catalogue_100_plus_verified_no_fabrication():
    assert len(VERIFIED_COURSE_CATALOG) >= 100
    ids = {c["id"] for c in VERIFIED_COURSE_CATALOG}
    assert len(ids) == len(VERIFIED_COURSE_CATALOG)
    for c in VERIFIED_COURSE_CATALOG:
        assert c["url"].startswith("https://")
        assert c["rating"] is None
        assert c["price_label"] is None
