# MSGI One — Local Pitch Readiness Report

**Report Date**: 2026-11-29  
**Overall Verdict**: **CONDITIONALLY LOCAL PITCH READY**  
*(Backend FastAPI + PostgreSQL 17.12 + LangGraph PostgreSQL Checkpoints + Live Gemini `gemini-3.1-flash-lite` + Expo Web + all 12 modules are running and verified locally. Genuine local Supabase Auth + Mailpit email capture is **BLOCKED** because Docker, Supabase CLI, and Mailpit are not installed on this Windows host; local PostgreSQL dev-auth is used instead for the browser demo.)*

---

## 1. Running Local Services

| Service | Address / Port | Configuration | Status |
| :--- | :--- | :--- | :---: |
| **PostgreSQL 17.12** | `127.0.0.1:5433` (`msgi_phase16_test`) | Seeded with 12-module local demo data + LangGraph checkpoint tables | **RUNNING** |
| **FastAPI Backend** | `http://127.0.0.1:8000` | `AI_PROVIDER=gemini`, `GEMINI_MODEL=gemini-3.1-flash-lite`, `LANGGRAPH_CHECKPOINT_MODE=postgres` | **RUNNING** |
| **Expo Web Frontend** | `http://localhost:8081` | `EXPO_PUBLIC_API_URL=http://127.0.0.1:8000` (local dev-auth mode) | **RUNNING** |
| **Local Supabase Auth / Mailpit** | `127.0.0.1:54321` / `54324` | Requires Docker + Supabase CLI (not installed on host) | **NOT AVAILABLE** |

---

## 2. Automated Verification Summary

- **Backend Pytest** (excl. Live Gemini): **162 passed, 0 failed, 0 skipped** (`6.09s`, exit `0`)
- **Live Gemini Acceptance** (`gemini-3.1-flash-lite`): **4 passed, 0 failed, 0 skipped** (`14.35s`, exit `0`) + **12-Agent Capability Gemini Suite**: **1 passed** (`114.76s`, exit `0`)
- **PostgreSQL Checkpoint Suite**: **5 passed, 0 failed, 0 skipped** (`2.62s`, exit `0`)
- **Document Pipeline Security Tests**: **2 passed, 0 failed, 0 skipped** (included in `162 passed`)
- **Mentorship Regression Suite**: **10 passed, 0 failed, 0 skipped** (`1.65s`, exit `0`)
- **Ruff (`F401,F821,E9`)**: **All checks passed** (exit `0`)
- **Frontend**: `tsc --noEmit` (`0`), `npm run lint` (`0`), `expo-doctor` (`18/18`), `expo export --platform web` (`705` modules, `2.19 MB`, exit `0`)
- **Local Demo Data**: `122` alumni profiles (`120` `[DEMO]`) and `18` CareerBridge listings (`15` `[DEMO]`) seeded idempotently into local `PostgreSQL 17.12`
- **Playwright Browser E2E**: **2 passed, 0 failed** (`26.76s`, exit `0`)
- **Live Chrome Pitch-Demo Walkthrough (`http://localhost:8081` → `http://127.0.0.1:8000` with `gemini-3.1-flash-lite` + PG `17.12`)**: **PASS** (`AFTER_REGISTER_URL: http://localhost:8081/`, `AI_RESPONSE_PRESENT: True`, `AFTER_RELOAD_URL: http://localhost:8081/opportunities`, `AFTER_SIGNOUT_URL: http://localhost:8081/login`, `CONSOLE_ERRORS: 0`, `HTTP_5XX: []`)
