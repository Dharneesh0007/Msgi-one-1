# MSGI One — Final Consolidated Remediation, Staging Acceptance & Risk Closure Report

**Report Date**: 2026-11-28  
**Project**: MSGI One — Intelligent Alumni Ecosystem  
**Final Decision**: **CONDITIONALLY READY FOR STAGING** *(Not production-ready; hosted Supabase browser signup is externally **BLOCKED** by `429 over_email_send_rate_limit`, Linux/Docker CI is **NOT TESTED** locally due to missing Docker/WSL and no configured GitHub remote, and real PostgreSQL `PostgresSaver` integration is **NOT TESTED** locally due to Windows WDAC blocking `_psycopg`.)*

---

## 1. Executive Summary

All locally executable engineering, security, AI mentorship regression, LangGraph checkpoint pool implementation, and end-to-end verification tasks have been completed within authorized boundaries. No production deployment, staging deployment, EAS cloud build, new hosted migration, Phase 16 seeding, or unauthorized hosted write was performed.

---

## 2. Linux CI & Docker Verification (`NOT TESTED` Locally / `PASS` Static & Startup Checks)

### Inspected & Updated Files
- [Dockerfile](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/Dockerfile): `python:3.12-slim`, `WORKDIR /app`, installs `build-essential` and `libpq-dev`, copies `pyproject.toml` and `src/`, installs `.` with `"uuid-utils>=0.12.0,<1.0"` and runs `pip check`, exposes `8000`, starts `uvicorn src.main:app --host 0.0.0.0 --port 8000`.
- [ci-verify.yml](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/.github/workflows/ci-verify.yml): Configures `pgvector/pgvector:pg16` service container (port `5433`), applies `supabase/migrations/*.sql` to `msgi_phase16_test` using an ephemeral CI-only password, installs `.[dev]` + `"uuid-utils>=0.12.0,<1.0"`, runs `pip check`, `ruff check`, `pytest` (including real `PostgresSaver` integration tests in [test_langgraph_postgres_checkpoint.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/tests/test_langgraph_postgres_checkpoint.py)), builds `msgi-one-api:ci`, and verifies `from src.main import app; from src.ai.graph import _normalize_postgres_checkpoint_url` inside the container, plus Node 22 frontend `tsc`, `lint`, `expo-doctor`, and `expo export --platform web`.

### Verification Status
- **Docker / WSL on Local Windows Host**: **NOT TESTED** (`Docker: NOT_INSTALLED`, `wsl: Windows Subsystem for Linux is not installed`).
- **GitHub Actions Remote Execution**: **NOT TESTED** (`git remote -v` returned empty; `gh workflow list` returned `no git remotes found`; pushing code without explicit authorization is prohibited).
- **Local FastAPI Startup Without Env Vars**: **PASS** (`DOCKER_STARTUP_OK: MSGI One API`, exit code `0`).

### Exact Instructions to Run Linux/Docker CI
1. Add the authorized GitHub remote and push the branch (keeping `.env` and `.env.local_pg` gitignored).
2. Run **MSGI One — Linux & Docker CI Verification** (`gh workflow run ci-verify.yml` or via GitHub Actions UI).
3. Or on any Linux/macOS Docker host:
   ```bash
   cd services/api
   docker build -t msgi-one-api:ci .
   docker run --rm msgi-one-api:ci python -c "from src.main import app; print('DOCKER_STARTUP_OK:', app.title)"
   ```

---

## 3. Real PostgreSQL LangGraph Checkpoint Verification

- **Architecture & Lifecycle ([graph.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/ai/graph.py), [main.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/main.py), [pyproject.toml](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/pyproject.toml))**:
  - Replaced `PostgresSaver.from_conn_string(...)` (which returned an unentered `@contextmanager`) with `_normalize_postgres_checkpoint_url()` (`postgresql+asyncpg://` / `postgres://` → `postgresql://`) and `psycopg_pool.ConnectionPool` (`min_size=1`, `max_size=LANGGRAPH_CHECKPOINT_POOL_MAX` default `10`, `autocommit=True`, `prepare_threshold=0`, `row_factory=dict_row`) passed to `PostgresSaver(pool)` with `saver.setup()`.
  - Wired `close_checkpointer_pool()` into FastAPI `lifespan` shutdown (`main.py`) and `atexit`.
- **Integration Tests ([test_langgraph_postgres_checkpoint.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/tests/test_langgraph_postgres_checkpoint.py))**:
  - `test_real_postgres_checkpoint_persistence_recovery_and_concurrency`: **NOT TESTED** locally (`SKIPPED` on Windows because WDAC blocks `_psycopg` and `libpq` is absent; tests single-instance HITL persistence, simulated restart recovery with zero duplicate `stage_approval_request` actions, and 4-thread concurrent `ThreadPoolExecutor` execution against real PostgreSQL in Linux CI).
  - `test_sqlite_checkpoint_mode_persists_across_graph_rebuild`: **PASS** locally.
- **Required Multi-Worker / Multi-Replica Production Configuration**:
  ```env
  LANGGRAPH_CHECKPOINT_MODE=postgres
  LANGGRAPH_CHECKPOINT_DB_URL=postgresql://<user>:<password>@<host>:<port>/<db>
  LANGGRAPH_CHECKPOINT_POOL_MAX=10
  ```

---

## 4. Supabase Hosted Registration Acceptance (`BLOCKED`)

