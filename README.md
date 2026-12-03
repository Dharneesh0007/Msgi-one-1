# MSGI One — Agentic AI-Powered Institutional Alumni Ecosystem

MSGI One is an enterprise-grade, integrated mobile platform connecting Students, Alumni, Faculty, Recruiters, and Institutional Administrators into a unified ecosystem.

Built as an **Android-first mobile application** powered by **FastAPI, Supabase PostgreSQL, and LangGraph Agentic AI**.

---

## 1. System Architecture Summary

The ecosystem follows a strict **7-Layer Modular Monolith Architecture**:
- **Layer A (Presentation):** React Native, Expo SDK 52+, Expo Router v4 (strict TypeScript).
- **Layer B (Auth & AuthZ):** Supabase Auth + FastAPI JWT RS256 Stateless Verification + Server-side RBAC.
- **Layer C (Business API):** FastAPI 0.115+, Python 3.12, Pydantic v2 domain schemas.
- **Layer D (Persistence):** PostgreSQL 15+ (Supabase), pgvector (HNSW 1536-dim), Row-Level Security.
- **Layer E (Agentic AI):** LangGraph StateGraph, specialized domain agents, human approval gates.
- **Layer F (Realtime):** Supabase Realtime (PostgreSQL CDC WebSockets).
- **Layer G (Observability):** Structured logging, audit trails, and execution trace tables.

---

## 2. Directory Structure

```
msgi-one/
├── apps/
│   └── mobile/                # Expo React Native Android Client
├── services/
│   └── api/                   # FastAPI Backend & LangGraph Agent Engine
├── packages/
│   └── contracts/             # Shared TypeScript & Python Types
├── supabase/
│   ├── migrations/            # Versioned SQL Schema & RLS DDL
│   └── seed/                  # Synthetic, Anonymized Seed Fixtures
├── docs/                      # Phase 0 Architecture Specifications
├── tests/
│   ├── unit/                  # Domain Unit Tests
│   └── integration/           # API & Database Integration Tests
├── scripts/                   # Local Startup & Verification Utilities
├── .github/workflows/         # CI/CD Verification Workflows
├── .env.example               # Safe Environment Template
├── .gitignore
├── AGENTS.md                  # Permanent Engineering Rules
└── README.md
```

---

## 3. Getting Started

### 3.1 Prerequisites
- **Node.js:** v20+ LTS (Tested on v24.21.0)
- **Python:** v3.12+ (Managed via `uv` or standard CPython)
- **Git:** Version 2.40+

### 3.2 Environment Setup
1. Copy the environment templates:
   ```bash
   cp .env.example services/api/.env
   cp apps/mobile/.env.example apps/mobile/.env
   ```
2. Populate `services/api/.env` with your PostgreSQL `DATABASE_URL` and optional `GEMINI_API_KEY` (or leave `AI_PROVIDER=deterministic` for offline testing).

### 3.3 Seed the Local Demo Ecosystem (Alumni, MSEC Students, Global Map, Jobs)
```bash
cd services/api
python scripts/seed_local_demo_ecosystem.py
```
This seeds 120 Indian alumni profiles, 40 MSEC student profiles (across 1st–4th Year and CSE / AI & DS / IT / ECE / EEE / MECH), 120 global map locations, and 18 job/internship listings.

### 3.4 Running the Backend API
```bash
cd services/api
pip install -e .
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```
Health Check Endpoint: `http://localhost:8000/api/v1/health`  
Interactive OpenAPI Documentation: `http://localhost:8000/docs`

### 3.5 Running the Frontend (Expo Web / Android)
```bash
cd apps/mobile
npm install
npx expo start --web --port 8081
# Or for Android:
npx expo start --android
```
On the Sign In screen, use the **Quick Synthetic Demo Accounts** (`Student (Alex)`, `Alumni (Kenji)`, or `Admin (Sarah)`) to explore role-based views (Student -> Alumni Network, Alumni -> MSEC Students by Year & Department, Global Alumni Map, CareerBridge, and MSGI AI Command Centre).

