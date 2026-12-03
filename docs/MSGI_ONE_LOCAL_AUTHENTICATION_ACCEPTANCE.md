# MSGI One — Local Authentication Acceptance

**Report Date**: 2026-11-29  

---

## 1. Local Infrastructure Reality Check
- **Supabase CLI**: Not installed (`SUPABASE_CLI: NOT_INSTALLED`).
- **Docker / Mailpit**: Not installed (`DOCKER: NOT_INSTALLED`, `MAILPIT: NOT_INSTALLED`).
- **Local Supabase Ports (`54321`, `54324`, `1025`, `8025`)**: Not listening.
- **Implication**: Genuine local Supabase Auth + Mailpit email-capture verification is **BLOCKED** by missing Docker/Supabase CLI (system software installation is prohibited). We do not claim local dev-auth is genuine Supabase Auth.

---

## 2. What Was Implemented & Verified Locally
1. **Polished Registration & Login UX ([register.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/app/%28auth%29/register.tsx), [login.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/app/%28auth%29/login.tsx), [AuthContext.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/context/AuthContext.tsx))**:
   - Added **Full Name** input, **Show/Hide** password toggles, **Password Strength** guidance, **Confirm Password** validation, and **Resend Verification Email** (`supabase.auth.resend`) when email confirmation is required.
   - `signUp()` forwards `first_name` / `last_name` to both Supabase `user_metadata` and local `/api/v1/auth/dev-register`.
   - `signOut()` calls `supabase.auth.signOut({ scope: 'local' })` (or `clearDevSession()`) and clears `session`, `authUser`, and `user` in `finally`.
2. **Backend Provisioning & Guards ([auth.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/routers/auth.py))**:
   - `/api/v1/auth/dev-register` and `/api/v1/auth/dev-login` provision real rows in `public.users`, `user_roles`, `user_preferences`, and `verification_requests` in local `PostgreSQL 17.12` (`msgi_phase16_test`), issue signed HS256 JWTs verified by `get_current_user()`, prevent `admin` self-assignment, and return `409` on duplicate emails.
   - Verified by `test_registration_provisioning.py` and live browser demo on `http://localhost:8081`.
