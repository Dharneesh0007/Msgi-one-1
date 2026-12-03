# MSGI One — Real PostgreSQL LangGraph Checkpoint Verification Report

**Report Date**: 2026-11-29  
**Project**: MSGI One — Intelligent Alumni Ecosystem  
**Verification Status**: **VERIFIED** (All 5 PostgreSQL/SQLite checkpoint integration and unit tests executed and passed against a real local PostgreSQL 17.12 database with 0 skipped tests.)

---

## 1. Environment & Package Versions

- **OS**: Windows (`win32`)
- **Python**: `3.12.10`
- **PostgreSQL Server & `libpq`**: `PostgreSQL 17.12` (`C:\Users\kalyaanasundar.a\AppData\Local\PostgreSQL\17\pgsql\bin\postgres.exe`, `libpq.dll`) listening on `127.0.0.1:5433` (disposable local test DB `msgi_phase16_test`; hosted Supabase was never touched)
- **Psycopg / Pool / LangGraph Versions**:
  - `psycopg`: `3.3.9` (`pq_impl: python` using local PostgreSQL 17.12 `libpq.dll`)
  - `psycopg-pool`: `3.3.3`
  - `langgraph-checkpoint-postgres`: `3.2.1`

---

## 2. Windows WDAC Investigation & Safe Resolution

- **Root Cause**: On this Windows host, `psycopg_binary._psycopg` (`.pyd`) is blocked by Windows Defender Application Control (WDAC):
  `ImportError: DLL load failed while importing _psycopg: An Application Control policy has blocked this file.`
- **Investigation**: Local `PostgreSQL 17.12` is installed at `C:\Users\kalyaanasundar.a\AppData\Local\PostgreSQL\17\pgsql\bin` and provides a valid `libpq.dll`.
- **Safe Resolution (No WDAC Bypass / No Downloaded DLLs / No Security Changes)**:
  Prepending `C:\Users\kalyaanasundar.a\AppData\Local\PostgreSQL\17\pgsql\bin` to `PATH` and setting `PSYCOPG_IMPL=python` selects Psycopg 3's official pure-Python `libpq` ctypes binding (`psycopg.pq.__impl__ == "python"`), enabling real `PostgresSaver` and `psycopg_pool.ConnectionPool` execution against PostgreSQL 17.12.
- **Linux / Docker Deployment**: In Linux/Docker (`python:3.12-slim` + `libpq-dev`), `psycopg-binary` / C extension runs natively without `PSYCOPG_IMPL=python`.

---

## 3. Implementation & Quality Validation

- **[graph.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/ai/graph.py)**:
  - `_normalize_postgres_checkpoint_url()` converts `postgresql+asyncpg://`, `postgresql+psycopg://`, and `postgres://` to `postgresql://` while preserving TLS and pooler query parameters (e.g. `?sslmode=require&connect_timeout=10`).
  - `get_default_checkpointer()` instantiates a thread-safe `psycopg_pool.ConnectionPool(conninfo=norm_url, min_size=1, max_size=LANGGRAPH_CHECKPOINT_POOL_MAX, kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row}, open=True)` wrapped in `PostgresSaver(pool)` and calls `saver.setup()`. `prepare_threshold=0` ensures compatibility with Supabase/PgBouncer transaction poolers.
  - `close_checkpointer_pool()` closes the shared pool once and resets `_PG_CHECKPOINT_POOL = None` (idempotent across FastAPI lifespan shutdown and `atexit`).
- **[main.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/main.py)**:
  - FastAPI `lifespan` context manager invokes `close_checkpointer_pool()` on application shutdown.
- **Multi-Replica Deployment Requirement**:
  - `LANGGRAPH_CHECKPOINT_MODE=sqlite` is restricted to single-instance, single-worker processes. Multi-worker / multi-replica / horizontally autoscaled deployments must set `LANGGRAPH_CHECKPOINT_MODE=postgres` and `LANGGRAPH_CHECKPOINT_DB_URL=postgresql://...` (or `DATABASE_URL`).

