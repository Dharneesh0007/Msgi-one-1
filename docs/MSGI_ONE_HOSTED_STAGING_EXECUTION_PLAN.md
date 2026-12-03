# MSGI One — Hosted Staging Migration Execution & Recovery Plan

**Target Project**: `MSGI-One-Staging` (`https://mwoteosgwhkbcuwrccii.supabase.co`)  
**Database Pooler Host**: `aws-1-ap-southeast-1.pooler.supabase.com:5432`  
**Status**: **PREFLIGHT VERIFIED (READ-ONLY)** — Awaiting explicit user approval before executing any DDL or Auth writes.

---

## 1. Read-Only Hosted Preflight Evidence (Verified)
- `HOSTED_CONNECTED: True`
- `pgvector_installed: True` (`vector` extension active)
- `on_auth_user_created_trigger: on_auth_user_created` (active on `auth.users`)
- `public_tables_count: 38` (all Phases 1–4 domain & identity tables present; `phase16_operation_runs` and `phase16_seed_ledger` not yet created)

---

## 2. Pending Migrations (Ordered Execution)

| Order | Migration File | Purpose & Compatibility | Rollback / Recovery |
|---|---|---|---|
| **1** | `supabase/migrations/20261128000001_phase16_seed_ledger.sql` | Creates `phase16_operation_runs`, `phase16_seed_ledger`, indexes, and default-deny RLS (`PUBLIC`, `anon`, `authenticated` revoked). Uses `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS`. Zero impact on existing tables/data. | `DROP TABLE IF EXISTS public.phase16_seed_ledger; DROP TABLE IF EXISTS public.phase16_operation_runs;` |
| **2** | `supabase/migrations/20261128000002_pgvector_hnsw_index.sql` | Creates `idx_alumni_profiles_embedding_hnsw` (`USING hnsw (embedding vector_cosine_ops)`), guarded by `IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')`. Hosted preflight confirmed `pgvector_installed: True`. | `DROP INDEX IF EXISTS public.idx_alumni_profiles_embedding_hnsw;` |
| **3** | `supabase/migrations/20261128000003_auto_provision_profiles_on_signup.sql` | Updates `public.handle_new_auth_user()` (`CREATE OR REPLACE FUNCTION`) so Supabase Auth signups automatically stage `public.verification_requests` for `alumni`/`faculty`/`recruiter` alongside `public.users`, default `'student'` role, and `user_preferences`. Does not modify existing rows. | Restore original `handle_new_auth_user()` definition from `20261118000001_initial_identity_schema.sql`. |

---

## 3. Execution & Verification Steps (Upon Explicit Approval)
1. **Backup**: Trigger a Supabase Dashboard manual backup / snapshot of `MSGI-One-Staging` before applying DDL.
2. **Apply Sequentially**: Execute migrations `20261128000001`, `20261128000002`, `20261128000003` inside explicit transactions; stop immediately on any error.
3. **Post-Migration Verification**:
   - Confirm `phase16_operation_runs` and `phase16_seed_ledger` exist with RLS enabled.
   - Confirm `idx_alumni_profiles_embedding_hnsw` exists on `public.alumni_profiles`.
   - Confirm `handle_new_auth_user()` includes `verification_requests` staging.
4. **Hosted Auth Acceptance (Upon Approval)**:
   - Register 1 synthetic test user via hosted Supabase Auth (`POST /auth/v1/signup`), verify `public.users` + `public.user_roles` + `public.user_preferences` auto-provisioning, complete onboarding, test login/logout/session persistence, and clean up the synthetic test user afterward.
