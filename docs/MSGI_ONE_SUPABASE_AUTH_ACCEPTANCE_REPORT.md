# MSGI One — Supabase Auth Acceptance Report

| Criterion | Status | Evidence |
|---|---|---|
| Hosted Supabase Client Initialization & Invalid-Login Rejection | **HOSTED VERIFIED** | Browser Playwright login hit live `supabase.co/auth/v1/token` → HTTP `400` (`browser_login_invalid_auth.png`) |
| Protected Routes, Session Persistence & Logout in Browser | **VERIFIED** | `/network` → `/login` redirect, `page.reload()` restoration, logout re-protection (`test_browser_e2e_playwright.py`) |
| Backend JWT Validation (`HS256` / `ES256` / `RS256`) | **VERIFIED** | `verify_jwt_token()` & `get_current_user()` tested across 5 roles + multi-role accounts; `401` on missing/invalid JWT |
| PostgreSQL `auth.users` Trigger & RLS Isolation | **LOCALLY VERIFIED ONLY** | `on_auth_user_created` → `handle_new_auth_user()`, `SET LOCAL ROLE authenticated` + `request.jwt.claim.sub` verified on PG 17.12 |
| Hosted New-Account Registration / Email Confirmation | **REQUIRES USER INPUT** | Held to avoid creating unapproved hosted Supabase Auth accounts |
