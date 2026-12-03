# MSGI One — Complete Signup, Login & Synthetic Demo Accounts Fix

**Date:** 2026-12-02  
**Status:** Verified (Backend + Live Supabase Auth + PostgreSQL + Mobile TypeScript; Interactive Chrome DevTools UI check blocked by missing `DevToolsActivePort`)  
**Frozen Android APK:** `a95a7169-d48b-4730-bcfd-921500e4b8fae` (Untouched)

---

## 1. Root Cause of `Failed to fetch`

1. **Missing `apps/mobile/.env`:** Expo reads `EXPO_PUBLIC_*` variables from `apps/mobile/.env`, not the repository root `.env`. Because `apps/mobile/.env` did not exist, `EXPO_PUBLIC_SUPABASE_URL` and `EXPO_PUBLIC_SUPABASE_ANON_KEY` were `undefined`, causing `isSupabaseConfigured` in `apps/mobile/src/lib/supabase.ts` to evaluate to `false` (`https://synthetic-project.supabase.co`).
2. **Fallback to Unstarted Local Backend:** With `isSupabaseConfigured === false`, `AuthContext.tsx` routed `signIn` and `signUp` to `http://localhost:8000/api/v1/auth/dev-login` and `/api/v1/auth/dev-register`. Because the FastAPI backend was not running on port `8000`, browser `fetch()` threw `TypeError: Failed to fetch`.
3. **Root `.env` Misconfiguration:**
   - Root `.env` defined `SUPABASE_URL` and `SUPABASE_ANON_KEY` (`sb_publishable_...`) but omitted `EXPO_PUBLIC_SUPABASE_URL` and `EXPO_PUBLIC_SUPABASE_ANON_KEY`.
   - Root `.env` set `EXPO_PUBLIC_API_URL=http://10.0.2.2:8000/api/v1` (Android emulator loopback + `/api/v1` suffix, whereas `apps/mobile/src/lib/api.ts` already prefixes `/api/v1`).
4. **Backend Config & SSL CA Certificate:**
   - `services/api/src/core/config.py` only checked `.env` in `services/api/`, missing the repository root `../../.env`.
   - `services/api/certs/prod-ca-2021.crt` (gitignored) was absent in the fresh clone, causing `asyncpg` SSL initialization to fail on startup when `DATABASE_URL` pointed to Supabase PostgreSQL.
5. **Demo Account Role Drift & Credential Mismatch:**
   - In the development Supabase project (`jndvnbvpwxhfmqgmqxfm`), `alex.rivera@example.msgi.edu` had `roles: ['admin']` in `auth.users.raw_app_meta_data` and `public.user_roles` instead of `['student']`.
   - `login.tsx` previously hid demo buttons whenever `isSupabaseConfigured` was `true` and filled in a static string (`msgi-demo-2026`) that failed against Supabase Auth (`400 invalid_credentials`).

---

## 2. Source Files Inspected & Modified

### Inspected
- `apps/mobile/src/lib/supabase.ts`
- `apps/mobile/src/lib/api.ts`
- `apps/mobile/src/context/AuthContext.tsx`
- `apps/mobile/src/app/(auth)/login.tsx`, `register.tsx`, `forgot-password.tsx`, `complete-profile.tsx`, `verification-pending.tsx`
- `apps/mobile/src/app/_layout.tsx`
- `services/api/src/core/config.py`, `security.py`, `dependencies.py`
- `services/api/src/db/session.py`, `models/user.py`
- `services/api/src/repositories/user_repository.py`
- `services/api/src/routers/auth.py`, `users.py`, `admin.py`
- `services/api/src/main.py`
- `supabase/migrations/20261128000003_auto_provision_profiles_on_signup.sql`

### Modified / Created
- `apps/mobile/.env` (created, gitignored): Configured `EXPO_PUBLIC_SUPABASE_URL`, `EXPO_PUBLIC_SUPABASE_ANON_KEY`, `EXPO_PUBLIC_API_URL=http://localhost:8000`, `EXPO_PUBLIC_ENABLE_DEMO_AUTH=true`.
- `.env` (gitignored): Fixed `EXPO_PUBLIC_API_URL=http://localhost:8000` and added `ENABLE_DEMO_AUTH=true`.
- `.env.example` & `apps/mobile/.env.example`: Documented `EXPO_PUBLIC_ENABLE_DEMO_AUTH=false`.
- `apps/mobile/src/lib/supabase.ts`: Added `EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY` fallback and `isDemoAuthEnabled` (strictly disabled when `NODE_ENV === 'production'` or `!__DEV__`).
- `apps/mobile/src/context/AuthContext.tsx`: Added `signInWithDemo(role)`, `formatAuthError()` (replacing raw `Failed to fetch` with actionable guidance), `email_not_confirmed` guidance, and duplicate-email anti-enumeration handling (`identities.length === 0`).
- `apps/mobile/src/app/(auth)/login.tsx`: Connected `Student (Alex)`, `Alumni (Kenji)`, and `Admin (Sarah)` to `signInWithDemo('student' | 'alumni' | 'admin')` without hardcoded passwords, gated by `isDemoAuthEnabled`.
- `apps/mobile/src/app/(auth)/register.tsx`: Added email format validation on Step 1.
- `services/api/src/core/config.py`: Loaded `(".env", "../../.env")`, added `ENABLE_DEMO_AUTH: bool = False`, and enforced `ENABLE_DEMO_AUTH == False` in `staging`/`production`.
- `services/api/src/routers/auth.py`: Added `POST /api/v1/auth/demo-login` gated by `ENVIRONMENT == "development"`, `DEBUG == True`, `ENABLE_DEMO_AUTH == True`, per-IP sliding-window rate limiting (`30 req / 60s`), and audit logging; issues genuine Supabase sessions via Admin `generate_link` + `verify` (`ES256` JWT + refresh token).
- `services/api/certs/prod-ca-2021.crt` (gitignored): Installed official Supabase Root CA certificate for strict `CERT_REQUIRED` + `check_hostname=True` PostgreSQL SSL verification.
- `scripts/provision_demo_accounts.py`: Idempotent development-only provisioner syncing the 3 synthetic `@example.msgi.edu` accounts in Supabase Auth and `public.users` / `public.user_roles`.
- `services/api/tests/test_demo_and_supabase_auth.py`: Unit/security tests for `demo-login` gating, production isolation, role validation, and rate limiting.

