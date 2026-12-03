# MSGI One — Linux CI & Docker Verification Report

**Report Date**: 2026-11-29  
**Workflow**: [.github/workflows/ci-verify.yml](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/.github/workflows/ci-verify.yml)  
**Dockerfile**: [services/api/Dockerfile](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/Dockerfile)

---

## 1. Execution Status Matrix

| Area | Status | Notes |
| :--- | :---: | :--- |
| **Workflow & Dockerfile Inspected** | **PASS** | Inspected build context, `pyproject.toml`, `uuid-utils>=0.12.0,<1.0`, `pip check`, PG16 service, `auth` bootstrap, and container startup |
| **Docker Build Tested** | **NOT TESTED** | Docker Engine is not installed on this Windows host (`Docker: NOT_INSTALLED`); installing Docker/WSL is prohibited |
| **Linux Execution Tested** | **NOT TESTED** | WSL is not installed (`wsl` unavailable) and `git remote -v` shows no configured GitHub remote (`gh workflow list`: `no git remotes found`); pushing code is prohibited |
| **PostgreSQL Integration Tested (Local)** | **PASS** | Executed against local `PostgreSQL 17.12` (`5 passed, 0 skipped`) using `PSYCOPG_IMPL=python` + `libpq.dll` |
| **PostgreSQL 16 CI Service Compatibility** | **PASS (Static + Bootstrap Fix)** | Fixed missing Supabase `auth` schema/roles bootstrap and added `ON_ERROR_STOP=1` in `ci-verify.yml` |
| **CI Result Actually Observed** | **NOT TESTED** | Remote GitHub Actions runner could not be invoked without pushing to a configured remote |

---

## 2. Inspected Configuration & Defect Fixed

1. **Dockerfile ([services/api/Dockerfile](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/Dockerfile))**:
   - Base image `python:3.12-slim` satisfies `requires-python = ">=3.12"`.
   - Installs `build-essential` and `libpq-dev`, copies `pyproject.toml` and `src/` before `pip install --no-cache-dir . "uuid-utils>=0.12.0,<1.0" && pip check`.
   - Starts `uvicorn src.main:app --host 0.0.0.0 --port 8000`.
2. **PG16 CI Bootstrap Defect Fixed ([ci-verify.yml](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/.github/workflows/ci-verify.yml))**:
   - `20261118000001_initial_identity_schema.sql` references `auth.users(id)`, and `20261127000001_least_privilege_grants_and_rls.sql` grants privileges to `anon`, `authenticated`, and `service_role` and calls `auth.uid()`.
   - Updated `ci-verify.yml` to pre-create those roles, `auth.users`, and `auth.uid()`, and enforce `psql -v ON_ERROR_STOP=1` against `pgvector/pgvector:pg16`.
3. **PostgreSQL 17.12 Local vs. PostgreSQL 16 CI Compatibility**:
   - All 9 SQL migrations and `PostgresSaver` (`langgraph-checkpoint-postgres 3.2.1`) use standard PostgreSQL SQL + `pgvector` HNSW indexes supported identically on PostgreSQL 16 and 17.

---

## 3. Manual Action Required to Execute Linux/Docker CI

1. Push the repository to your authorized GitHub remote (keeping `.env` and `.env.local_pg` gitignored).
2. In GitHub → **Actions** → **MSGI One — Linux & Docker CI Verification** → **Run workflow**.
