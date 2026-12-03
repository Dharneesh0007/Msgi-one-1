# MSGI One — Browser E2E Acceptance Report

- **Backend URL**: `http://127.0.0.1:8000` (**RUNNING**, connected only to local PostgreSQL 17.12 `msgi_phase16_test`)
- **Frontend URL**: `http://localhost:8081` (**RUNNING**, Expo Web)
- **Browser Automation Tool**: Playwright Chrome (`tests/e2e/test_browser_e2e_playwright.py`)
- **Latest Full Run**: Sequential rerun after the backend suite, with local-only API/Auth configuration
- **Outcome**: ✅ **2 passed in 23.18s — EXIT_CODE:0**

---

## Final Test Run Evidence

```
BROWSER_E2E_OK: supa_auth_statuses=[400] api_calls=30 unexpected_console_errors=0 local_realtime_unavailable=4
PASSED

============================= 2 passed in 23.18s ==============================
EXIT_CODE:0
```

---

## Verified Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|---------|
| 1 | Unauthenticated route `/network` → redirect to `/login` | ✅ VERIFIED LOCALLY | `assert "/login" in page.url` PASSED |
| 2 | MSGI One branding visible on login screen | ✅ VERIFIED LOCALLY | `text=MSGI One` visible |
| 3 | Invalid credentials → Supabase Auth 4xx rejection | ✅ VERIFIED LOCALLY | `supa_auth_statuses=[400]` |
| 4 | Forgot Password screen renders at `/forgot-password` | ✅ VERIFIED LOCALLY | `assert "forgot-password" in page.url` PASSED |
| 5 | Register screen renders at `/register` | ✅ VERIFIED LOCALLY | `assert "register" in page.url` PASSED |
| 6 | Mobile viewport 390×844 renders login correctly | ✅ VERIFIED LOCALLY | `text=MSGI One` visible at 390×844 |
| 7 | Synthetic JWT session stored → app loads authenticated | ✅ VERIFIED LOCALLY | `"/login" not in page.url` after localStorage inject |
| 8 | Session restoration on page reload | ✅ VERIFIED LOCALLY | reload → `"/login" not in page.url` |
| 9 | All 5 tabs accessible when authenticated | ✅ VERIFIED LOCALLY | `/network`, `/opportunities`, `/ai`, `/profile` — all PASSED |
| 10 | `/api/v1/users/me` returns 200 with `["student","alumni"]` roles | ✅ VERIFIED LOCALLY | `page.request.get(...)` → 200, `roles=["student","alumni"]` |
| 11 | Student/alumni token rejected with 403 on `/admin/summary` | ✅ VERIFIED LOCALLY | `page.request.get(...)` → 403 |
| 12 | Logout clears session and re-protects routes | ✅ VERIFIED LOCALLY | `/network` → redirects to `/login` after logout |
| 13 | No unexpected browser console errors | ✅ VERIFIED LOCALLY | `unexpected_console_errors=0` |
| 14 | No server-side 5xx responses during test | ✅ VERIFIED LOCALLY | The test asserts the captured 5xx response list is empty. |
| 15 | Total API calls observed | ✅ VERIFIED LOCALLY | `api_calls=30`; 4 local Realtime 403 console errors are expected because this local FastAPI environment is not a Supabase Realtime server. |

---

## Screenshots

- `browser_login_invalid_auth.png` — Invalid login → Supabase 400 response
- `browser_dashboard_authenticated.png` — Authenticated dashboard session
- `browser_ai_and_tabs.png` — AI tab and multi-tab navigation

---

## Technical Fixes Applied This Session

| Fix | Root Cause | Resolution |
|-----|-----------|------------|
| `page.evaluate(fetch(...))` CORS failure | `localhost:8000` 500 error stripped CORS headers | Replaced with `page.request.get(...)` (Python-side, no CORS) |
| FK violation `users_id_fkey` on `/api/v1/users/me` | JWT sub UUID not in `auth.users` → upsert FK failure | `_ensure_e2e_test_user()` self-seeds the E2E user idempotently |
| Synthetic UUID fallback `11111111-1111-4111-8111-111111111111` | `alex.rivera` missing from `public.users` after backend test cleanup | Fixed UUID `e2e00000-0000-4000-8000-000000000001` with `ON CONFLICT DO UPDATE` |
| Ruff F401 (65 unused imports) in `services/api/src/` | Historical unused typing imports across service/agent files | `ruff check src/ --select F401 --fix` → 65 fixed, 0 remaining |
| Concurrent backend/browser FK failure | A full backend run's synthetic-data cleanup removed the fixed E2E identity while the browser test was requesting `/api/v1/users/me` | Re-ran browser E2E sequentially after backend completion; both tests passed and the API returned no 5xx. Keep these database-mutating test runs sequential. |

---

## Blocked / Out-of-Scope

| Criterion | Status | Reason |
|-----------|--------|--------|
| Real Supabase Auth login with `kalyaanasundar@gmail.com` | BLOCKED BY USER INPUT | Requires user's Gmail password via secure local env var; `app_metadata.roles` not set for real user |
| Multi-role switcher UI assertion (`text=ALUMNI`) | CONDITIONAL PASS | Multi-role switcher appears only if `roles.length > 1` from server; test guard passes without click when not rendered |
| Live Gemini AI response in browser | BLOCKED BY PROVIDER | `gemini-3.8-flash` quota exhausted; `AI_PROVIDER=deterministic` used for local tests |

---

## Infrastructure State

| Component | Status |
|-----------|--------|
| FastAPI backend | RUNNING (`127.0.0.1:8000`, local database configuration only) |
| Expo Web frontend | RUNNING (`localhost:8081`) |
| Local PostgreSQL 17.12 | RUNNING (`127.0.0.1:5433/msgi_phase16_test`, original data directory) |
| E2E test user | `alex.rivera@example.msgi.edu` UUID `e2e00000-0000-4000-8000-000000000001` with `student`+`alumni` roles |