---

## 3. Signup, Login, Demo & RBAC Behavior

- **Create Account (`register.tsx` -> `AuthContext.signUp`):** Calls `supabase.auth.signUp()` with `requested_role` (`student`, `alumni`, `faculty`, or `recruiter`; never `admin`), `first_name`, and `last_name`. Because `EMAIL_AUTOCONFIRM` is `False` on the Supabase project, `signUp` returns `emailConfirmationRequired: true` and displays the confirmation notice + Resend Verification flow. On confirmation, `handle_new_auth_user()` trigger and `POST /api/v1/auth/bootstrap` ensure `public.users`, `public.user_roles` (`student`), `public.user_preferences`, and pending `verification_requests` (for non-student roles).
- **Real Login (`login.tsx` -> `AuthContext.signIn`):** Calls `supabase.auth.signInWithPassword()`, stores the session via `ExpoSecureStoreAdapter` (`localStorage` on web, `SecureStore` on native), and fetches `GET /api/v1/users/me`.
- **Quick Synthetic Demo Accounts:** Visible only when `isDemoAuthEnabled` is `true` (non-production + `EXPO_PUBLIC_ENABLE_DEMO_AUTH=true`). Clicking a button calls `POST /api/v1/auth/demo-login` with `{ role }`, receives a real Supabase `ES256` session, and applies it via `supabase.auth.setSession()`.
- **Role Authorization:** FastAPI `verify_jwt_token()` verifies `ES256` JWTs against Supabase JWKS (`https://jndvnbvpwxhfmqgmqxfm.supabase.co/auth/v1/.well-known/jwks.json`). `Alex Rivera` resolves to `student` (`403` on `/api/v1/admin/summary`), `Kenji Sato` resolves to `['student', 'alumni']` (`403` on `/api/v1/admin/summary`), and `Sarah Jenkins` resolves to `['student', 'admin']` (`200` on `/api/v1/admin/summary`).

---

## 4. Test Evidence

1. **Mobile TypeScript Check:**
   - Command: `Set-Location apps/mobile; npx tsc --noEmit`
   - Result: **Exit code 0 (0 errors)**
2. **Backend Unit & Security Regression Suite:**
   - Command: `Set-Location services/api; .\.venv\Scripts\python.exe -m pytest tests/test_health.py tests/test_roles.py tests/test_security.py tests/test_registration_provisioning.py tests/test_security_hardening.py tests/test_demo_and_supabase_auth.py -q`
   - Result: **24 passed, 1 skipped in 2.64s**
3. **Live E2E Verification (`http://localhost:8000` + Live Supabase Auth + Live PostgreSQL):**
   - CORS preflight (`Origin: http://localhost:8081` -> `/api/v1/auth/demo-login`): `200`, `Access-Control-Allow-Origin: http://localhost:8081`
   - Demo Student (`alex.rivera@example.msgi.edu`): `roles=['student']`, `/api/v1/admin/summary -> 403`
   - Demo Alumni (`kenji.sato@example.msgi.edu`): `roles=['student', 'alumni']`, `/api/v1/admin/summary -> 403`
   - Demo Admin (`sarah.jenkins@example.msgi.edu`): `roles=['student', 'admin']`, `/api/v1/admin/summary -> 200`
   - New Account Signup -> Unconfirmed Login Blocked (`400 email_not_confirmed`) -> Confirm -> Real Login (`ES256` JWT) -> `/api/v1/auth/bootstrap` (`roles=['student']`) -> Invalid Password Rejected (`400 invalid_credentials`) -> Non-Admin RBAC (`/api/v1/admin/summary -> 403`) -> Temporary Test User Cleaned Up: **ALL E2E AUTH CHECKS PASSED**

---

## 5. Outstanding Blockers & Frozen APK Status

- **Interactive Browser DevTools UI Check:** Automated Chrome DevTools inspection on `http://localhost:8081` is **UNVERIFIED** in this session because Chrome remote debugging was not active (`DevToolsActivePort` ENOENT). Both `http://localhost:8081` (Expo Web) and `http://localhost:8000` (FastAPI) are running for immediate manual browser verification.
- **Frozen Android APK:** `a95a7169-d48b-4730-bcfd-921500e4b8fae` and existing `/api/v1` contracts were not modified.
