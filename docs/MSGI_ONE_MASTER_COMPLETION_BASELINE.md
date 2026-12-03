# MSGI One — Master Completion Baseline Assessment

**Date:** 2026-11-28  
**Environment:** `staging` (`mwoteosgwhkbcuwrccii`, strict TLS via `prod-ca-2021.crt`)  
**Assessment Mode:** Strictly read-only inspection and safe offline/unit verification. Zero migrations applied, zero live writes, zero Auth mutations.

---

## 1. Actual Repository Structure

- **`apps/mobile/`**: Expo SDK 52 + Expo Router + React Native (`0.76.5`) + TypeScript (`src/app/(auth)/*`, `src/app/(tabs)/*`, `src/context/AuthContext.tsx`, `src/hooks/useRealtimeNotifications.ts`, `src/lib/{api,supabase}.ts`).
- **`services/api/`**: Python 3.12 FastAPI modular monolith (`src/core/`, `src/db/models/`, `src/repositories/`, `src/routers/`, `src/services/`, `src/schemas/`, `src/ai/`, `tests/`).
- **`supabase/migrations/`**: 6 applied migrations (`20261118000001`–`20261127000002`) + 1 unapplied migration ([20261128000001_phase16_seed_ledger.sql](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/supabase/migrations/20261128000001_phase16_seed_ledger.sql)).
- **`packages/contracts/`**: Shared TypeScript domain contract types.
- **`scripts/`**: Staging verification, Phase 16 catalog/seeder/rollback (`phase16_catalog.py`, `seed_phase16_staging.py`, `rollback_phase16_staging.py`).
- **`tests/unit/`**: Root unit + Phase 16 safety/SQLite test suite (`test_phase16_seed_safety.py`, `test_health.py`, etc.).

---

## 2. Database Schema, Auth & RLS Baseline

- **PostgreSQL Tables:** `38` public tables, `38` PKs, `48` positional FKs (`43` CASCADE, `4` SET NULL, `1` RESTRICT), `66` PK/UNIQUE constraints.
- **RLS & Grants:** `38/38` tables have RLS enabled and active policies (`0` `anon` privileges).
- **Live Staging Data:** Only `4/38` tables currently hold rows (`roles: 5`, `users: 1`, `user_roles: 1`, `user_preferences: 1`). All domain tables have `0` rows.
- **Auth:** Supabase Auth (`ES256` JWKS) active; `dev-login` returns `403 DEV_AUTH_DISABLED` in `staging`; `SUPABASE_SERVICE_ROLE_KEY` is configured in `services/api/.env` and read-only Auth inspection confirmed `1` Auth user (`0` `@example.msgi.edu` accounts).

---

## 3. Existing 12-Module Implementation & Persistence Status

All **13** FastAPI routers (`admin`, `ai`, `alumni`, `auth`, `communities`, `events`, `extended`, `global_connect`, `jobs`, `learning`, `mentors`, `notifications`, `users`) now wire `db` to **13** SQLAlchemy 2.0 Async repositories in `services/api/src/repositories/` when `db is not None` (`staging` sets `USE_IN_MEMORY_FALLBACK=False`). Legacy `services/*` in-memory stores remain only for `db=None` unit tests.

| # | Module | Backend Router + Repo | Staging Data | E2E Live Status |
| :-: | :--- | :--- | :---: | :--- |
| 1 | Alumni Network | `alumni.py` -> `AlumniRepository` | `0` rows | Ready (unseeded) |
| 2 | Global Alumni Connect | `global_connect.py` -> `GlobalRepository` | `0` rows | Ready (unseeded) |
| 3 | CareerBridge | `jobs.py` -> `JobsRepository` | `0` rows | Ready (unseeded) |
| 4 | MentorMatch | `mentors.py` -> `MentorRepository` | `0` rows | Ready (unseeded) |
| 5 | AI Command Centre | `ai.py` -> `AIRepository` + `graph.py` | `0` rows | Deterministic only (`GEMINI_API_KEY` unset) |
| 6 | Events & Reunions | `events.py` -> `EventsRepository` | `0` rows | Ready (unseeded) |
| 7 | Collaboration Hub | `extended.py` -> `ExtendedRepository` | `0` rows | Ready (unseeded) |
| 8 | Startup Ecosystem | `extended.py` -> `ExtendedRepository` | `0` rows | Ready (unseeded) |
| 9 | Learning Academy | `learning.py` -> `LearningRepository` | `0` rows | Ready (unseeded) |
| 10 | Communities | `communities.py` -> `CommunityRepository` | `0` rows | Ready (unseeded) |
| 11 | Giving & Social Impact | `extended.py` -> `ExtendedRepository` | `0` rows | Volunteering ready; payments out of scope |
| 12 | Institutional Admin | `admin.py` -> `AdminRepository` | `1` user | Ready |

