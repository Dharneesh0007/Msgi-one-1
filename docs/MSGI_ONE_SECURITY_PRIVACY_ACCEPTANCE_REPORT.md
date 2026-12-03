# MSGI One — Security & Privacy Acceptance Report

| Criterion | Status | Evidence |
|---|---|---|
| PostgreSQL RLS & `anon` / Cross-User Isolation | **LOCALLY VERIFIED ONLY** | Latest local PostgreSQL 17.12 tests passed, including actual database role contexts and cross-user isolation; hosted Supabase policies were not rechecked. |
| RBAC & Cross-User IDOR Protection | **VERIFIED** | `test_all_12_modules_postgres_e2e.py` (`403` for student on `/admin/summary`), `test_hitl_postgres_verification.py` (`403` cross-user approval) |
| AI Prompt Injection & RAG Isolation | **VERIFIED** | `sanitize_untrusted_text()`, `user_roles` filtering (`test_gemini_provider_unit.py`), `15/15` AI safety evals |
| Production AI & DB Config Guards | **VERIFIED** | `Settings` rejects `USE_IN_MEMORY_FALLBACK=True` and `AI_PROVIDER=deterministic` in `staging`/`production` |
| Secret Hygiene (Frontend, Logs, Docs) | **VERIFIED** | Zero secrets in `apps/mobile/src/`, `eas.json`, or `docs/` |
| Hosted `pgvector` & GoTrue JWKS Rotation | **NOT VERIFIED** | Requires hosted Supabase validation |

## Current Local Security Re-verification (2026-11-28)
- **AI workflow status fallback ownership — VERIFIED**: the in-memory route checks run ownership or administrator role. Owner, cross-user `403`, and administrator tests pass.
- **PostgreSQL AI repository authorization — VERIFIED**: the PostgreSQL workflow repository now checks the actual `AuthenticatedUser.roles` field. Regression tests cover owner access, non-owner administrator access, and denial for a non-admin non-owner.
- **PostgreSQL RLS and isolation — VERIFIED LOCALLY ONLY**: restored the existing local PostgreSQL 17.12 cluster without reinitializing data; the five previously blocked PostgreSQL/RLS tests passed individually and the full backend suite passed 144 tests with 4 live-Gemini skips (exit code 0). This does not constitute hosted Supabase verification.
- **API error handling hardening — VERIFIED**: unexpected AI graph failures report failure instead of success-shaped fallback; JWT provider/internal exception details are not returned to clients; pgvector database errors are no longer masked as extension absence; malformed evidence JSON raises explicitly. Focused regression tests are included in the passing backend suite.
- **Concurrent test caveat**: a browser run overlapping PostgreSQL module-test cleanup observed an FK violation when cleanup removed the synthetic E2E identity during a request. The sequential browser E2E rerun passed; run database-mutating browser and backend suites sequentially.
- **Residual external risks — OPEN**: hosted Supabase Auth/JWKS rotation, hosted RLS/pgvector/Realtime, and hosted migration lifecycle have not been tested or changed. No hosted credentials or data were accessed.