---

## 4. Real PostgreSQL Verification Evidence

Executed against `127.0.0.1:5433/msgi_phase16_test` (`PSYCOPG_IMPL=python` with PostgreSQL 17.12 `libpq.dll`):

1. **Schema Initialization & Repeated `saver.setup()`**: Verified `checkpoint_migrations` version `>= 1` and idempotent repeated `saver.setup()`.
2. **Checkpoint Creation & Persistence**: Invoked HITL workflow (`"Send a mentor request to Kenji Sato for AI Career Pathways"`) and verified real persisted rows in PostgreSQL `checkpoints` (`>= 1`) and `checkpoint_writes` (`>= 1`).
3. **Recovery After Simulated Restart**: Closed the pool (`close_checkpointer_pool()`), rebuilt `get_default_checkpointer()` + `build_command_centre_graph()`, and verified `graph.get_state(config)` recovered `status == "interrupted"` and identical `pending_approval["id"]`.
4. **HITL Resume & No Duplicate Consequential Action**: Executed `decide_approval(..., "approved")` and verified idempotency on repeat decision (`decided_at` unchanged, `stage_approval_request` count `== 1`).
5. **Concurrent Multi-Thread Execution**: Ran 4 concurrent workflows via `ThreadPoolExecutor(max_workers=4)` sharing `ConnectionPool` + `PostgresSaver`; all 4 returned `"completed"` and persisted 4 distinct `thread_id` rows in PostgreSQL `checkpoints`.
6. **FastAPI Lifespan Pool Shutdown**: Entered and exited `TestClient(app)` and verified `pool_ref.closed is True`, `graph_module._PG_CHECKPOINT_POOL is None`, and second `close_checkpointer_pool()` is a safe no-op.
7. **SQLite Mode**: Verified `LANGGRAPH_CHECKPOINT_MODE=sqlite` persists interrupted state across graph rebuild.

---

## 5. Exact Commands, Exit Codes & Test Counts

| Suite | Command | Passed | Failed | Skipped | Exit Code |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **PostgreSQL & SQLite Checkpoint Suite** | `python -m pytest tests/test_langgraph_postgres_checkpoint.py -v -rs` (with PG 17 `bin` in `PATH`, `PSYCOPG_IMPL=python`) | **5** | **0** | **0** | `0` |
| **Mentorship Regression Suite** | `python -m pytest tests/test_mentorship_agent_regression.py -v` | **10** | **0** | **0** | `0` |
| **Full Backend Pytest (excl. Live Gemini)** | `python -m pytest tests/ -q --ignore=tests/test_live_gemini_acceptance.py -rs` | **160** | **0** | **0** | `0` |
| **Live Gemini Acceptance** | `LIVE_GEMINI_ACCEPTANCE=1 AI_PROVIDER=gemini GEMINI_MODEL=gemini-3.1-flash-lite python -m pytest tests/test_live_gemini_acceptance.py -v -s` | **4** | **0** | **0** | `0` |
| **Ruff Static Check** | `ruff check src/ --select F401,F821,E9` | **All checks passed** | **0** | **0** | `0` |

---

## 6. Files Changed in This Task

- [test_langgraph_postgres_checkpoint.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/tests/test_langgraph_postgres_checkpoint.py) — Expanded to verify real PostgreSQL `checkpoints` / `checkpoint_writes` / `checkpoint_migrations` persistence, repeated `saver.setup()`, simulated restart recovery, HITL approval idempotency, 4-thread concurrent execution, FastAPI lifespan pool shutdown, URL/TLS/pooler options (`prepare_threshold=0`), and SQLite mode.
- [MSGI_ONE_POSTGRES_CHECKPOINT_VERIFICATION.md](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/docs/MSGI_ONE_POSTGRES_CHECKPOINT_VERIFICATION.md) — Added this verification report.
