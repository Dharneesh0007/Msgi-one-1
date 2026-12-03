# MSGI One — Local Security & Test Report

**Report Date**: 2026-11-29  

---

## 1. Automated Test Results

| Suite | Command | Passed | Failed | Skipped | Exit Code |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Backend Pytest (excl. Live Gemini)** | `python -m pytest tests/ -q --ignore=tests/test_live_gemini_acceptance.py -rs` | **160** | **0** | **0** | `0` |
| **PostgreSQL Checkpoint Suite** | `tests/test_langgraph_postgres_checkpoint.py` (included above, real PG `17.12`) | **5** | **0** | **0** | `0` |
| **Mentorship Regression Suite** | `tests/test_mentorship_agent_regression.py` (included above) | **10** | **0** | **0** | `0` |
| **Live Gemini Acceptance** | `LIVE_GEMINI_ACCEPTANCE=1 AI_PROVIDER=gemini GEMINI_MODEL=gemini-3.1-flash-lite python -m pytest tests/test_live_gemini_acceptance.py -v -s` | **4** | **0** | **0** | `0` |
| **Ruff Static Check** | `ruff check src/ --select F401,F821,E9` | **All checks passed** | **0** | **0** | `0` |
| **Frontend TypeScript & ESLint** | `npx tsc --noEmit` & `npm run lint` | **PASS** | **0** | **0** | `0` |
| **Expo Doctor & Web Export** | `npx expo-doctor` & `npx expo export --platform web` | **18/18; 691 modules** | **0** | **0** | `0` |
| **Playwright Browser E2E** | `python -m pytest tests/e2e/test_browser_e2e_playwright.py -v` | **2** | **0** | **0** | `0` |

---

## 2. Security & Dependency Checks

- **Frontend Secret Scan (`apps/mobile/src/`)**: `0` hits for `SUPABASE_SERVICE_ROLE_KEY`, `sb_secret_`, `GEMINI_API_KEY`, `LOCAL_PG_PASSWORD`.
- **RBAC, IDOR & Role Escalation**: Verified via `test_security_hardening.py`, `test_security_rls_and_performance.py`, `test_registration_provisioning.py`, and `test_hitl_postgres_verification.py`.
- **Hosted RLS (Read-Only)**: `41/41` public tables enabled, `55` policies, `0` permissive write policies.
- **NPM Audit (`--omit=dev` & full)**: `19` vulnerabilities (`0` Critical, `1` High build-time `metro/image-size`, `18` Moderate build/CLI-time; `decode-uri-component` patched via `>=0.5.1`).
