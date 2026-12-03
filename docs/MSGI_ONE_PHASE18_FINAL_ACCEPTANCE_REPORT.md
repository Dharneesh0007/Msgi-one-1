# MSGI One — Complete Integration, Remediation & Final Acceptance Report

**Audit & Remediation Date**: 2026-11-28  
**Target Environment**: Local PostgreSQL (`127.0.0.1:5433/msgi_phase16_test`), FastAPI (`http://127.0.0.1:8000`), Expo Web (`http://localhost:8081`)  
**AI Provider Mode (Verification)**: `deterministic` (`services/api/.env` preserved on `gemini-3.8-flash`; live Gemini API calls excluded due to upstream quota/503-504 limits)

---

## 1. Verification Summary

| Suite / Check | Result | Exit Code | Scope & Evidence |
|---|---|---|---|
| **Backend Pytest Suite** | **144 passed** | `0` | `python -m pytest tests/ -q --ignore=tests/test_live_gemini_acceptance.py` (`5.92s`) |
| **Ruff Core Checks** | **All checks passed** | `0` | `ruff check src/ --select F401,F821,E9` (5 intentional `BLE001` boundary catches remain) |
| **Frontend TypeScript** | **0 errors** | `0` | `npx tsc --noEmit` in `apps/mobile` |
| **Frontend ESLint** | **0 errors** | `0` | `npm run lint` (`eslint .`) in `apps/mobile` |
| **Expo Doctor** | **18 / 18 passed** | `0` | `npx expo-doctor` in `apps/mobile` |
| **Expo Web Export** | **690 modules bundled** | `0` | `npx expo export --platform web` (`1.33 MB` web bundle) |
| **Phase 18 Live API & DB Audit** | **64 / 64 PASS** | `0` | All 12 modules, 5 roles + multi-role, RBAC, IDOR, SQLi, pagination |
| **Cross-Module Stateful Audit** | **5 / 5 PASS** | `0` | Alumni→MentorMatch→Accept→Student status, Projects join, Startups intro, Impact volunteer |
| **Playwright Browser E2E** | **2 passed (26.14s)** | `0` | `api_calls=30`, `unexpected_console_errors=0`, `supa_auth_statuses=[400]` |

---

## 2. Problems Discovered & Fixed in Source Code

1. **AI Command Centre HTTP 500 (`j.company_name`)** — `services/api/src/ai/capabilities.py` (line 135): `_exec_career_recommendation` accessed `j.company_name` instead of `j.company` on the `Job` ORM model. Fixed to `j.company`.
2. **PostgreSQL vs. SQLite UUID Guard** — `services/api/src/repositories/alumni_repository.py` and `services/api/src/repositories/user_repository.py`: Scoped non-UUID rejection to `bind.dialect.name == "postgresql"` so PostgreSQL returns HTTP 404 (not 500) on invalid UUIDs while SQLite unit tests (`u-student-1` in `test_persistence_integration.py`) continue to pass without `MissingGreenlet`.
3. **MentorMatch Hardcoded `"Verified Mentor"` Names** — `services/api/src/db/models/core.py`, `services/api/src/repositories/mentor_repository.py`, `services/api/src/routers/mentors.py`: Added `user` and `alumni_profile` relationships on `MentorProfile` and `student` relationship on `MentorRequest`, eager-loaded them via `selectinload`, and resolved real mentor/student names and companies (`Kenji Sato @ Rakuten Symphony`).
4. **Missing Frontend Modules (7, 8, 11) in UI** — `apps/mobile/src/types/business.ts`, `apps/mobile/src/app/(tabs)/index.tsx`: `api.ts` already exposed `listProjects`/`joinProject`, `listStartups`/`requestStartupIntro`, and `listImpactProgrammes`/`registerVolunteerInterest`, but no screen rendered them. Added `Projects`, `Startups`, and `Impact` tabs with live DB-backed actions to the Extended Services Hub in `(tabs)/index.tsx`.
5. **Alumni Network → MentorMatch Cross-Module Disconnect** — `apps/mobile/src/app/(tabs)/network.tsx`: Replaced static privacy notice text with an interactive **"Request Mentorship via MentorMatch"** button for `mentor_opt_in` alumni, resolving their `MentorProfile` and submitting `POST /api/v1/mentor-requests`.
6. **MentorMatch Request Tracking & Mentor Review Missing in UI** — `apps/mobile/src/app/(tabs)/index.tsx`: Added **My Mentorship Requests** section backed by `api.getMyMentorRequests()` and `api.updateMentorRequest()`, enabling students to track/cancel requests and mentors to **Accept** or **Decline** incoming requests.
7. **CareerBridge Recruiter Job Creation Missing in UI** — `apps/mobile/src/lib/api.ts`, `apps/mobile/src/app/(tabs)/opportunities.tsx`: Added `api.createJob()` and a role-gated **"+ Post Job"** modal for `recruiter` and `admin` roles.
8. **Local PostgreSQL Seed Completeness** — `seed_phase18.py`: Fixed non-hex UUIDs, updated user `ON CONFLICT` to sync `first_name`/`last_name`, and seeded all 10 domain tables including `projects` and `startups`.

