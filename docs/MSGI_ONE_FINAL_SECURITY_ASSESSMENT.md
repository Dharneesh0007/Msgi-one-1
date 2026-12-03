# MSGI One — Final Security & Data-Integrity Assessment

**Assessment Date**: 2026-11-29  
**Scope**: Authentication, Authorization, Supabase/PostgreSQL RLS & Integrity, AI Safety, and Application Security Controls  
**Note**: This assessment documents what was directly verified in code, hosted read-only queries, and automated tests. It does not claim full OWASP ASVS/Top 10 certification without external penetration testing.

---

## 1. Authentication & Authorization (`PASS`)

- **JWT Verification & Identity Mapping ([dependencies.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/core/dependencies.py))**:
  - `get_current_user()` extracts the `Bearer <token>` header, verifies signature/audience (`authenticated`) via `verify_jwt_token()`, derives `user.id` exclusively from `claims["sub"]` and `roles` from `app_metadata.roles` (never trusting request body `user_id` or `role`), and rejects deactivated accounts (`is_active is False` → `403`).
  - `require_role(allowed_roles)` enforces server-side RBAC (`403 Forbidden`).
- **Role Self-Assignment & Privilege Escalation Prevention**:
  - `auth.py` (`/dev-register`) and `20261128000003_auto_provision_profiles_on_signup.sql` (`handle_new_auth_user()`) strictly forbid `admin` self-assignment; base role is `student`, and `alumni`/`faculty`/`recruiter` requests create `verification_requests` requiring admin approval.
- **IDOR & Horizontal Privilege Escalation**:
  - Verified by `test_security_hardening.py`, `test_security_rls_and_performance.py`, `test_hitl_postgres_verification.py`, and `test_mentorship_agent_regression.py` (unauthenticated/unauthorized requests rejected with `401`/`403`).
- **Logout Semantics ([AuthContext.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/context/AuthContext.tsx))**:
  - `signOut()` invokes `supabase.auth.signOut({ scope: 'local' })` and clears `session`, `authUser`, and `user` in `finally` even if network/remote logout fails.

---

## 2. Supabase & PostgreSQL Security (`PASS`)

- **Hosted RLS Audit (`MSGI-One-Staging`, Read-Only)**:
  - **41 / 41** `public` tables have `rowsecurity = true` (`tables without RLS: []`).
  - **55** total `public` RLS policies audited; **0** permissive non-`service_role` write policies (`WITH CHECK (true)` / `USING (true)` on `INSERT`/`UPDATE`/`DELETE`).
- **`SECURITY DEFINER` Functions**:
  - `public.handle_new_auth_user`: `proconfig = ['search_path=public, pg_temp']`
  - `public.is_admin`: `proconfig = ['search_path=public']`
- **Relational Integrity & `pgvector`**:
  - Foreign keys, unique constraints (`public.users.email`, composite `(user_id, role_id)` in `user_roles`, unique event/community memberships), and `pgvector` HNSW index (`20261128000002_pgvector_hnsw_index.sql`) verified.
- **Secret-Leak Scan**:
  - `0` occurrences of `SUPABASE_SERVICE_ROLE_KEY`, `sb_secret_`, `GEMINI_API_KEY`, or `LOCAL_PG_PASSWORD` in `apps/mobile/src/`.

---

## 3. AI Security & Reliability (`PASS`)

- **Supervisor Guardrails & Prompt Injection Defense**: `supervisor_node` classifies intent and rejects unsafe/policy-violating prompts (`status == "rejected"`) prior to domain agent execution.
- **HITL Approval Gate**: Consequential mutations (`send_mentor_request`, `apply_job`, `register_event`) pause in `status == "interrupted"` with `pending_approval` persisted in PostgreSQL checkpoints and `public.approval_requests` (`.with_for_update()` row locking + 409 expiry guard + owner-only decision check).
- **Idempotency & No Duplicate Actions**: Verified in `test_hitl_postgres_verification.py` and `test_langgraph_postgres_checkpoint.py` (`decide_approval` idempotency + single `stage_approval_request` after restart).
- **No Unsafe Fallback**: Production-like settings reject `AI_PROVIDER != 'gemini'` (`config.py`), and `AIProviderError` propagates honestly (`test_04_error_handling_and_no_fallback`).

---

## 4. Application Security Controls & Honest Gaps

| Control | Status | Notes |
| :--- | :---: | :--- |
| **CORS** | **PASS** | Configured via `BACKEND_CORS_ORIGINS` (`config.py`) |
| **Production Env Guards** | **PASS** | `Settings.validate_production_database_settings()` blocks SQLite, `USE_IN_MEMORY_FALLBACK=true`, default HS256 secret, and non-Gemini `AI_PROVIDER` in `staging`/`production` |
| **Error Leakage** | **PASS** | Global `HTTPException` handler and LangGraph catch blocks log `type(exc).__name__` and return sanitized envelopes |
| **API Rate Limiting** | **PARTIAL / DEBT** | No in-app FastAPI rate limiter (`slowapi`/Redis); relies on Supabase Auth rate limits and edge/reverse-proxy rate limiting in staging/production |
| **File Upload / Storage** | **NOT TESTED** | No direct `UploadFile` endpoints in FastAPI; avatar URLs are metadata strings |
| **DEBUG Flag** | **ADVISORY** | `Settings.DEBUG` defaults to `True`; staging/production deployments must set `DEBUG=false` |