---

## 4. Existing AI, LangGraph, Gemini & RAG Status

- **Gemini Provider ([provider.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/ai/provider.py)):** Implements `google-genai` SDK (`gemini-2.5-flash`) structured JSON classification, **but** `AI_PROVIDER=deterministic` and `GEMINI_API_KEY` is **not** set in `services/api/.env` (`HAS_GEMINI_API_KEY: False`). Needs retry/backoff, timeout, quota/rate-limit handling, and token/cost persistence.
- **LangGraph ([graph.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/ai/graph.py) & `src/ai/agents/`):** Has `supervisor`, `alumni`, `career`, `events`, `learning`, `mentorship` nodes + HITL `interrupted` state. **Weakness:** `ai/tools.py` still calls in-memory services/CSVs during sync LangGraph node execution instead of async PostgreSQL repositories.
- **RAG ([rag.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/ai/rag.py)):** Role-filtered `InstitutionalRAGPipeline` exists, **but** uses in-memory keyword scoring rather than persisted embeddings/DB retrieval.

---

## 5. Baseline Test Results (Observed)

| Check | Command | Exit | Result |
| :--- | :--- | :---: | :--- |
| **Root Unit + Phase 16 Tests** | `python -m pytest tests\unit\ -q` | `0` | **68 passed in 1.81s** |
| **Backend Pytest Suite** | `python -m pytest tests/ -q` | `0` | **118 passed in 3.29s** |
| **AI Evaluation Suite** | `python -m src.ai.evaluation` | `0` | **15/15 Passed (100.0%)** (deterministic) |
| **Ruff Check** | `python -m ruff check src/ --select F821,E9` | `0` | **All checks passed!** |
| **Seeder Read-Only Preflight** | `python scripts\seed_phase16_staging.py` | `0` | `writes_executed: 0`, `ledger_tables_present: false`, `auth_inspection: {total_auth_users: 1, conflicting_unowned_auth: []}` |
| **Rollback Read-Only Preflight** | `python scripts\rollback_phase16_staging.py` | `0` | `writes_executed: 0`, `ledger_table_present: false` |
| **Mobile (`tsc`, `eslint`, `expo-doctor`)** | `npm run typecheck`, `npm run lint`, `npx expo-doctor` | `0` | **0 TS errors, 0 ESLint errors/warnings, 18/18 Expo Doctor** (verified in prior turn; re-running in `task-1385`) |

---

## 6. Key Gaps, Phase Dependencies & Sequential Execution Plan

1. **Phase 16 Closure (Current Gate):**
   - **Blocker 1:** No isolated disposable PostgreSQL instance is available locally to test `20261128000001_phase16_seed_ledger.sql` DDL/triggers/RLS before staging.
   - **Blocker 2:** Explicit owner approval is required before applying `20261128000001_phase16_seed_ledger.sql` or executing `seed_phase16_staging.py --confirm-staging-seed` against live staging.
2. **Phase 17 (Gemini & Agentic AI):** Depends on `GEMINI_API_KEY` (blocked externally until configured) + upgrading `ai/tools.py` to async DB-backed repositories, hardening retry/timeout/cost tracking in `provider.py`, and persisting RAG/observability.
3. **Phase 18 (All 12 Modules E2E):** Depends on Phase 16 staging seed data + Phase 17 AI tools.
4. **Phase 19 (Mobile UX & Role Switching):** Audit and complete role-specific workflows, multi-role switching, and error/empty/loading states.
5. **Phase 20 (Security & Performance):** Live 5-role RLS verification, API/AI security tests, and real latency measurement.
6. **Phase 21–22 (Deployment & Final Industrial Audit):** Production config, migration runbook, Android API 36+ / EAS readiness, and final reports.
