# MSGI One — Phase 15 Completion & Engineering Audit Report

**Date:** 2026-11-28  
**Project Root:** `c:\Users\kalyaanasundar.a\Downloads\Msgi-one-1-deploy-staging-hosted (1)\Msgi-one-1-deploy-staging-hosted`  
**Audit Standard:** Strictly evidence-based. No credentials printed, no destructive DB resets/truncates, no fabricated test results, no staging seed executed without approval.

---

## 1. Original Gaps Identified

1. **Unpersisted Routers:** `extended.py` (Projects, Startups, Impact Programmes) and `global_connect.py` (Global Locations, Chapters) had no PostgreSQL dependency or repository (`db_dep=False, repo=False`).
2. **In-Memory `/me` Aliases & Endpoints:** `learning.py` (`/learning/me`), `communities.py` (`/communities/me`), and `main.py` direct aliases (`/api/v1/me/learning`, `/api/v1/me/communities`, `/api/v1/me/notifications`) bypassed PostgreSQL and read in-memory stores.
3. **AI Command Centre Persistence:** `ai.py` (`/chat`, `/workflows`, `/workflows/{id}`, `/approvals/pending`, `/approvals/{id}/decision`) wrote only to `_AGENT_RUNS_STORE` / `_APPROVALS_STORE`, while `create_mentor_request_tool` in `ai/tools.py` failed `MentorRequestCreate` validation (`mentor_user_id` vs `mentor_id` + `career_goal`).
4. **Live `500` Integration Bugs:** `learning.py` (`skill` vs `target_skill` & `LearningResourceItem` field mismatch) and `communities.py` (`query` param missing on `CommunityRepository.list_discoverable` & `CommunityItem` field mismatch).
5. **Stale Root Test & Missing ESLint Tooling:** `tests/unit/test_health.py` asserted `"Phase 2"` instead of `"Phase 4"`, root `pytest` lacked `services/api` on `sys.path`, and `apps/mobile` lacked `eslint` / `eslint-config-expo` for `npm run lint`.

---

## 2. Files Changed & Created

### Created
- `services/api/src/repositories/extended_repository.py` — `ExtendedRepository` (Projects, Startups, Impact Programmes, batch user-name lookups, `404`/`409` checks, atomic counter increments).
- `services/api/src/repositories/global_repository.py` — `GlobalRepository` (consented `AlumniLocation` aggregation with `COUNT >= 3` privacy suppression, `AlumniChapter` listing).
- `services/api/src/repositories/ai_repository.py` — `AIRepository` (`AgentRun` persistence with status mapping `'awaiting_approval' -> 'interrupted'`, `ApprovalRequest` idempotency, IDOR `403` checks, and execution against `MentorRepository`, `JobsRepository`, `EventsRepository`).
- `tests/conftest.py` — Adds `services/api` to `sys.path` for root `pytest` runs.
- `apps/mobile/eslint.config.js` — ESLint 9 flat config using `eslint-config-expo/flat`.

### Modified
- `services/api/src/routers/extended.py` — Converted all 10 endpoints to `async def` with `get_optional_db` -> `ExtendedRepository` + `limit`/`offset` pagination.
- `services/api/src/routers/global_connect.py` — Converted `/locations` and `/chapters` to `async def` with `get_optional_db` -> `GlobalRepository`.
- `services/api/src/routers/learning.py` — Fixed `/resources` (`target_skill`, `LearningResourceItem` fields) and wired `/me` (`get_my_enrollments`) to `LearningRepository`.
- `services/api/src/repositories/community_repository.py` — Added `query` filter to `list_discoverable` and `list_user_memberships` join query.
- `services/api/src/routers/communities.py` — Fixed `CommunityItem` mapping and wired `/me` (`get_user_communities`) to `CommunityRepository`.
- `services/api/src/routers/ai.py` — Wired `/chat`, `/workflows`, `/workflows/{session_id}`, `/approvals/pending`, and `/approvals/{approval_id}/decision` to `AIRepository`.
- `services/api/src/main.py` — Converted `/api/v1/me/learning`, `/api/v1/me/communities`, `/api/v1/me/notifications` (and legacy double-prefix aliases) to `async def` delegating to canonical DB-backed router handlers.
- `services/api/src/ai/tools.py` & `services/api/src/ai/approvals.py` — Fixed `create_mentor_request_tool` to pass `mentor_id` and `career_goal`.
- `services/api/tests/test_ai_command_centre.py` — Updated 3 router envelope tests to `@pytest.mark.asyncio async def ... await ...(..., db=None)`.
- `tests/unit/test_health.py` — Updated stale `"Phase 2"` assertion to `"Phase 4"`.
- `apps/mobile/package.json` & `package-lock.json` — Installed `eslint` and `eslint-config-expo`.

