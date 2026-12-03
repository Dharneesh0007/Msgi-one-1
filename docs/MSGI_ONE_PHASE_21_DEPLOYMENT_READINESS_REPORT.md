# MSGI One — Phase 21 Deployment & Production Readiness Report

## 1. Environment Separation & Configuration Safety
- **Backend (`services/api/src/core/config.py`)**: Enforces `USE_IN_MEMORY_FALLBACK=False`, `postgresql+asyncpg://` `DATABASE_URL`, non-placeholder credentials, and non-default JWT/JWKS verification in `staging` and `production`.
- **Database SSL (`services/api/src/db/session.py`)**: Enforces `ssl.CERT_REQUIRED` + `check_hostname = True` using `certs/prod-ca-2021.crt` for remote PostgreSQL hosts, while permitting loopback `127.0.0.1`/`localhost` for local PostgreSQL testing.
- **Mobile (`apps/mobile/eas.json`)**: Separate `development`, `preview`, `staging`, and `production` (`app-bundle`) profiles.

## 2. Health, Observability & Migration Readiness
- **Health Endpoint**: `GET /health` (`services/api/src/main.py`) returns `HealthResponseEnvelope`.
- **AI Provider Status**: `GET /api/v1/ai/provider-status` reports non-secret provider readiness (`live_llm_active`, `gemini_key_configured`, `model_name`).
- **Database Migrations**: All 7 SQL migrations (`supabase/migrations/20261118000001` through `20261128000001`) applied and verified cleanly on genuine PostgreSQL 17.12 (`41` public tables). Staging remains untouched for writes (`20261128000001_phase16_seed_ledger.sql` not yet applied to `mwoteosgwhkbcuwrccii`).

## 3. Operational Readiness
- **Backup & Restore**: Controlled via Supabase PITR/snapshots and Phase 16 ledger-backed rollback (`scripts/rollback_phase16_staging.py`).
- **Pending Production Gates**:
  1. User configuration of `GEMINI_API_KEY` in production/staging `.env`.
  2. Explicit user approval before applying `20261128000001_phase16_seed_ledger.sql` or deploying to production.
