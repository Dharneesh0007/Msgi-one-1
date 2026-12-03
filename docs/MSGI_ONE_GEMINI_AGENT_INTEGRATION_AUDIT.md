# MSGI One — Gemini & LangGraph Agent Integration Audit

**Report Date**: 2026-11-29  
**Configured Provider & Model**: `AI_PROVIDER=gemini`, `GEMINI_MODEL=gemini-3.1-flash-lite` (Google Gen AI SDK via [provider.py](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/services/api/src/ai/provider.py))

---

## 1. Central Provider & Security Controls
- Single central `AIProvider` in `services/api/src/ai/provider.py` reads `GEMINI_API_KEY` and `GEMINI_MODEL` exclusively from backend environment variables (`0` secret hits in `apps/mobile/src/`).
- Supports structured JSON output (`MasterClassificationOutput`, `GroundedSynthesisOutput`), bounded retries, typed `AIProviderError`, token usage & latency tracking, and cost estimation (`estimate_cost_usd`).
- Never silently falls back to fake/deterministic output when `AI_PROVIDER=gemini` fails (`test_04_error_handling_and_no_fallback`).

---

## 2. LangGraph Agent & Tool Wiring
- **Supervisor (`supervisor.py`)**: Calls `provider.classify_intent_and_entities(prompt)` to classify intent, extract `target_role`, and enforce safety refusals (`status == "rejected"`).
- **Domain Nodes (`career.py`, `mentorship.py`, `events.py`, `alumni.py`, `learning.py`)**: Retrieve grounded records from PostgreSQL repositories (`execute_capability` / tools) using `AuthenticatedUser` context from verified JWTs; consequential mutations (`send_mentor_request`, `apply_job`, `register_event`) pause with `status == "interrupted"` and `pending_approval`.
- **Synthesizer (`graph.py`)**: Calls `provider.synthesize_grounded_response(...)` to produce grounded natural-language summaries without inventing records.
- **PostgreSQL Persistence**: `PostgresSaver(psycopg_pool.ConnectionPool)` persists checkpoints, `checkpoint_writes`, and HITL state in `PostgreSQL 17.12` (`5 passed, 0 skipped`).

---

## 3. Live Gemini Verification Evidence
- `LIVE_GEMINI_ACCEPTANCE=1 AI_PROVIDER=gemini GEMINI_MODEL=gemini-3.1-flash-lite python -m pytest tests/test_live_gemini_acceptance.py -v -s`: **4 passed in 14.35s** (exit `0`):
  - `test_01_live_auth_text_and_structured_output`: `cls_tokens=264`, `cls_latency_ms=2477`
  - `test_02_pg_readonly_tool_and_multi_capability_workflow`: `tokens=287`, `latency_ms=3281`, `pg_actions=3`
  - `test_03_hitl_consequential_action_requires_approval`: `hitl_status=interrupted`, `approval_status=pending`, `mentor_requests_mutated=0`
  - `test_04_error_handling_and_no_fallback`: **PASSED**
