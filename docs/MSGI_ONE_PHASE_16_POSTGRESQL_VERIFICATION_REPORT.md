# MSGI One — Phase 16 PostgreSQL Verification Report

## 1. Local Isolated PostgreSQL 17.12 Environment
- **Source**: Official EnterpriseDB PostgreSQL 17.12 Windows x64 binaries (`postgresql-17.12-2-windows-x64-binaries.zip`, SHA-256 `520C8C6F19ABB3B31FA83EC5E486E2F769EEDD7593D94E60A7CDA8A5BFB4DF91`).
- **Instance**: `PostgreSQL 17.12 on x86_64-windows, compiled by msvc-19.44.35230, 64-bit`
- **Network & Port**: Bound strictly to `127.0.0.1:5433` (non-conflicting port), cluster data directory in `%LOCALAPPDATA%\PostgreSQL\17\data_local`, credentials stored only in ignored `services/api/.env.local_pg`.
- **Database**: `msgi_phase16_test`

## 2. Reproduced Supabase Schema & Documented Limitations
- Reproduced roles `anon` (`NOLOGIN`), `authenticated` (`NOLOGIN`), and `service_role` (`NOLOGIN BYPASSRLS`).
- Reproduced `auth` schema, `auth.users` table, `auth.uid()` (reading `request.jwt.claim.sub`), and `auth.role()`.
- Applied all **7 migrations** (`20261118000001` through `20261128000001`), resulting in **41 public tables** plus all triggers (`on_auth_user_created`, `trg_phase16_op_runs_updated_at`, `trg_phase16_auth_comp_updated_at`, `trg_phase16_op_runs_state_transition`), constraints, indexes, and RLS policies.
- **Explicit Local Limitations (vs. Live Supabase)**:
  1. `pgvector` (`CREATE EXTENSION "vector"`) is not bundled in the Windows EnterpriseDB PostgreSQL 17 binary ZIP; locally `vector(1536)` in `20261118000001_initial_identity_schema.sql` was mapped to `double precision[]` without modifying the repository migration file. Vector similarity indexing/operators require `pgvector` in Supabase/Linux.
  2. The local `auth.users`-backed test double verifies database triggers (`handle_new_auth_user`), FK cascades, and rollback ownership checks, but is **not** equivalent to live Supabase GoTrue HTTP Auth API behaviour (rate limits, JWT signing, GoTrue admin endpoints), which still requires live Supabase validation when staging writes are explicitly authorized.

## 3. Real PostgreSQL Defects Discovered & Fixed
Running `seed_database_with_ledger` against genuine PostgreSQL 17.12 uncovered three SQL defects that mocked unit tests had missed:
1. `scripts/seed_phase16_staging.py` (`faculty_profiles`): Removed nonexistent `employee_id` column to match `20261118000001_initial_identity_schema.sql`.
2. `scripts/seed_phase16_staging.py` (`recruiter_profiles`): Replaced nonexistent `designation` / `is_approved_partner` columns with `verification_status = 'approved'`.
3. `scripts/seed_phase16_staging.py` (`learning_resources`): Replaced `'https://academy.example.msgi.edu/' || $1` with parameterized `$7` URL to resolve PostgreSQL `AmbiguousParameterError` (`text` vs `character varying`).

## 4. Genuine PostgreSQL Test Results
- `tests/integration/test_phase16_postgres_lifecycle.py`: **2 passed** (`0.70s`)
  - Verified `pg_try_advisory_lock(16001600)` contention across two concurrent PostgreSQL connections.
  - Verified `enforce_phase16_operation_state_transition` (valid transitions, invalid jump rejection, terminal `rollback_completed` immutability) and `touch_phase16_updated_at`.
  - Verified `uq_phase16_seed_ledger_active_claim` partial unique index, concurrent claim rejection (`UniqueViolationError`), and re-claim after rollback while preserving historical `rolled_back` rows.
  - Verified `ON DELETE RESTRICT` on `phase16_auth_compensation_queue` (`ForeignKeyViolationError`).
  - Verified least-privilege grants (`REVOKE ALL` / `InsufficientPrivilegeError` for `anon` and `authenticated` on `phase16_seed_ledger`).
  - Verified full lifecycle: read-only preflight (`writes_executed=0`), synthetic provisioning via `auth.users` trigger, `seed_database_with_ledger` (`10` users, `81` ledger rows), durable rollback (`rolled_back` -> `rollback_completed`), idempotent repeat rollback (`noop`), `rollback_pending` crash recovery (`finalized_pending_rollback`), `auth_compensation_pending` -> `auth_compensation_completed`, and **zero mutation** of pre-existing unowned user `real.faculty@msgi.edu`.
- `tests/unit/`: **68 passed** (`1.91s`)

## 5. Existing Staging Status
Read-only preflight re-executed against `MSGI-One-Staging` (`mwoteosgwhkbcuwrccii`) with `writes_executed: 0`. No migrations, Auth mutations, seeds, or rollbacks were executed against staging.