---

## 3. Feature & Module Status Classification

| Feature / Module | Status | Evidence |
|---|---|---|
| 1. **Alumni Network** | **PASS** | Directory search, filters, 404 on invalid ID, privacy masking, MentorMatch handoff |
| 2. **Global Alumni Connect** | **PASS** | `GET /api/v1/global/locations`, `/chapters`, rendered on Home Dashboard |
| 3. **CareerBridge (Jobs & Internships)** | **PASS** | Job list, skill overlap, student apply (`201`), recruiter `+ Post Job` (`201`), student create rejected (`403`) |
| 4. **MentorMatch** | **PASS** | Real mentor names/companies, student request (`201`), mentor accept/decline (`200`), student status sync |
| 5. **AI Command Centre (Deterministic)** | **PASS** | `POST /api/v1/ai/chat` (`200`), LangGraph SqliteSaver checkpoints, HITL approval/rejection guards, admin `/ai/runs` (`403`/`200`) |
| 6. **Events & Reunions** | **PASS** | Event listing, registration persistence, capacity tracking |
| 7. **Collaboration Hub (Projects)** | **PASS** | Seeded DB projects, `Projects` UI tab, `joinProject` (`201`) + `is_member` persistence |
| 8. **Startup Ecosystem** | **PASS** | Seeded DB startups, `Startups` UI tab, `requestStartupIntro` (`201`) |
| 9. **Learning Academy** | **PASS** | Course catalog (`7` resources), enrollment, `+25%` progress persistence |
| 10. **Communities & Interest Groups** | **PASS** | Seeded communities (`3`), join/request access, `Groups` UI tab |
| 11. **Giving & Social Impact** | **PASS** | Seeded programmes (`2`), `Impact` UI tab, volunteer registration (`201`) |
| 12. **Institutional Connect & Admin** | **PASS** | `/admin/summary`, `/admin/audit-logs`, `/admin/verifications` (`403` non-admin, `200` admin) |
| **Auth, 5 Roles & Multi-Role** | **PASS** | Unauthenticated rejection (`401`), RBAC across all 5 roles, multi-role perspective switcher |
| **Hosted Live Gemini (`gemini-3.8-flash`)** | **BLOCKED** | Excluded in Phase 18; previously blocked by upstream quota/503-504 limits |
| **Hosted Supabase Staging Login / Migrations** | **BLOCKED** | Hosted writes/migrations/Auth mutations require explicit user approval; `20261128000001` & `20261128000002` prepared & rollback-safe |
| **Production Readiness** | **PARTIAL** | Local stack verified; production requires `PostgresSaver` for multi-replica LangGraph, `pgvector` on DB, and hosted staging verification |

---

## 4. Automatic User Registration & Identity Provisioning Fix

