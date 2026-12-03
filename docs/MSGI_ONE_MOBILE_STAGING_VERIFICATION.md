# MSGI One — Mobile Staging Verification Report

**Date:** 2026-11-28  
**Scope:** Mobile staging `.env` (`apps/mobile/.env`), FastAPI backend (`:8000` in `staging` mode connected to live Supabase PostgreSQL), Expo Web (`:8081`), and browser E2E authentication verification.

---

## 1. Configuration & Fixes Applied

- **Stale Pooled Connection Fix ([session.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/db/session.py)):** Added `pool_pre_ping=True, pool_recycle=300` to `create_async_engine(...)` after observing `database_status: "unavailable (InterfaceError)"` on an idle overnight `asyncpg` connection.
- **`apps/mobile/.env`:** Configured with `EXPO_PUBLIC_SUPABASE_URL`, `EXPO_PUBLIC_SUPABASE_ANON_KEY` (`sb_publishable_...`), and `EXPO_PUBLIC_API_URL=http://localhost:8000`.
- **Auth & Redirect Fixes ([index.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/app/(tabs)/index.tsx), [login.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/app/(auth)/login.tsx), [register.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/app/(auth)/register.tsx)):** Guarded dashboard API fetches behind `isAuthenticated`, hid synthetic demo login buttons when Supabase Auth is configured, and added signup confirmation feedback.
- **3 Live Integration `500` Bugs Fixed:**
  1. **[learning.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/routers/learning.py):** Fixed `LearningRepository.list_by_skill_and_difficulty(target_skill=skill, ...)` parameter name and mapped `LearningResourceItem` fields (`resource_id`, `target_skill`, `rating`) to match the `LearningResource` ORM model.
  2. **[community_repository.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/repositories/community_repository.py) & [communities.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/routers/communities.py):** Added `query` search support to `list_discoverable(...)` and aligned `CommunityItem` mapping with `Community` ORM columns (`is_private`, `creator_id`, `created_at`).
  3. **[tools.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/ai/tools.py) & [approvals.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/ai/approvals.py):** Fixed `create_mentor_request_tool` to construct `MentorRequestCreate` with `mentor_id` and `career_goal` instead of disallowed `mentor_user_id`.

---

## 2. Live Verification Results

| Check | Result | Verified Output |
| :--- | :---: | :--- |
| **Expo Web Bundle (`http://localhost:8081`)** | **PASS (`HTTP 200`)** | `env: load .env`, `Web Bundled ...` |
| **Backend Health (`http://localhost:8000/api/v1/health`)** | **PASS (`HTTP 200`)** | `environment: staging` |
| **Live DB Readiness (`http://localhost:8000/api/v1/ready`)** | **PASS (`HTTP 200`)** | `database_status: connected` (verified after `pool_pre_ping=True` fix) |
| **Unauthenticated Route Protection** | **PASS (`HTTP 401`)** | Backend logs confirm `/api/v1/users/me`, `/mentors`, `/events`, `/global/locations`, `/learning/resources`, `/notifications`, `/communities` all return `401 Unauthorized` without a valid JWT. |
| **Dev Login Disabled in Staging** | **PASS (`HTTP 403`)** | `/api/v1/auth/dev-login` returns `403 DEV_AUTH_DISABLED`. |
| **Live Supabase Auth + Onboarding (`kalyaanasundar@gmail.com`)** | **PASS (`HTTP 200`)** | User created in Supabase `auth.users` & `public.users`; `POST /api/v1/users/me/onboard`, `GET /api/v1/users/me`, `/mentors`, `/events`, `/alumni`, `/notifications`, `/global/locations`, `/learning/me`, `/ai/chat` returned `200 OK`. |
| **Backend Tests & AI Evaluation** | **PASS** | `pytest tests/ -q`: `118 passed`; `python -m src.ai.evaluation`: `15/15 Passed (100.0%)`. |