**New Migrations:** None required (all 38 tables already exist in `supabase/migrations/20261118000001`–`20261127000002`).

---

## 3. Repository & Router Coverage

All **13** backend routers now use SQLAlchemy 2.0 Async repositories when `db` is active (`staging` / PostgreSQL):
- `admin.py` -> `AdminRepository`
- `ai.py` -> `AIRepository` + `AgentRun`
- `alumni.py` -> `AlumniRepository`
- `auth.py` -> `UserRepository` + Supabase JWT (`dev-login` returns `403 DEV_AUTH_DISABLED` in `staging`)
- `communities.py` -> `CommunityRepository`
- `events.py` -> `EventsRepository`
- `extended.py` -> `ExtendedRepository`
- `global_connect.py` -> `GlobalRepository`
- `jobs.py` -> `JobsRepository`
- `learning.py` -> `LearningRepository`
- `mentors.py` -> `MentorRepository`
- `notifications.py` -> `NotificationsRepository`
- `users.py` -> `UserRepository`

**API Aliases:**
- `/api/v1/me/learning`, `/api/v1/me/communities`, and `/api/v1/me/notifications` now invoke `get_my_enrollments`, `get_user_communities`, and `list_notifications` directly with `db`.
- Legacy double-prefix `/api/v1/api/v1/...` routes remain mounted with `include_in_schema=False` for frozen APK backward compatibility.

---

## 4. Twelve-Module Completion Matrix

| # | Module | Classification | Evidence |
| :-: | :--- | :--- | :--- |
| 1 | **Alumni Network** | Implemented and live verified (empty dataset) | `AlumniRepository` + `/api/v1/alumni` `200 OK` in live session; staging table has `0` seeded rows. |
| 2 | **Global Alumni Connect** | Implemented and live verified | `GlobalRepository` verified against live PostgreSQL (`AlumniChapter`, `min_count=3` privacy check). |
| 3 | **CareerBridge (Jobs)** | Implemented and live verified (empty dataset) | `JobsRepository` + RBAC/SQLite/Postgres tests pass; staging `jobs` has `0` rows. |
| 4 | **MentorMatch** | Implemented and live verified (empty dataset) | `MentorRepository` + `/api/v1/mentors` `200 OK`; `create_mentor_request_tool` fixed. |
| 5 | **AI Command Centre** | Implemented and live verified (deterministic) / Blocked (live Gemini) | `AIRepository` verified on live PostgreSQL (`AgentRun`, `ApprovalRequest`, `403` IDOR); `15/15` AI evals pass. Live Gemini blocked (`GEMINI_API_KEY` not configured). |
| 6 | **Events & Reunions** | Implemented and live verified (empty dataset) | `EventsRepository` + `/api/v1/events` `200 OK`; staging `events` has `0` rows. |
| 7 | **Collaboration & Innovation Hub** | Implemented and live verified | `ExtendedRepository` (`projects`, `project_members`, `409` duplicate check) verified on live PostgreSQL. |
| 8 | **Startup Ecosystem** | Implemented and live verified | `ExtendedRepository` (`startups`, `startup_connection_requests`) verified on live PostgreSQL. |
| 9 | **Learning Academy** | Implemented and live verified | `LearningRepository` + `/learning/resources` & `/learning/me` verified on live PostgreSQL. |
| 10 | **Communities & Interest Groups** | Implemented and live verified | `CommunityRepository` + `/communities` & `/communities/me` verified on live PostgreSQL. |
| 11 | **Giving & Social Impact** | Implemented and live verified (volunteering) / Not implemented (payments) | `ExtendedRepository` (`impact_programmes`, `volunteer_interests`) verified on live PostgreSQL; real payment gateway intentionally out of scope. |
| 12 | **Institutional Connect & Admin** | Implemented and live verified | `AdminRepository`, `GET /api/v1/ai/runs`, 38/38 RLS + `is_admin()` verified. |

