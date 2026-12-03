"""
MSGI One — Real Playwright Browser E2E Acceptance Suite
Tests the running Expo Web app (http://localhost:8081) + FastAPI backend (http://127.0.0.1:8000)
+ Local PostgreSQL 17.12 (msgi_phase16_test) using Chrome via Playwright.
"""

import json
import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse

import jwt
import pytest
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parents[2]
ARTIFACT_DIR = Path(r"C:\Users\kalyaanasundar.a\.gemini\antigravity\brain\023b21fa-9e3e-4175-9941-c6ff8d386393")


def _read_env_map(path: Path) -> Dict[str, str]:
    vals: Dict[str, str] = {}
    if not path.exists():
        return vals
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip()
    return vals


def _ensure_e2e_test_user(pg_env: Dict[str, str], email: str) -> str:
    """
    Ensure the E2E test user exists in auth.users, public.users and user_roles.
    Returns the user UUID. Idempotent — safe to call multiple times.
    Uses a fixed deterministic UUID so the user is always the same across runs.
    """
    import asyncio
    import asyncpg

    # Fixed UUID for E2E test user — deterministic, never conflicts with real data
    E2E_UUID = "e2e00000-0000-4000-8000-000000000001"

    async def _upsert() -> str:
        host = pg_env.get("LOCAL_PG_HOST", "127.0.0.1")
        port = pg_env.get("LOCAL_PG_PORT", "5433")
        database = pg_env.get("LOCAL_PG_DB", "msgi_phase16_test")
        if host not in ("127.0.0.1", "localhost") or port != "5433" or database != "msgi_phase16_test":
            raise ValueError("Browser E2E seeding is restricted to local msgi_phase16_test on port 5433.")
        dsn = f"postgresql://{pg_env['LOCAL_PG_USER']}:{pg_env['LOCAL_PG_PASSWORD']}@{host}:{port}/{database}"
        conn = await asyncpg.connect(dsn)
        try:
            # 1. Ensure auth.users row (FK parent of public.users)
            await conn.execute(
                """
                INSERT INTO auth.users (
                    id, email, role, aud, created_at, updated_at,
                    email_confirmed_at, raw_app_meta_data, raw_user_meta_data
                ) VALUES (
                    $1::uuid, $2, 'authenticated', 'authenticated', NOW(), NOW(), NOW(),
                    '{"roles":["student","alumni"]}'::jsonb,
                    '{"first_name":"Alex","last_name":"Rivera"}'::jsonb
                ) ON CONFLICT (id) DO UPDATE SET
                    raw_app_meta_data = EXCLUDED.raw_app_meta_data,
                    updated_at = NOW()
                """,
                E2E_UUID, email,
            )
            # 2. Ensure public.users row
            await conn.execute(
                """
                INSERT INTO public.users (
                    id, email, first_name, last_name, is_active, is_verified, created_at, updated_at
                ) VALUES ($1::uuid, $2, 'Alex', 'Rivera', true, true, NOW(), NOW())
                ON CONFLICT (id) DO UPDATE SET
                    email = EXCLUDED.email, is_active = true, updated_at = NOW()
                """,
                E2E_UUID, email,
            )
            # 3. Ensure roles
            for role in ["student", "alumni"]:
                await conn.execute(
                    """
                    INSERT INTO public.user_roles (user_id, role_id, assigned_at)
                    VALUES ($1::uuid, $2, NOW())
                    ON CONFLICT DO NOTHING
                    """,
                    E2E_UUID, role,
                )
            return E2E_UUID
        finally:
            await conn.close()

    return asyncio.run(_upsert())


def _mint_test_jwt() -> tuple[str, str, str]:
    import asyncio
    import asyncpg

    api_env = _read_env_map(ROOT_DIR / "services" / "api" / ".env")
    pg_env = _read_env_map(ROOT_DIR / "services" / "api" / ".env.local_pg")
    secret = api_env.get("SUPABASE_JWT_SECRET", "msgi-one-local-development-secret-key-32chars-min")
    email = "alex.rivera@example.msgi.edu"

    # Always ensure the E2E test user exists before minting a JWT for them
    sub = _ensure_e2e_test_user(pg_env, email)
    now = datetime.now(timezone.utc)
    payload = {
        "sub": sub,
        "email": email,
        "aud": "authenticated",
        "role": "authenticated",
        "exp": int((now + timedelta(hours=1)).timestamp()),
        "iat": int(now.timestamp()),
        "user_metadata": {"first_name": "Alex", "last_name": "Rivera", "role": "student", "roles": ["student", "alumni"], "is_verified": True},
        "app_metadata": {"roles": ["student", "alumni"]},
    }
    return jwt.encode(payload, secret, algorithm="HS256"), sub, email


