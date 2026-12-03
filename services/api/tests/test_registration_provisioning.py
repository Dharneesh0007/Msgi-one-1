"""
MSGI One — Automatic User Registration & Identity Provisioning Tests
Tests local dev-register, dev-login, /auth/bootstrap, /users/me/onboard,
role self-assignment prevention, duplicate email rejection, and idempotency.
"""

from pathlib import Path
import os
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from src.core.config import settings
from src.db.session import AsyncSessionLocal
from src.main import app


def _ensure_local_pg_available() -> bool:
    env_file = Path(__file__).resolve().parents[1] / ".env.local_pg"
    return env_file.exists() or bool(os.getenv("DATABASE_URL", "").startswith("postgresql"))


@pytest.mark.asyncio
async def test_registration_lifecycle_all_roles_and_guards():
    if AsyncSessionLocal is None or not _ensure_local_pg_available():
        pytest.skip("Local PostgreSQL session not configured")

    orig_env = settings.ENVIRONMENT
    orig_debug = settings.DEBUG
    settings.ENVIRONMENT = "development"
    settings.DEBUG = True

    test_emails = [
        "reg.student@msgi.test",
        "reg.alumni@msgi.test",
        "reg.faculty@msgi.test",
        "reg.recruiter@msgi.test",
        "reg.adminattempt@msgi.test",
    ]

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # 1. Invalid email & weak password
            r_bad_email = await client.post("/api/v1/auth/dev-register", json={"email": "notanemail", "password": "Password123"})
            assert r_bad_email.status_code == 422

            r_weak_pw = await client.post("/api/v1/auth/dev-register", json={"email": "weak@msgi.test", "password": "short"})
            assert r_weak_pw.status_code == 422

            # 2. Student registration -> auto public.users + student role
            r_stu = await client.post("/api/v1/auth/dev-register", json={
                "email": "reg.student@msgi.test", "password": "Password123!", "requested_role": "student"
            })
            assert r_stu.status_code == 200, r_stu.text
            stu_token = r_stu.json()["data"]["access_token"]
            stu_id = r_stu.json()["data"]["user"]["id"]

            r_me = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {stu_token}"})
            assert r_me.status_code == 200
            assert r_me.json()["data"]["id"] == stu_id
            assert "student" in r_me.json()["data"]["roles"]

            # 3. Duplicate email rejected with 409
            r_dup = await client.post("/api/v1/auth/dev-register", json={
                "email": "reg.student@msgi.test", "password": "Password123!", "requested_role": "student"
            })
            assert r_dup.status_code == 409

            # 4. Alumni, Faculty, Recruiter -> start as 'student' + pending VerificationRequest
            for role, email in [
                ("alumni", "reg.alumni@msgi.test"),
                ("faculty", "reg.faculty@msgi.test"),
                ("recruiter", "reg.recruiter@msgi.test"),
            ]:
                r = await client.post("/api/v1/auth/dev-register", json={
                    "email": email, "password": "Password123!", "requested_role": role
                })
                assert r.status_code == 200, r.text
                tok = r.json()["data"]["access_token"]
                me = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {tok}"})
                assert me.status_code == 200
                assert me.json()["data"]["roles"] == ["student"]
                assert me.json()["data"]["requested_role"] == role

            # 5. Admin self-assignment blocked (downgraded to 'student')
            r_adm = await client.post("/api/v1/auth/dev-register", json={
                "email": "reg.adminattempt@msgi.test", "password": "Password123!", "requested_role": "admin"
            })
            assert r_adm.status_code == 200
            adm_tok = r_adm.json()["data"]["access_token"]
            me_adm = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {adm_tok}"})
            assert me_adm.json()["data"]["roles"] == ["student"]
            assert me_adm.json()["data"]["requested_role"] == "student"

            # 6. Idempotent /auth/bootstrap + onboarding + subsequent dev-login
            r_boot = await client.post("/api/v1/auth/bootstrap", headers={"Authorization": f"Bearer {stu_token}"})
            assert r_boot.status_code == 200

            r_onb = await client.post(
                "/api/v1/users/me/onboard",
                headers={"Authorization": f"Bearer {stu_token}"},
                json={"first_name": "Reg", "last_name": "Student", "requested_role": "student"},
            )
            assert r_onb.status_code == 200
            assert r_onb.json()["data"]["is_profile_complete"] is True

            r_login = await client.post("/api/v1/auth/dev-login", json={
                "email": "reg.student@msgi.test", "password": "Password123!"
            })
            assert r_login.status_code == 200
            login_tok = r_login.json()["data"]["access_token"]
            me_after = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {login_tok}"})
            assert me_after.json()["data"]["first_name"] == "Reg"
    finally:
        settings.ENVIRONMENT = orig_env
        settings.DEBUG = orig_debug
        async with AsyncSessionLocal() as s:
            for em in test_emails:
                await s.execute(text("DELETE FROM public.users WHERE email = :em"), {"em": em})
                await s.execute(text("DELETE FROM auth.users WHERE email = :em"), {"em": em})
            await s.commit()