---

## 5. Staging Seed Status & Security Posture

- **Staging DB Row Counts (Observed):** `4/38` tables populated (`roles: 5`, `users: 1`, `user_roles: 1`, `user_preferences: 1`). All domain tables currently have `0` rows.
- **Seed Scripts Ready (Not Executed):** `scripts/seed_staging_data.py` and `supabase/seed/00004_phase_4_synthetic_seed.sql` are present. Per policy, **staging seeding was NOT executed** and awaits your explicit approval.
- **Security Verified:**
  - `38/38` `public` tables have RLS enabled (`NO_RLS: []`) and active policies (`NO_POLICIES: []`).
  - `0` `anon` privileges.
  - `AIRepository.decide_approval` enforces owner-only access (`403` on cross-user IDOR).
  - Unauthenticated requests return `401`; `/api/v1/auth/dev-login` returns `403 DEV_AUTH_DISABLED`.

---

## 6. Test Commands & Actual Observed Outputs

| Check | Command | Exit Code | Result |
| :--- | :--- | :---: | :--- |
| **Backend Pytest Suite** | `python -m pytest tests/ -q` (in `services/api`) | `0` | **118 passed in 1.58s** |
| **Root Unit Test Suite** | `python -m pytest tests/unit/ -q` (at repo root) | `0` | **46 passed in 0.75s** |
| **AI Evaluation Suite** | `python -m src.ai.evaluation` (in `services/api`) | `0` | **15/15 Passed (100.0%)** |
| **Ruff (Undefined/Syntax + Modified Files)** | `python -m ruff check src/ --select F821,E9` & modified files `--select F401,F821,E9` | `0` | **All checks passed!** |
| **Live PostgreSQL Repo E2E** | `ExtendedRepository`, `GlobalRepository`, `AIRepository` (rolled-back tx) | `0` | **`LIVE_POSTGRES_E2E_REPO_VERIFICATION: ALL_PASSED`** |
| **Mobile TypeScript** | `npm run typecheck` (`tsc --noEmit`) | `0` | **0 errors** |
| **Expo Doctor** | `npx expo-doctor` | `0` | **18/18 checks passed** |
| **Mobile ESLint** | `npm run lint` (`eslint .`) | `1` | **26 problems (17 errors, 9 warnings)** — pre-existing issues in `scripts/generate-assets.js` (`Buffer`/`__dirname` node globals), `opportunities.tsx`, `useRealtimeNotifications.ts`, and unused imports. |

---

## 7. Remaining Blockers

1. **Staging Data Seeding (Blocked by missing approval):** Domain tables in staging are empty (`0` rows) pending your approval to run the synthetic staging seed.
2. **Live Gemini Provider (Blocked by missing credentials):** `GEMINI_API_KEY` is not set in `services/api/.env` (`AI_PROVIDER=deterministic`).
3. **Mobile ESLint Errors (Pre-existing):** `npm run lint` now executes ESLint instead of failing on a missing binary, reporting 17 pre-existing lint errors in `apps/mobile/scripts/generate-assets.js`, `opportunities.tsx`, and `useRealtimeNotifications.ts`.
