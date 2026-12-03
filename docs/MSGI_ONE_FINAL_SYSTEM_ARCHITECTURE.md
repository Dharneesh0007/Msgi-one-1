# MSGI One — Final System Architecture

## 1. Platform Topology
- **Mobile Client (`apps/mobile`)**: Expo / React Native with Expo Router (`(auth)` and `(tabs)`), `AuthContext` (with multi-role `activeRole` / `switchRole`), and typed API client (`src/lib/api.ts`).
- **API Modular Monolith (`services/api`)**: FastAPI + async SQLAlchemy 2.0 (`asyncpg`) + 13 routers covering all 12 institutional modules, strict JWT verification, and `StandardEnvelope` responses.
- **Agentic AI Command Centre (`services/api/src/ai/`)**: LangGraph 1.2 supervisor orchestrating 5 specialist agents (`alumni`, `career`, `learning`, `mentorship`, `events`), `google-genai` provider (`provider.py`), permission-aware RAG (`rag.py`), DB-first tools (`tools.py`), HITL approvals (`approvals.py`), and PostgreSQL `AgentRun`/`AgentAction`/`ApprovalRequest` persistence (`ai_repository.py`).
- **Database (`supabase/migrations/`)**: PostgreSQL 17.12 with 41 public tables, `auth.users` trigger provisioning (`handle_new_auth_user`), least-privilege grants, RLS policies, and Phase 16 operation-scoped ownership ledger.
