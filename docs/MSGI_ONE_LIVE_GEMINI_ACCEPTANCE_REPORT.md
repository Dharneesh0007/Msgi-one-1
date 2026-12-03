# MSGI One — Live Gemini Acceptance & Independent HITL Verification Report

**Live Gemini Acceptance Status**: **NOT FULLY ACCEPTED** (Live `test_03` HITL remains **BLOCKED** by upstream `Gemini quota exhausted` on `gemini-3.6-flash`, and `gemini-3.8-flash` returned `503 UNAVAILABLE` / `504 DEADLINE_EXCEEDED`).  
**Independent HITL LangGraph & PostgreSQL Verification**: **PASSED** (Deterministic mode + local PostgreSQL 17.12 `msgi_phase16_test`, zero live Gemini calls).

Original `services/api/.env` (`gemini-3.8-flash`) was **preserved untouched**, zero secrets were exposed, and zero Supabase staging/production mutations were executed.

---

## 1. Independent HITL Verification (`services/api/tests/test_hitl_postgres_verification.py`)
Verified end-to-end against real LangGraph (`command_centre_graph` + `get_state()`) and local PostgreSQL 17.12 (`msgi_phase16_test`):
1. **LangGraph Interrupt & Checkpoint Persistence**: `run_command_centre_async` interrupted at `status="interrupted"` with `pending_approval.action_type="send_mentor_request"`, `command_centre_graph.get_state({"configurable": {"thread_id": sid}})` persisted the checkpoint, and `mentor_requests` count in PostgreSQL remained `0` prior to approval.
2. **Approval Path & Real PostgreSQL Execution**: `AIRepository.record_run()` persisted `AgentRun` and `ApprovalRequest`; owner approval via `ai_repo.decide_approval(..., "approved")` created exactly `1` `mentor_requests` row in PostgreSQL.
3. **Cross-User Bypass Protection**: Another user attempting `ai_repo.decide_approval(...)` raised `HTTPException(status_code=403)` (`FORBIDDEN`).
4. **Idempotency**: Repeated owner approval returned `status="approved"` without duplicating `mentor_requests` (`count == 1`).
5. **Rejection Path**: Rejecting `register_event` persisted `status="rejected"` + `decision_note`, kept `event_registrations` count at `0`, and prevented subsequent re-approval.
6. **Production Bug Fixed**: `services/api/src/ai/approvals.py:62` previously generated `'appr-<hex>'` (17 chars), which failed `asyncpg` UUID insertion into `approval_requests.id`. Fixed to `str(uuid.uuid4())`. Also fixed `MentorProfile` attribute names (`advisory_topics`, `max_active_mentees`) in `services/api/src/ai/capabilities.py`.

---

## 2. Live Gemini Acceptance Matrix (Prior Runs — No New Live Requests Made)

| Criterion | Status | Evidence |
|---|---|---|
| API Auth, Text Gen & Pydantic Output (`test_01`) | **PASS** (`gemini-3.6-flash`) | `cls_tokens=506` (`7010ms`) in `task-1898`; `cls_tokens=529` (`3232ms`) in `task-1916` |
| PG Read-Only Tool, Multi-Capability & DB Persistence (`test_02`) | **PASS** (`task-1898`) / **FAIL** (`task-1916` Quota) | `task-1898`: `tokens=438`, `latency_ms=16948`, `pg_actions=8`, `agent_runs=1` verified via `asyncpg`. `task-1916`: `AIProviderQuotaError: Gemini quota exhausted.` |
| Live Gemini Consequential Action HITL (`test_03`) | **BLOCKED (Quota)** | Root cause fixed in `graph.py:106` & `provider.py:192`; live `task-1916` blocked by `Gemini quota exhausted.` |
| Error, Timeout, Invalid Key, Rate-Limit & No Fallback (`test_04`) | **PASS** | Verified `AIProviderError`, `AIProviderConfigError`, `AIProviderRateLimitError`, `AIProviderTimeoutError`; zero silent fallback |

---

## 3. Backend & Lint Verification
- `services/api` `python -m pytest tests/ -q`: **134 passed, 4 skipped** (the 4 skipped are `@pytest.mark.skipif(LIVE_GEMINI_ACCEPTANCE != "1")` live Gemini tests).
- `ruff check` (`F401,F821,E9`): **All checks passed!**
