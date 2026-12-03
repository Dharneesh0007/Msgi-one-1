# MSGI One — Final Execution Baseline

## 1. Repository & Runtime Inventory
- **Backend (`services/api`)**: FastAPI modular monolith (`src/main.py`) with 13 routers covering all 12 institutional modules, async SQLAlchemy 2.0 (`asyncpg`), LangGraph 1.2 + `google-genai` `3.6.1`, and `SqliteSaver` checkpoints (`checkpoints.sqlite`).
- **Frontend (`apps/mobile`)**: Expo 52 + Expo Router 4 + React Native Web (`npm run web` → `expo start --web`), TypeScript, `AuthContext` (`@supabase/supabase-js`), and typed API client (`src/lib/api.ts`).
- **Local PostgreSQL 17.12**: Running on `127.0.0.1:5433` (`msgi_phase16_test`) with all 7 migrations applied (`41` public tables).
- **Hosted Supabase Staging (`mwoteosgwhkbcuwrccii`)**: Untouched for writes (`writes_executed: 0`); preflight verified.

## 2. Baseline Verification Counts (Pre-Browser E2E)
- `pytest tests/unit/ tests/integration/test_phase16_postgres_lifecycle.py -q`: **70 passed**
- `services/api` `python -m pytest tests/ -q`: **134 passed, 4 skipped** (live Gemini tests)
- `services/api` (`ENVIRONMENT=development`) `python -m src.ai.evaluation`: **15/15 Passed**
- `apps/mobile`: `npx tsc --noEmit` (**0 errors**), `npm run lint` (**0 errors**), `npx expo-doctor` (**18/18**)
- Live Gemini (`gemini-3.8-flash` `503`/`504`; `gemini-3.6-flash` `test_01`/`test_02` passed in `task-1898`, `test_03` blocked by `Gemini quota exhausted` in `task-1916`).
