# MSGI One — Supabase SSL & Live Database Connectivity Report

**Date:** 2026-11-26  
**Backend Directory:** `services/api`  
**Scope:** Supabase CA certificate installation, strict SSL/TLS configuration for `asyncpg`, `ES256` JWKS staging validation, automated tests, and live non-mutating `SELECT 1` verification.

---

## 1. Certificate Validation & Location (Phase 1)

- **Source Attachment:** `prod-ca-2021.crt`
- **Target Path:** `services/api/certs/prod-ca-2021.crt` (excluded from Git via `.gitignore`)
- **PEM & X.509 Validation:**
  - `PEM_valid`: `True` (`-----BEGIN CERTIFICATE-----` / `-----END CERTIFICATE-----` verified)
  - `subject`: `countryName=US`, `stateOrProvinceName=Delware`, `localityName=New Castle`, `organizationName=Supabase Inc`, `commonName=Supabase Root 2021 CA`
  - `issuer`: `organizationName=Supabase Inc`, `commonName=Supabase Root 2021 CA`
  - `notBefore`: `Apr 28 10:56:53 2021 GMT`
  - `notAfter`: `Apr 26 10:56:53 2031 GMT`
  - `cert_store_stats`: `{'x509': 1, 'crl': 0, 'x509_ca': 1}`

---

## 2. Files Created or Modified

| File | Change |
| :--- | :--- |
| `services/api/certs/prod-ca-2021.crt` | Installed verified Supabase Root 2021 CA certificate (unmodified from attachment). |
| [.gitignore](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/.gitignore) | Added `*.crt` and `services/api/certs/` to exclude certificates from version control. |
| [config.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/core/config.py) | Added `DATABASE_SSL_CA_FILE: Optional[str] = None`; updated `validate_production_database_settings` so `ES256`/`RS256` validates `SUPABASE_URL` for JWKS without requiring `SUPABASE_JWT_SECRET` override. |
| [session.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/db/session.py) | Added `resolve_ca_cert_path()` (CWD-independent) and updated `build_async_connect_args()` to load `ssl.create_default_context(cafile=...)` with `check_hostname=True`, `verify_mode=ssl.CERT_REQUIRED`, `statement_cache_size=0`, and explicit errors for missing/invalid CA files. |
| [test_security_hardening.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/tests/test_security_hardening.py) | Added tests for `ES256` staging config, CA cert loading, missing/invalid CA error handling, and CWD-independent CA path resolution. |
| [test_ai_stage5.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/tests/test_ai_stage5.py) | Isolated `test_ai_runs_observability_requires_admin_role` from live staging DB via `get_optional_db` override. |

---

## 3. Live Supabase Connection & SSL Verification (Phase 5)

Executed from `services/api` with `.env` loaded (no secrets printed, no migrations or writes executed):

- `ca_file_exists`: `True`
- `SSL_enabled`: `True`
- `SSL_check_hostname`: `True`
- `SSL_verify_mode_CERT_REQUIRED`: `True`
- `statement_cache_size`: `0`
- `SELECT_1_result`: `1`
- `LIVE_SUPABASE_CONNECTION`: **`SUCCEEDED`**

---

## 4. Automated Test & Lint Results (Phase 4)

| Check | Command | Exit Code | Result |
| :--- | :--- | :---: | :--- |
| **Security & Persistence Tests** | `python -m pytest tests/test_security_hardening.py tests/test_persistence_integration.py -v` | `0` | **9 passed in 2.72s** |
| **Full Backend Suite** | `python -m pytest tests/ -q` | `0` | **118 passed in 3.33s** |
| **Ruff Undefined-Name Check** | `python -m ruff check src/ --select F821` | `0` | **0 errors** |
| **Ruff Style Check (`session.py`, `config.py`)** | `python -m ruff check src/db/session.py src/core/config.py` | `1` | 16 style/typing notices (`UP035`, `UP045`, `UP006`, `I001`, `F401`, `BLE001`) |

---

## 5. Remaining Blockers / Next Steps

- **Database Schema Migrations:** Live `SELECT 1` succeeded, and no migrations were run per instructions. Before serving live application queries against staging Supabase, the 4 SQL migrations in `supabase/migrations/` (`20261118000001`–`20261121000001`) must be applied to the staging database.
- **Ruff Style Cleanup:** `ruff check src/` still reports style/typing notices across the codebase (0 `F821` undefined-name errors).