### Root Cause
1. `public.users.id` has `REFERENCES auth.users(id) ON DELETE CASCADE`, while `POST /api/v1/auth/dev-register` and `dev-login` only stored accounts in an in-memory dictionary (`_DEV_ACCOUNTS`) without provisioning `auth.users` or `public.users` in PostgreSQL — causing `users_id_fkey` foreign key failures on `GET /api/v1/users/me`.
2. `UserRepository.ensure_user()` only inserted into `public.users`, leaving `public.user_roles`, `public.user_preferences`, and `public.verification_requests` unpopulated when called outside the Supabase Auth trigger.
3. Frontend `AuthContext.signUp` and `register.tsx` did not distinguish between `"session established"` and `"email confirmation required (session=null)"`, and did not invoke `/api/v1/auth/bootstrap` immediately after signup.

### Implementation
- `services/api/src/repositories/user_repository.py`: Made `ensure_user()` idempotently provision `User`, default `'student'` `UserRole` (never trusting client-supplied `admin`), `UserPreference`, and pending `VerificationRequest` for `alumni`/`faculty`/`recruiter`.
- `services/api/src/routers/auth.py`: Made `dev-register` and `dev-login` async with `db` session injection, validating email & password (`min_length=8`), rejecting duplicate emails with `409 Conflict`, blocking `admin` self-assignment, and provisioning `auth.users` (PG) + `public.users` + roles + preferences + verification requests automatically.
- `services/api/src/routers/users.py`: Enforced allowed `requested_role` values in `complete_onboarding_route`.
- `supabase/migrations/20261128000003_auto_provision_profiles_on_signup.sql`: Extended `public.handle_new_auth_user()` trigger to automatically stage `public.verification_requests` on signup (applied to local PG; prepared for hosted staging).
- `apps/mobile/src/context/AuthContext.tsx` & `apps/mobile/src/app/(auth)/register.tsx`: `signUp` calls `/api/v1/auth/bootstrap` when a session is created and returns `{ sessionEstablished, emailConfirmationRequired }` so `register.tsx` handles email-confirmation-required states cleanly.

### Verification
- `services/api/tests/test_registration_provisioning.py`: Verified student, alumni, faculty, recruiter, admin self-assignment prevention, duplicate email (`409`), invalid email/weak password (`422`), `/auth/bootstrap`, onboarding, and `dev-login` persistence.
- Full backend suite: **145 passed** (`PYTEST_EXIT:0`), Ruff core checks: **All checks passed** (`RUFF_EXIT:0`), Frontend `tsc --noEmit` & `eslint .`: **0 errors**.

---

## 5. Live Gemini API Integration Fix

### Root Cause
1. The configured Gemini API key in `services/api/.env` is valid, and `google-genai` initializes cleanly, but `gemini-3.8-flash` (as well as `gemini-3.7-flash` and `gemini-3.6-flash`) returned `503 UNAVAILABLE` ("experiencing high demand") from Google's API, `gemini-3.5-flash` returned `429 RESOURCE_EXHAUSTED`, and `gemini-2.5-flash`/`gemini-2.0-flash` returned `404 NOT_FOUND`.
2. `models.list()` confirmed `models/gemini-3.1-flash-lite` is available and responds live.
3. In `services/api/src/ai/provider.py`, `synthesize_grounded_response` lacked bounded retry/backoff handling for transient `429`/`503`/timeout errors, and `_classify_sdk_exception` did not classify `401`/`403`/`API_KEY_INVALID` as non-retryable `AIProviderConfigError`.

### Implementation & Verification
- `services/api/src/ai/provider.py`: Added `gemini-3.1-flash-lite` pricing, `401`/`403` `AIProviderConfigError` classification, and bounded retry/backoff in `synthesize_grounded_response`.
- `services/api/.env`: Updated `GEMINI_MODEL=gemini-3.1-flash-lite` (replacing `gemini-3.8-flash` due to upstream `503 UNAVAILABLE`).
- **Live LangGraph + Gemini Verification**: `run_command_centre` with `AI_PROVIDER=gemini` and `GEMINI_MODEL=gemini-3.1-flash-lite` returned `status='completed'`, `live_connectivity_verified=True`, `total_tokens=263`, `estimated_cost_usd=5.81e-05`.
- **Playwright Browser E2E** against the live-Gemini backend: **2 passed in 28.13s** (`E2E_EXIT:0`, `api_calls=30`, `unexpected_console_errors=0`).
