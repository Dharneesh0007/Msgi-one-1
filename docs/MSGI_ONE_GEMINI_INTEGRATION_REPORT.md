# MSGI One — Phase 17 Gemini Integration Report (Post-Audit Update)

## 1. Summary
Updated the MSGI One Agentic AI Command Centre for `gemini-3.8-flash` (`google-genai` `3.6.1`), implemented all 16 typed specialist capabilities backed by PostgreSQL repositories (`services/api/src/ai/capabilities.py`), enforced a strict production guard rejecting `AI_PROVIDER=deterministic` in `staging`/`production` (`services/api/src/core/config.py`), and added a provider-independent `pgvector` retrieval interface (`services/api/src/ai/rag.py`) with a prepared `HNSW` index migration (`supabase/migrations/20261128000002_pgvector_hnsw_index.sql`).

## 2. Verification Status
- **API & Corrective Tests (`services/api/tests/`)**: **133 passed in 4.69s** (including mocked Gemini SDK, production config guard, all 16 PostgreSQL-backed capabilities, RBAC, and `pgvector` unavailability handling on local PG 17.12).
- **Offline AI Evaluation (`ENVIRONMENT=development python -m src.ai.evaluation`)**: **15/15 Passed**.
- **Live Gemini API Verification**: **Awaiting private `GEMINI_API_KEY` configuration and authorization**.

## 3. Private Configuration Instructions
In `services/api/.env`:
```env
AI_PROVIDER=gemini
GEMINI_API_KEY=<your-private-gemini-api-key>
GEMINI_MODEL=gemini-3.8-flash
```