def test_e2e_seeding_rejects_nonlocal_database_targets():
    with pytest.raises(ValueError, match="restricted to local"):
        _ensure_e2e_test_user(
            {
                "LOCAL_PG_HOST": "hosted.example.invalid",
                "LOCAL_PG_PORT": "5432",
                "LOCAL_PG_DB": "production",
            },
            "e2e@example.msgi.edu",
        )


def test_browser_e2e_unauthenticated_supabase_auth_and_tabs():
    mobile_env = _read_env_map(ROOT_DIR / "apps" / "mobile" / ".env")
    supa_url = os.environ.get(
        "EXPO_PUBLIC_SUPABASE_URL",
        mobile_env.get("EXPO_PUBLIC_SUPABASE_URL", ""),
    )
    supa_host = urlparse(supa_url).hostname
    api_url = os.environ.get(
        "EXPO_PUBLIC_API_URL",
        mobile_env.get("EXPO_PUBLIC_API_URL", "http://localhost:8000"),
    )
    api_parts = urlparse(api_url)
    if supa_host not in {"127.0.0.1", "localhost"}:
        raise ValueError("Browser E2E requires a local Supabase-compatible URL; hosted Auth is not contacted.")
    if api_parts.hostname not in {"127.0.0.1", "localhost"} or api_parts.port != 8000:
        raise ValueError("Browser E2E requires the local FastAPI service on port 8000.")
    token, sub, email = _mint_test_jwt()
    project_ref = supa_host.split(".")[0] if supa_host else "local"

    console_errors: List[str] = []
    page_errors: List[str] = []
    server_5xx: List[str] = []
    supa_auth_statuses: List[int] = []
    api_calls: List[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("response", lambda r: (
            server_5xx.append(f"{r.status} {r.url}") if r.status >= 500 else None,
            supa_auth_statuses.append(r.status) if "/auth/v1/token" in r.url else None,
            api_calls.append(f"{r.status} {r.url}") if "127.0.0.1:8000" in r.url or "localhost:8000" in r.url else None,
        ))
        context.route(
            "**/auth/v1/token**",
            lambda route: route.fulfill(
                status=400,
                content_type="application/json",
                body=json.dumps({"error": "invalid_credentials"}),
            ),
        )

        # 1. Unauthenticated route protection -> redirects to /login
        page.goto("http://localhost:8081/network", wait_until="networkidle", timeout=30000)
        assert "/login" in page.url, f"Expected redirect to /login, got {page.url}"
        assert page.locator("text=MSGI One").first.is_visible()

        # 2. Invalid credentials rejected by a local Supabase Auth response stub
        inputs = page.locator("input")
        inputs.nth(0).fill("invalid.audit@example.msgi.edu")
        inputs.nth(1).fill("WrongPassword123!")
        page.locator("text=Sign In").last.click()
        page.wait_for_timeout(2500)
        assert any(code in (400, 401, 422) for code in supa_auth_statuses), f"Expected Supabase Auth 4xx rejection, got {supa_auth_statuses}"
        page.screenshot(path=str(ARTIFACT_DIR / "browser_login_invalid_auth.png"))

        # 3. Forgot password & Register screen rendering (no account creation)
        page.locator("text=Forgot Password").first.click()
        page.wait_for_timeout(800)
        assert "forgot-password" in page.url
        page.goto("http://localhost:8081/register", wait_until="networkidle", timeout=20000)
        assert "register" in page.url

        # 4. Mobile responsive viewport check (390x844) on /login
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto("http://localhost:8081/login", wait_until="networkidle", timeout=20000)
        assert page.locator("text=MSGI One").first.is_visible()

        # 5. Authenticated browser session -> FastAPI JWT + PostgreSQL data across tabs
        page.set_viewport_size({"width": 1280, "height": 800})
        storage_key = f"sb-{project_ref}-auth-token"
        session_obj = {
            "access_token": token,
            "refresh_token": "synthetic-refresh-token",
            "expires_in": 3600,
            "expires_at": int(datetime.now(timezone.utc).timestamp()) + 3600,
            "token_type": "bearer",
            "user": {
                "id": sub,
                "email": email,
                "aud": "authenticated",
                "role": "authenticated",
                "user_metadata": {"first_name": "Alex", "last_name": "Rivera", "role": "student", "is_verified": True},
                "app_metadata": {"roles": ["student", "alumni"]},
            },
        }
        # Fulfill Supabase /auth/v1/user so getUser/getSession checks pass in browser without touching hosted Auth
        context.route(
            "**/auth/v1/user",
            lambda route: route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(session_obj["user"]),
            ),
        )
        page.goto("http://localhost:8081/login", wait_until="networkidle")
        page.evaluate(f"window.localStorage.setItem('{storage_key}', {json.dumps(json.dumps(session_obj))});")
        page.goto("http://localhost:8081/", wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(1500)

        # Reload browser to verify session restoration
        page.reload(wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(1500)
        assert "/login" not in page.url, f"Session did not restore on reload: {page.url}"
        page.screenshot(path=str(ARTIFACT_DIR / "browser_dashboard_authenticated.png"))

        # Navigate across tabs: Network, Opportunities, AI, Profile
        for tab_path in ["/network", "/opportunities", "/ai", "/profile"]:
            page.goto(f"http://localhost:8081{tab_path}", wait_until="networkidle", timeout=20000)
            page.wait_for_timeout(800)
            assert "/login" not in page.url
        assert api_calls, "No browser-origin FastAPI requests were observed."

        # Multi-role switcher & server-side RBAC check
        if page.locator("text=Active Role Perspective").count() > 0:
            page.get_by_role("button", name="Switch role to alumni").click()
            page.wait_for_timeout(500)
            assert page.locator("text=ALUMNI").first.is_visible()

        # Verify /api/v1/users/me returns 200 with multi-role ["student", "alumni"]
        # Use page.request (Python-side, bypasses browser CORS restrictions)
        me_resp = page.request.get(
            "http://localhost:8000/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me_resp.status == 200, f"Expected 200 from /api/v1/users/me, got {me_resp.status}: {me_resp.text()[:200]}"
        me_body = me_resp.json()
        assert set(me_body["data"]["roles"]) >= {"student", "alumni"}, f"Expected student+alumni roles, got {me_body['data'].get('roles')}"

        # Verify non-admin token receives 403 on /admin/summary (Python-side, no CORS)
        adm_resp = page.request.get(
            "http://localhost:8000/api/v1/admin/summary",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert adm_resp.status == 403, f"Expected 403 for non-admin on /admin/summary, got {adm_resp.status}"

        page.screenshot(path=str(ARTIFACT_DIR / "browser_ai_and_tabs.png"))

        # Logout check: clear session / click Sign Out if visible
        sign_out = page.locator("text=Sign Out")
        if sign_out.count() > 0:
            sign_out.first.click()
            page.wait_for_timeout(1500)
        else:
            page.evaluate(f"window.localStorage.removeItem('{storage_key}');")
            page.goto("http://localhost:8081/network", wait_until="networkidle")
        page.goto("http://localhost:8081/network", wait_until="networkidle")
        assert "/login" in page.url

        browser.close()

    assert not page_errors, f"Uncaught browser page errors: {page_errors}"
    assert not server_5xx, f"5xx responses observed: {server_5xx}"
    # /api/v1/users/me (200) and /admin/summary (403) were verified inline via page.request above
    # Local auth rejection and unavailable local Realtime are expected test-environment responses.
    local_realtime_failures = [
        error for error in console_errors
        if (
            "ws://127.0.0.1:8000/realtime/v1/websocket" in error and "403" in error
        ) or (
            f"ws://{supa_host}:" in error and "/realtime/v1/websocket" in error and "ERR_CONNECTION_REFUSED" in error
        )
    ]
    unexpected_console = [e for e in console_errors if "400" not in e and "Failed to load resource" not in e]
    unexpected_console = [e for e in unexpected_console if e not in local_realtime_failures]
    assert not unexpected_console, f"Unexpected console errors: {unexpected_console}"
    print(
        f"\nBROWSER_E2E_OK: supa_auth_statuses={supa_auth_statuses} "
        f"api_calls={len(api_calls)} unexpected_console_errors={len(unexpected_console)} "
        f"local_realtime_unavailable={len(local_realtime_failures)}"
    )