- **Status**: **BLOCKED (`429 over_email_send_rate_limit`)** — Supabase Free-tier built-in SMTP hourly limit rejected `/auth/v1/signup` prior to user creation.
- **Database State**: `0` synthetic users exist in hosted `auth.users` or `public.users`.
- **Hosted RLS & `SECURITY DEFINER` Audit**: **PASS** — **41/41** `public` tables have RLS enabled, **55** policies, **0** permissive write policies for non-`service_role`, and pinned `search_path` on `handle_new_auth_user` (`public, pg_temp`) and `is_admin` (`public`).
- **Required Dashboard Action**: Configure **Custom SMTP** in Supabase Dashboard (`MSGI-One-Staging` → **Project Settings** → **Authentication** → **SMTP Settings**) while keeping **Confirm email** enabled, then execute the single authorized synthetic registration/cleanup test.

---

## 5. NPM Security Risk Reassessment (`19` Findings: `0` Critical, `1` High, `18` Moderate)

- **Patched in This Run**: Added `"decode-uri-component": ">=0.5.1"` override in [package.json](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/package.json), upgrading `0.2.2` → `0.5.1` and eliminating both `decode-uri-component` High advisories (`GHSA-vcc3-ghjq-m6fr`, `GHSA-qr28-fpjm-wq7f`) while keeping `query-string@7.1.3` required by `expo-router@4.0.x`.
- **Remaining High (1 — `ACCEPTED RISK`)**:
  - `image-size` (`1.2.1` installed; vulnerable `0.6.3 - 2.0.2`, `GHSA-5p2g-fcmc-qvqq`, `GHSA-w3rx-r6r6-pgpr`) at `node_modules/metro/node_modules/image-size`. **Build-time only** (reads local static assets during Metro bundling; never shipped in runtime bundle or exposed to untrusted uploads; `>=2.0.3` breaks Metro 0.81 `getImageSize`).
- **Remaining Moderate (18 — `ACCEPTED RISK`)**:
  - `glob@10.5.0` (`GHSA-3g3m-2fjr-6pw4`) & `minimatch@9.0.9` (`GHSA-g3hv-75wg-m249`) in `@expo/cli`, `@expo/config`, `@expo/config-plugins`, `@expo/metro-config`, `@expo/prebuild-config`, `expo`, `expo-constants`, `expo-asset`, `expo-linking`, `expo-router`, `cacache`, `sucrase`.
  - `uuid@8.3.2` & `xcode/node_modules/uuid@7.0.3` (`GHSA-w5hq-g745-h8pq`) in `@expo/bunyan`, `@expo/rudder-sdk-node`, `xcode`.
  - All 18 Moderate findings are **build/CLI-time only** and require major upgrades (Expo SDK 58 / `glob@14` / `minimatch@11` / `uuid@11+`).

---

## 6. Final Integrated Regression Results

| Check | Command / Scope | Result | Exit Code |
| :--- | :--- | :--- | :--- |
| **Backend Pytest (excl. Live Gemini)** | `python -m pytest tests/ -q --ignore=tests/test_live_gemini_acceptance.py -rs` | **PASS — 156 passed, 1 skipped** (`_psycopg` WDAC on Windows), 1 warning, `5.92s` | `0` |
| **Mentorship Agent Regression** | `tests/test_mentorship_agent_regression.py` (included in above) | **PASS — 10 passed** (all 9 mentorship cases + `PostgresSaver` pool tests) | `0` |
| **Live Gemini Acceptance** | `LIVE_GEMINI_ACCEPTANCE=1 AI_PROVIDER=gemini GEMINI_MODEL=gemini-3.1-flash-lite python -m pytest tests/test_live_gemini_acceptance.py -v -s` | **PASS — 4 passed** in `34.15s` | `0` |
| **Ruff Static Check** | `ruff check src/ --select F401,F821,E9` | **PASS — All checks passed** | `0` |
| **Frontend TypeScript & ESLint** | `npx tsc --noEmit` & `npm run lint` | **PASS** | `0` |
| **Expo Doctor & Web Export** | `npx expo-doctor` & `npx expo export --platform web` | **PASS — 18/18 checks; 691 modules, 1.33 MB** | `0` |
| **Playwright Browser E2E** | `python -m pytest tests/e2e/test_browser_e2e_playwright.py -v` | **PASS — 2 passed** in `25.27s` | `0` |
| **Frontend Secret Scan** | Pattern scan across `apps/mobile/src/` | **PASS — 0 hits** | `0` |
| **Hosted RLS & Policy Audit** | Read-only `MSGI-One-Staging` query | **PASS — 41/41 RLS, 55 policies, 0 permissive writes** | `0` |
| **NPM Audit** | `npm audit --omit=dev` | **ACCEPTED RISK — 19 (0 Critical, 1 High, 18 Moderate)** | `1` |
| **Real PostgreSQL Checkpoint Test** | `test_real_postgres_checkpoint_persistence_recovery_and_concurrency` | **NOT TESTED** locally (`SKIPPED` due to Windows WDAC `_psycopg` block) | `—` |
| **Hosted Browser Signup** | Supabase `/auth/v1/signup` | **BLOCKED (`429 over_email_send_rate_limit`)** | `—` |
| **Linux / Docker CI** | `ci-verify.yml` / `docker build` | **NOT TESTED** (no Docker/WSL locally; no git remote configured) | `—` |

---

## 7. Final Decision

**CONDITIONALLY READY FOR STAGING** *(Not production-ready).*  
Full staging acceptance requires:
1. Configuring Custom SMTP on `MSGI-One-Staging` and passing the 1-user hosted registration/cleanup test.
2. Running [ci-verify.yml](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/.github/workflows/ci-verify.yml) on an `ubuntu-latest` runner to execute the Docker build and real PostgreSQL `PostgresSaver` integration test (`test_real_postgres_checkpoint_persistence_recovery_and_concurrency`).
