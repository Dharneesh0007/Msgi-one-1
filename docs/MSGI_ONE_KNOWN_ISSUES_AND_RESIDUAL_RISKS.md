# MSGI One — Known Issues and Residual Risks

## 1. Remaining External / User-Authorized Gates
1. **Live Gemini Acceptance**: `gemini-3.8-flash` returned upstream `503 UNAVAILABLE` / `504 DEADLINE_EXCEEDED`; `gemini-3.6-flash` passed `test_01`, `test_02` (`task-1898`), and `test_04`, but hit `Gemini quota exhausted` (`RESOURCE_EXHAUSTED`) during `task-1916`, leaving live `test_03` HITL unverified against Google's live endpoint.
2. **Hosted `pgvector` Verification**: `retrieve_pgvector_alumni()` and `supabase/migrations/20261128000002_pgvector_hnsw_index.sql` (`HNSW` cosine index on `alumni_profiles.embedding vector(1536)`) cannot execute on Windows EnterpriseDB PostgreSQL 17.12 because `pgvector` is not bundled; hosted Supabase PostgreSQL verification is required.
3. **Staging Migration & Lifecycle**: `20261128000001_phase16_seed_ledger.sql` and `20261128000002_pgvector_hnsw_index.sql` have not been applied to `MSGI-One-Staging` (`mwoteosgwhkbcuwrccii`); staging remains untouched (`writes_executed: 0`).
4. **Hosted GoTrue Auth Verification**: Local `auth.users` test double does not verify hosted Supabase GoTrue HTTP Admin APIs or ES256/RS256 JWKS rotation.

## 2. Architectural & Operational Limitations
1. **Single-Node SQLite LangGraph Checkpointer**: `get_default_checkpointer()` (`services/api/src/ai/graph.py`) persists LangGraph checkpoints durably across process restarts via `SqliteSaver` (`checkpoints.sqlite`), which is suitable for single-node deployments; multi-replica horizontal scaling requires installing `langgraph-checkpoint-postgres` (`PostgresSaver`).
2. **Deprecation Warning**: `services/api` emits a non-blocking Starlette deprecation warning for `HTTP_422_UNPROCESSABLE_ENTITY` during FastAPI validation error handling.

## 3. Resolved Since Initial Audit
- **HITL Concurrency, Expiry & Partial-Failure Safety**: Added `.with_for_update()` row locking and HTTP `409` `APPROVAL_EXPIRED` enforcement in `AIRepository.decide_approval()` (`services/api/src/repositories/ai_repository.py`), fixed `approval_requests.id` UUID generation in `services/api/src/ai/approvals.py:62`, and fixed `MentorProfile` attribute names in `services/api/src/ai/capabilities.py`.
- **16 Specialist Capabilities & Production AI Guard**: Implemented in `services/api/src/ai/capabilities.py` and `services/api/src/core/config.py`.

## 4. Current Workspace Re-verification (2026-11-28)
- **Local PostgreSQL — VERIFIED LOCALLY**: The existing PostgreSQL 17.12 `data_local` cluster was started with its installed binaries after confirming port 5433 had no listener and the recorded PID was stale. WAL recovery completed, and the original `msgi_phase16_test` database remained present. No data directory was deleted or reinitialized.
- **Database/RLS suite — VERIFIED LOCALLY**: All five previously connection-blocked tests passed individually. The complete backend suite then passed **144 tests, 4 skipped, exit code 0**; the four skips are live Gemini tests.
- **AI repository role authorization — FIXED AND VERIFIED**: `AIRepository.get_run_by_session` checks `"admin" in user.roles`, matching `AuthenticatedUser`. Owner, admin, and unauthorized non-owner behavior have regression coverage.
- **AI workflow status authorization — VERIFIED**: The in-memory `/ai/workflows/{session_id}` status fallback checks run ownership or administrator role. Owner, cross-user denial, and admin route tests pass.
- **Ruff — FAILED WITH LEGACY DEBT**: Latest full run exits 1 with 1,249 diagnostics. F401, F821, E9, F811, and F841 have been cleared. The largest remaining groups are UP006 (412), UP045 (347), UP017 (232), B008 (134), and UP035 (95). Five BLE001 diagnostics remain at intentional defensive error boundaries for sanitized authentication failures and explicit AI/checkpointer failure handling; these paths log or return fail-closed errors rather than suppressing failures. Legacy style groups were not mass-auto-fixed.
- **Browser and runtime — VERIFIED LOCALLY**: API health and readiness returned 200, Expo Web returned 200, and Playwright passed **2 tests in 23.18s** with 30 browser-origin API calls, no unexpected console errors, and 4 expected local Realtime 403s. A concurrent browser/backend run previously produced an FK violation when backend cleanup deleted the synthetic browser identity during a request; the sequential rerun after backend completion passed. Do not run these DB-mutating suites concurrently.
- **No hosted changes**: No hosted authentication, migration, seed, or deployment action was performed. No hosted database writes occurred. Live Gemini was not retried due to previously reported quota/provider failures.
- **Production readiness — NOT ESTABLISHED**: Hosted Supabase Auth, hosted RLS/pgvector/Realtime, authorized migration lifecycle, production deployment, and live Gemini acceptance remain unverified; repository-wide Ruff also remains nonzero.