### 3.5 Running Automated Tests
```bash
# Backend Unit Tests (Run offline without network overhead)
cd services/api
uv run --offline --no-sync pytest tests/ -v

# Full System Verification Suites
python scripts/verify_phase_1.py
python scripts/verify_phase_2.py
python scripts/verify_phase_3.py
python scripts/verify_phase_4.py

# AI Command Centre Evaluation (15 Scenarios)
python services/api/src/ai/evaluation.py

# Data Ingestion Pipeline (Synthetic Seed Mode)
python scripts/import_synthetic_data.py --mode demo
```

---

## 4. Documentation Index

### Phase 5 Final Release Engineering & Quality Assurance Reports
- [PHASE_5_BASELINE_AUDIT.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_BASELINE_AUDIT.md)
- [PHASE_5_RELEASE_DECISION.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_RELEASE_DECISION.md)
- [PHASE_5_FINAL_IMPLEMENTATION_REPORT.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_FINAL_IMPLEMENTATION_REPORT.md)
- [PHASE_5_DATASET_MANIFEST.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_DATASET_MANIFEST.md)
- [PHASE_5_DATA_VALIDATION_REPORT.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_DATA_VALIDATION_REPORT.md)
- [PHASE_5_E2E_TEST_RESULTS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_E2E_TEST_RESULTS.md)
- [PHASE_5_AI_EVALUATION.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_AI_EVALUATION.md)
- [PHASE_5_SECURITY_AUDIT.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_SECURITY_AUDIT.md)
- [PHASE_5_RLS_PERMISSION_MATRIX.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_RLS_PERMISSION_MATRIX.md)
- [PHASE_5_LIVE_DATABASE_VERIFICATION.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_LIVE_DATABASE_VERIFICATION.md)
- [PHASE_5_REALTIME_VERIFICATION.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_REALTIME_VERIFICATION.md)
- [PHASE_5_ANDROID_BUILD_REPORT.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_ANDROID_BUILD_REPORT.md)
- [PHASE_5_DEVICE_TEST_RESULTS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_DEVICE_TEST_RESULTS.md)
- [PHASE_5_PERFORMANCE_RESULTS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_PERFORMANCE_RESULTS.md)
- [PHASE_5_PLAY_STORE_CHECKLIST.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_5_PLAY_STORE_CHECKLIST.md)
- [USER_OPERATING_GUIDE.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/USER_OPERATING_GUIDE.md)
- [DEPLOYMENT_AND_RECOVERY_GUIDE.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/DEPLOYMENT_AND_RECOVERY_GUIDE.md)

### Phase 4 Extended Modules & Android Release Reports
- [PHASE_4_PRECHECK.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_4_PRECHECK.md)
- [PHASE_4_DATASET_PREPARATION.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_4_DATASET_PREPARATION.md)
- [PHASE_4_IMPLEMENTATION_REPORT.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_4_IMPLEMENTATION_REPORT.md)
- [PHASE_4_MODULE_IMPLEMENTATION.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_4_MODULE_IMPLEMENTATION.md)
- [PHASE_4_REALTIME_DESIGN.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_4_REALTIME_DESIGN.md)
- [PHASE_4_ANDROID_RELEASE_READINESS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_4_ANDROID_RELEASE_READINESS.md)
- [PHASE_4_DATABASE_CHANGES.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_4_DATABASE_CHANGES.md)
- [PHASE_4_DATA_IMPORT_GUIDE.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_4_DATA_IMPORT_GUIDE.md)
- [PHASE_4_SECURITY_REVIEW.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_4_SECURITY_REVIEW.md)
- [PHASE_4_TEST_RESULTS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_4_TEST_RESULTS.md)
- [PHASE_4_INTEGRATION_HANDOFF.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_4_INTEGRATION_HANDOFF.md)

