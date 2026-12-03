# MSGI One — Hosted Staging Acceptance & Controlled Execution Report

**Execution Date**: 2026-11-28  
**Hosted Target**: `MSGI-One-Staging` (`https://mwoteosgwhkbcuwrccii.supabase.co`, `aws-1-ap-southeast-1.pooler.supabase.com:5432`)  
**Staging Acceptance Decision**: **CONDITIONAL / BLOCKED ON SUPABASE AUTH EMAIL RATE LIMIT (`429`)** — All 3 hosted migrations succeeded and hosted DB/readiness/AI are verified; live hosted signup via browser was blocked by Supabase Free-tier `over_email_send_rate_limit`.

---

## 1. Final Migration Safety Review & Execution Evidence

### Pre-Execution Hosted Schema Check
- `alumni_profiles.embedding`: `USER-DEFINED` (`udt_name='vector'`, `pgvector` active)
- `phase16_tables`: `[]` (none pre-existing)
- `hnsw_index`: `[]`
- `handle_new_auth_user`: existed without `verification_requests` staging or `SET search_path`

### Security Fix Applied Before Execution
- `supabase/migrations/20261128000003_auto_provision_profiles_on_signup.sql`: Added `SET search_path = public, pg_temp` to `SECURITY DEFINER` function `public.handle_new_auth_user()` to prevent search-path hijacking.

### Sequential Execution Results on `MSGI-One-Staging`

| Order | Migration | Result | Post-Execution Verification |
|---|---|---|---|
| 1 | `20261128000001_phase16_seed_ledger.sql` | **PASS** | Created `phase16_operation_runs`, `phase16_seed_ledger`, `phase16_auth_compensation_queue`, state-transition triggers, and default-deny RLS (`PUBLIC`, `anon`, `authenticated` revoked). |
| 2 | `20261128000002_pgvector_hnsw_index.sql` | **PASS** | Created `idx_alumni_profiles_embedding_hnsw` (`USING hnsw (embedding vector_cosine_ops)`). |
| 3 | `20261128000003_auto_provision_profiles_on_signup.sql` | **PASS** | Upgraded `public.handle_new_auth_user()` with `verification_requests` staging and `proconfig: ['search_path=public, pg_temp']`. |

No Phase 16 data seeding was executed during this migration task.

---

## 2. Actual Hosted Supabase Registration Acceptance

- **Browser Flow Executed**: Playwright Chrome navigated to `http://localhost:8081/(auth)/register` (with Metro restarted using `apps/mobile/.env` pointing to `https://mwoteosgwhkbcuwrccii.supabase.co`), filled synthetic registration form (`msgi.staging.accept.1795886942@gmail.com`), and clicked **Create Account**.
- **Hosted Supabase Response**: `POST https://mwoteosgwhkbcuwrccii.supabase.co/auth/v1/signup` returned **HTTP `429`** (`{"code":"over_email_send_rate_limit","message":"email rate limit exceeded"}`) from Supabase Free-tier built-in SMTP (re-verified at `2026-11-28T22:59+05:30`).
- **Classification**: **BLOCKED** (Supabase Free-tier built-in SMTP hourly email rate limit on `MSGI-One-Staging`).
- **Synthetic Cleanup**: Because Supabase rejected the signup with `429` before user creation, zero synthetic users were created in hosted `auth.users` or `public.users`.
- **Local Provisioning Verification**: **PASS** (`services/api/tests/test_registration_provisioning.py` verified all roles, duplicate email `409`, invalid email/weak password `422`, `admin` self-assignment prevention, `/auth/bootstrap`, onboarding, and login persistence against local PostgreSQL).

---

## 3. Integration, AI & Regression Verification

| Check | Scope | Result | Evidence |
|---|---|---|---|
| **Backend `/health` & `/api/v1/ready`** | Hosted `MSGI-One-Staging` | **PASS** | `/health` → `200` (`environment="staging"`); `/api/v1/ready` → `200` (`database_status="connected"`, `ai_orchestrator_status="ready"`, `persistent_db=true`). |
| **Live Gemini + LangGraph** | `gemini-3.1-flash-lite` | **PASS** | `status='completed'`, `live_connectivity_verified=True`, `total_tokens=263`, `estimated_cost_usd=5.81e-05` (`gemini-3.8-flash` returned `503 UNAVAILABLE`). |
| **Backend Regression Suite** | Local PG + SQLite | **PASS** | **145 passed** (`PYTEST_EXIT:0`, `--ignore=tests/test_live_gemini_acceptance.py`). |
| **Ruff Core Checks** | `services/api/src/` | **PASS** | `F401,F821,E9` → `All checks passed!` (`RUFF_EXIT:0`). |
| **Frontend TypeScript & ESLint** | `apps/mobile` | **PASS** | `npx tsc --noEmit` (`TSC_EXIT:0`), `npm run lint` (`LINT_EXIT:0`). |
| **Hosted Browser Signup Lifecycle** | `MSGI-One-Staging` | **BLOCKED** | Blocked by Supabase Auth `429 over_email_send_rate_limit`. |

---

## 4. Remaining Blockers & Next Action to Complete Hosted Signup Acceptance

1. **Supabase Auth Email Rate Limit (`429 over_email_send_rate_limit`)**: Wait for the hourly limit to reset, configure custom SMTP in Supabase Auth (`MSGI-One-Staging`), or temporarily disable email confirmation in Supabase Auth settings, then re-run `hosted_registration_acceptance.py` to complete the live hosted signup → onboarding → login → reload → logout → cleanup cycle.
2. **Gemini Primary Model Availability**: `gemini-3.8-flash` continues to return `503 UNAVAILABLE`; `services/api/.env` uses verified `gemini-3.1-flash-lite`.