### Phase 3 Agentic AI Command Centre Reports
- [PHASE_3_PRECHECK.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_3_PRECHECK.md)
- [PHASE_3_IMPLEMENTATION_REPORT.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_3_IMPLEMENTATION_REPORT.md)
- [PHASE_3_AGENT_ARCHITECTURE.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_3_AGENT_ARCHITECTURE.md)
- [PHASE_3_TOOL_REGISTRY.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_3_TOOL_REGISTRY.md)
- [PHASE_3_APPROVAL_AND_RECOVERY.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_3_APPROVAL_AND_RECOVERY.md)
- [PHASE_3_DATABASE_CHANGES.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_3_DATABASE_CHANGES.md)
- [PHASE_3_EVALUATION_RESULTS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_3_EVALUATION_RESULTS.md)
- [PHASE_3_TEST_RESULTS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_3_TEST_RESULTS.md)
- [PHASE_3_INTEGRATION_HANDOFF.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_3_INTEGRATION_HANDOFF.md)

### Phase 2 Business Module Reports
- [PHASE_2_PRECHECK.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_2_PRECHECK.md)
- [PHASE_2_IMPLEMENTATION_REPORT.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_2_IMPLEMENTATION_REPORT.md)
- [PHASE_2_DATABASE_CHANGES.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_2_DATABASE_CHANGES.md)
- [PHASE_2_API_IMPLEMENTATION.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_2_API_IMPLEMENTATION.md)
- [PHASE_2_DATA_IMPORT_GUIDE.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_2_DATA_IMPORT_GUIDE.md)
- [PHASE_2_TEST_RESULTS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_2_TEST_RESULTS.md)
- [PHASE_2_INTEGRATION_HANDOFF.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_2_INTEGRATION_HANDOFF.md)

### Phase 1 Foundation Reports
- [PHASE_0_CORRECTIONS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_0_CORRECTIONS.md)
- [PHASE_1_IMPLEMENTATION_REPORT.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_1_IMPLEMENTATION_REPORT.md)
- [PHASE_1_TEST_RESULTS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_1_TEST_RESULTS.md)
- [PHASE_1_INTEGRATION_HANDOFF.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_1_INTEGRATION_HANDOFF.md)

### Phase 0 Architecture Specifications

- [PHASE_0_PROJECT_AUDIT.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/PHASE_0_PROJECT_AUDIT.md)
- [TECHNOLOGY_STACK.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/TECHNOLOGY_STACK.md)
- [ARCHITECTURE_DECISIONS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/ARCHITECTURE_DECISIONS.md)
- [SYSTEM_ARCHITECTURE.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/SYSTEM_ARCHITECTURE.md)
- [MODULE_SPECIFICATIONS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/MODULE_SPECIFICATIONS.md)
- [MODULE_DEPENDENCY_MATRIX.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/MODULE_DEPENDENCY_MATRIX.md)
- [DATABASE_DESIGN.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/DATABASE_DESIGN.md)
- [DATABASE_ER_DIAGRAM.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/DATABASE_ER_DIAGRAM.md)
- [DATA_DICTIONARY.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/DATA_DICTIONARY.md)
- [ROW_LEVEL_SECURITY_PLAN.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/ROW_LEVEL_SECURITY_PLAN.md)
- [API_CONTRACT.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/API_CONTRACT.md)
- [API_PERMISSION_MATRIX.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/API_PERMISSION_MATRIX.md)
- [AGENTIC_AI_ARCHITECTURE.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/AGENTIC_AI_ARCHITECTURE.md)
- [AGENT_TOOL_CONTRACTS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/AGENT_TOOL_CONTRACTS.md)
- [AI_SAFETY_AND_APPROVALS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/AI_SAFETY_AND_APPROVALS.md)
- [END_TO_END_WORKFLOW.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/END_TO_END_WORKFLOW.md)
- [SECURITY_PLAN.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/SECURITY_PLAN.md)
- [TEST_STRATEGY.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/TEST_STRATEGY.md)
- [THREE_DAY_ROADMAP.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/docs/THREE_DAY_ROADMAP.md)
- [AGENTS.md](file:///c:/Users/dharneesh/OneDrive/Documents/msgi-one/AGENTS.md)
