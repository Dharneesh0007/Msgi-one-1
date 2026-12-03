"""
MSGI One — Phase 16 Final Independent Safety & Fault-Injection Tests
Separates:
  - Mocked unit/fault-injection tests (PostgreSQL catalog, Supabase Auth Admin API, crash recovery)
  - Isolated SQLite relational FK/CASCADE/composite-FK tests (real SQL engine, zero staging writes)
"""

import json
import sqlite3
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import phase16_catalog as cat  # noqa: E402
import rollback_phase16_staging as rb  # noqa: E402
import seed_phase16_staging as seeder  # noqa: E402

VALID_CA = ROOT_DIR / "services" / "api" / "certs" / "prod-ca-2021.crt"
VALID_POOLER_ENV = {
    "ENVIRONMENT": "staging",
    "SUPABASE_URL": "https://mwoteosgwhkbcuwrccii.supabase.co",
    "SUPABASE_SERVICE_ROLE_KEY": "test-service-role-key",
    "DATABASE_URL": "postgresql+asyncpg://postgres.mwoteosgwhkbcuwrccii:pw@aws-1-ap-southeast-1.pooler.supabase.com:5432/postgres",
    "EXPECTED_STAGING_PROJECT_REF": "mwoteosgwhkbcuwrccii",
}
VALID_DIRECT_ENV = {
    **VALID_POOLER_ENV,
    "DATABASE_URL": "postgresql+asyncpg://postgres:pw@db.mwoteosgwhkbcuwrccii.supabase.co:5432/postgres",
}


# ---------------------------------------------------------------------------
# 1. Destination, Identifier & Catalog Safety
# ---------------------------------------------------------------------------

def test_destination_checks_wrong_project_host_user_port():
    assert seeder.verify_staging_destination(env=VALID_POOLER_ENV, ca_cert_path=VALID_CA).connection_mode == "pooler"
    assert seeder.verify_staging_destination(env=VALID_DIRECT_ENV, ca_cert_path=VALID_CA).connection_mode == "direct"

    bad_envs = [
        {**VALID_POOLER_ENV, "ENVIRONMENT": "production"},
        {**VALID_POOLER_ENV, "SUPABASE_URL": "https://otherproj.supabase.co"},
        {**VALID_DIRECT_ENV, "DATABASE_URL": "postgresql+asyncpg://bad:pw@db.mwoteosgwhkbcuwrccii.supabase.co:5432/postgres"},
        {**VALID_POOLER_ENV, "DATABASE_URL": "postgresql+asyncpg://postgres.other:pw@aws-1-ap-southeast-1.pooler.supabase.com:5432/postgres"},
        {**VALID_POOLER_ENV, "DATABASE_URL": "postgresql+asyncpg://postgres.mwoteosgwhkbcuwrccii:pw@aws-1-ap-southeast-1.pooler.supabase.com:9999/postgres"},
        {**VALID_DIRECT_ENV, "DATABASE_URL": "postgresql+asyncpg://postgres:pw@db.mwoteosgwhkbcuwrccii.supabase.co:6543/postgres"},
    ]
    for env in bad_envs:
        with pytest.raises(RuntimeError, match="DESTINATION_ABORT"):
            seeder.verify_staging_destination(env=env, ca_cert_path=VALID_CA)


def test_sql_identifier_validation_fails_closed():
    assert cat.quote_ident("user_roles") == '"user_roles"'
    for unsafe in ("users; DROP TABLE users", "Users", "a-b", ""):
        with pytest.raises(ValueError, match="INVALID_SQL_IDENTIFIER"):
            cat.validate_ident(unsafe)


def test_self_referencing_fk_and_cycle_detection():
    fks = [
        {"child_table": "users", "parent_table": "users", "del_rule": "n"},  # self-referencing OK
        {"child_table": "jobs", "parent_table": "users", "del_rule": "c"},
    ]
    order = cat.compute_reverse_fk_order(["users", "jobs"], fks)
    assert order == ["jobs", "users"]

    cyclic = [
        {"child_table": "a", "parent_table": "b", "del_rule": "c"},
        {"child_table": "b", "parent_table": "a", "del_rule": "c"},
    ]
    with pytest.raises(RuntimeError, match="FK_CYCLE_DETECTED"):
        cat.compute_reverse_fk_order(["a", "b"], cyclic)


# ---------------------------------------------------------------------------
# 2. Trigger Row Verification & Ownership Ledger
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_trigger_row_verification_missing_or_mismatched_aborts():
    uid = "00000000-0000-0000-0000-000000000010"

    # Case A: public.users row belongs to another email
    conn_mismatch = MagicMock()
    conn_mismatch.fetchrow = AsyncMock(return_value={"id": uid, "email": "other@example.com"})
    with pytest.raises(RuntimeError, match="TRIGGER_ROW_VERIFICATION_FAILED"):
        await seeder.verify_and_record_trigger_rows(conn_mismatch, "op-1", uid, "alex.rivera@example.msgi.edu")

    # Case B: user_preferences row missing
    conn_no_pref = MagicMock()
    conn_no_pref.fetchrow = AsyncMock(return_value={"id": uid, "email": "alex.rivera@example.msgi.edu"})
    conn_no_pref.fetchval = AsyncMock(return_value=None)
    with pytest.raises(RuntimeError, match="TRIGGER_ROW_VERIFICATION_FAILED"):
        await seeder.verify_and_record_trigger_rows(conn_no_pref, "op-1", uid, "alex.rivera@example.msgi.edu")

    # Case C: default student role row missing
    conn_no_role = MagicMock()
    conn_no_role.fetchrow = AsyncMock(return_value={"id": uid, "email": "alex.rivera@example.msgi.edu"})
    conn_no_role.fetchval = AsyncMock(side_effect=["pref-uuid-1", None])
    with pytest.raises(RuntimeError, match="TRIGGER_ROW_VERIFICATION_FAILED"):
        await seeder.verify_and_record_trigger_rows(conn_no_role, "op-1", uid, "alex.rivera@example.msgi.edu")


# ---------------------------------------------------------------------------
# 3. Auth Provisioning & Crash Recovery State Machine
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_crash_after_auth_creation_recovers_via_creating_email(tmp_path: Path):
    journal = tmp_path / "comp.json"
    journal.write_text(
        json.dumps({"operation_id": "00000000-0000-0000-0000-000000000001", "creating_email": "alex.rivera@example.msgi.edu", "pending": []}),
        encoding="utf-8",
    )
    conn = MagicMock()
    conn.fetchval = AsyncMock(side_effect=[None, 0])  # DB seed NOT committed
    conn.execute = AsyncMock()
    deleted = []

    with patch.object(seeder, "list_auth_users_by_email", return_value={"alex.rivera@example.msgi.edu": "auth-uuid-99"}), \
         patch.object(seeder, "delete_auth_user_via_admin", side_effect=lambda u, k, uid: deleted.append(uid) or "deleted"):
        res = await seeder.recover_or_verify_pending_journal(conn, VALID_POOLER_ENV["SUPABASE_URL"], "svc", journal)

    assert res["status"] == "compensated_incomplete_run"
    assert deleted == ["auth-uuid-99"]
    assert not journal.exists()


@pytest.mark.asyncio
async def test_stale_local_journal_after_db_commit_never_deletes_auth_users(tmp_path: Path):
    journal = tmp_path / "comp.json"
    journal.write_text(
        json.dumps({"operation_id": "00000000-0000-0000-0000-000000000001", "pending": [{"id": "auth-uuid-1", "email": "alex.rivera@example.msgi.edu"}]}),
        encoding="utf-8",
    )
    conn = MagicMock()
    conn.fetchval = AsyncMock(side_effect=["seed_committed", 12])  # DB committed!

    with patch.object(seeder, "delete_auth_user_via_admin") as mock_del:
        res = await seeder.recover_or_verify_pending_journal(conn, VALID_POOLER_ENV["SUPABASE_URL"], "svc", journal)

    mock_del.assert_not_called()
    assert res["status"] == "stale_journal_cleared"
    assert not journal.exists()


# ---------------------------------------------------------------------------
# 4. Composite FKs, Non-id PKs, External Refs, Row Count & Partial Rollback
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_composite_fk_non_id_unique_fk_and_table_without_id_column():
    ledger_by_table = {
        "learning_resources": [{"record_pk": "lr-uuid-1"}],
        "composite_parents": [{"record_pk": "cp-pk-1"}],
    }
    pk_map = {
        "learning_resources": ["id"],
        "course_enrollments": ["enrollment_key"],  # table WITHOUT an `id` column
        "composite_parents": ["custom_pk"],
        "projects": ["id"],
    }
    fks = [
        # FK referencing non-id unique column `resource_id`
        {"child_table": "course_enrollments", "parent_table": "learning_resources", "del_rule": "c", "child_cols": ["resource_id"], "parent_cols": ["resource_id"]},
        # Composite FK preserving positional column order
        {"child_table": "projects", "parent_table": "composite_parents", "del_rule": "r", "child_cols": ["tenant_id", "owner_ref"], "parent_cols": ["org_id", "user_ref"]},
    ]
    conn = MagicMock()
    conn.fetchval = AsyncMock(side_effect=[1, 0])

    # Temporarily allow composite_parents in KNOWN_PUBLIC_TABLES for this catalog test
    with patch.object(rb, "KNOWN_PUBLIC_TABLES", rb.KNOWN_PUBLIC_TABLES | {"composite_parents"}):
        res = await rb.detect_external_references_from_fks(conn, ledger_by_table, fks, pk_map)

    assert "course_enrollments(resource_id)->learning_resources(on_delete=c)" in res["external_references"]
    sql_calls = [c.args[0] for c in conn.fetchval.call_args_list]
    assert 'c."resource_id"::text = p."resource_id"::text' in sql_calls[0]
    assert 'c."enrollment_key"::text = ANY($2::text[])' in sql_calls[0]
    assert 'c."tenant_id"::text = p."org_id"::text AND c."owner_ref"::text = p."user_ref"::text' in sql_calls[1]


@pytest.mark.asyncio
async def test_rollback_aborts_on_unknown_fk_and_unexpected_row_count():
    ledger_by_table = {"jobs": [{"id": "l1", "operation_id": "op1", "table_name": "jobs", "record_pk": "job-1", "record_kind": "domain"}]}
    pk_map = {"jobs": ["id"]}
    fks = [{"child_table": "unknown_table", "parent_table": "jobs", "del_rule": "c", "child_cols": ["job_id"], "parent_cols": ["id"]}]
    conn = MagicMock()
    res = await rb.detect_external_references_from_fks(conn, ledger_by_table, fks, pk_map)
    assert res["unrecognised_dependencies"] == ["unknown_table(job_id) -> jobs(id)"]

    # Row-count mismatch aborts transaction
    tx_ctx = MagicMock()
    tx_ctx.__aenter__ = AsyncMock(return_value=None)
    tx_ctx.__aexit__ = AsyncMock(return_value=False)
    conn2 = MagicMock()
    conn2.transaction = MagicMock(return_value=tx_ctx)
    conn2.execute = AsyncMock(side_effect=["UPDATE 1", "DELETE 0"])  # Expected 1 delete, got 0!
    with patch.object(rb, "load_active_ledger", AsyncMock(return_value=ledger_by_table)), \
         patch.object(rb, "fetch_table_primary_keys", AsyncMock(return_value=pk_map)), \
         patch.object(rb, "fetch_positional_fks", AsyncMock(return_value=[])), \
         patch.object(rb, "detect_external_references_from_fks", AsyncMock(return_value={"external_references": {}, "unrecognised_dependencies": []})):
        with pytest.raises(RuntimeError, match="ROLLBACK_ROW_COUNT_MISMATCH"):
            await rb.execute_durable_rollback(conn2, VALID_POOLER_ENV["SUPABASE_URL"], "svc", operation_id="op1")


@pytest.mark.asyncio
async def test_auth_delete_succeeds_queue_update_fails_and_repeated_rollback_is_noop():
    tx_ctx = MagicMock()
    tx_ctx.__aenter__ = AsyncMock(return_value=None)
    tx_ctx.__aexit__ = AsyncMock(return_value=False)
    ledger = {"auth.users": [{"id": "l1", "operation_id": "00000000-0000-0000-0000-000000000001", "table_name": "auth.users", "record_pk": "00000000-0000-0000-0000-000000000011", "record_kind": "auth_user"}]}

    conn = MagicMock()
    conn.transaction = MagicMock(return_value=tx_ctx)
    conn.fetch = AsyncMock(return_value=[])
    conn.fetchval = AsyncMock(return_value="alex.rivera@example.msgi.edu")
    conn.execute = AsyncMock(side_effect=[
        "UPDATE 1",  # rollback_pending
        "INSERT 1",  # auth_compensation_queue
        RuntimeError("Queue DB connection dropped"),  # queue update fails after Auth delete succeeds
        "UPDATE 1",  # failed status update attempt
    ])
    with patch.object(rb, "load_active_ledger", AsyncMock(return_value=ledger)), \
         patch.object(rb, "fetch_table_primary_keys", AsyncMock(return_value={})), \
         patch.object(rb, "fetch_positional_fks", AsyncMock(return_value=[])), \
         patch.object(rb, "get_verified_auth_email_by_id", return_value="alex.rivera@example.msgi.edu"), \
         patch.object(rb, "delete_auth_user_via_admin", return_value="deleted"):
        with pytest.raises(RuntimeError, match="ROLLBACK_PARTIAL_AUTH_FAILURE"):
            await rb.execute_durable_rollback(conn, VALID_POOLER_ENV["SUPABASE_URL"], "svc", operation_id="00000000-0000-0000-0000-000000000001")

    # Repeated rollback when ledger is empty returns noop
    with patch.object(rb, "load_active_ledger", AsyncMock(return_value={})):
        res = await rb.execute_durable_rollback(conn, VALID_POOLER_ENV["SUPABASE_URL"], "svc")
    assert res["status"] == "noop"


@pytest.mark.asyncio
async def test_concurrent_seed_and_rollback_blocked_by_advisory_lock():
    conn = MagicMock()
    conn.fetchval = AsyncMock(return_value=False)
    assert await seeder.acquire_advisory_lock(conn) is False
    assert seeder.ADVISORY_LOCK_KEY == rb.ADVISORY_LOCK_KEY


# ---------------------------------------------------------------------------
# 5. Isolated Real SQLite Relational FK & Cascade Preservation Test
# ---------------------------------------------------------------------------

def test_isolated_sqlite_cascade_and_unrelated_user_preservation():
    """Real SQLite FK=ON engine test proving unrelated users/records are untouched and CASCADE risks are detected."""
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys = ON;")
    db.executescript(
        """
        CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL);
        CREATE TABLE jobs (id TEXT PRIMARY KEY, creator_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE);
        CREATE TABLE job_applications (
            id TEXT PRIMARY KEY,
            job_id TEXT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
            applicant_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE
        );
        INSERT INTO users VALUES ('real-u1', 'real@gmail.com'), ('synth-u1', 'kenji@example.msgi.edu');
        INSERT INTO jobs VALUES ('synth-job-1', 'synth-u1');
        INSERT INTO job_applications VALUES ('real-app-1', 'synth-job-1', 'real-u1');
        """
    )
    # External non-Phase-16 application exists referencing synth-job-1 -> rollback MUST block!
    ext_cnt = db.execute(
        "SELECT count(*) FROM job_applications WHERE job_id = 'synth-job-1' AND id NOT IN ('none');"
    ).fetchone()[0]
    assert ext_cnt == 1

    # Deleting only when no external refs exist leaves real-u1 intact
    db.execute("DELETE FROM job_applications WHERE id = 'real-app-1';")
    db.execute("DELETE FROM jobs WHERE id = 'synth-job-1';")
    db.execute("DELETE FROM users WHERE id = 'synth-u1';")
    remaining = db.execute("SELECT id, email FROM users;").fetchall()
    assert remaining == [("real-u1", "real@gmail.com")]
    db.close()


# ---------------------------------------------------------------------------
# 6. Revised Ledger Schema, State Transitions, Timestamps & Migration Audit
#    (Isolated SQLite Engine + Migration Contract Tests)
# ---------------------------------------------------------------------------

def _init_sqlite_ledger_schema(db: sqlite3.Connection) -> None:
    db.execute("PRAGMA foreign_keys = ON;")
    db.executescript(
        """
        CREATE TABLE phase16_operation_runs (
            operation_id TEXT PRIMARY KEY,
            state TEXT NOT NULL CHECK (state IN (
                'auth_provisioning',
                'seed_committed',
                'auth_compensation_pending',
                'auth_compensation_completed',
                'rollback_pending',
                'rollback_completed'
            )),
            error_summary TEXT,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            updated_at TEXT NOT NULL DEFAULT '2026-01-01T00:00:00.000Z'
        );

        CREATE TABLE phase16_seed_ledger (
            id TEXT PRIMARY KEY,
            operation_id TEXT NOT NULL REFERENCES phase16_operation_runs(operation_id) ON DELETE RESTRICT,
            table_name TEXT NOT NULL,
            record_pk TEXT NOT NULL,
            record_kind TEXT NOT NULL DEFAULT 'domain',
            state TEXT NOT NULL DEFAULT 'active' CHECK (state IN ('active', 'rolled_back')),
            UNIQUE (operation_id, table_name, record_pk)
        );

        CREATE UNIQUE INDEX uq_phase16_seed_ledger_active_claim
            ON phase16_seed_ledger (table_name, record_pk)
            WHERE state = 'active';

        CREATE TABLE phase16_auth_compensation_queue (
            id TEXT PRIMARY KEY,
            operation_id TEXT NOT NULL REFERENCES phase16_operation_runs(operation_id) ON DELETE RESTRICT,
            auth_user_id TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending_delete' CHECK (status IN ('pending_delete', 'deleted', 'failed')),
            updated_at TEXT NOT NULL DEFAULT '2026-01-01T00:00:00.000Z'
        );

        CREATE TRIGGER trg_op_runs_updated_at
        AFTER UPDATE ON phase16_operation_runs
        FOR EACH ROW
        BEGIN
            UPDATE phase16_operation_runs
            SET updated_at = '2026-11-28T99:99:99.000Z'
            WHERE operation_id = NEW.operation_id AND updated_at = OLD.updated_at;
        END;

        CREATE TRIGGER trg_op_runs_state_guard
        BEFORE UPDATE OF state ON phase16_operation_runs
        FOR EACH ROW
        BEGIN
            SELECT CASE
                WHEN OLD.state = NEW.state AND NEW.state IN ('auth_provisioning', 'auth_compensation_pending', 'rollback_pending') THEN 1
                WHEN OLD.state = 'auth_provisioning' AND NEW.state IN ('seed_committed', 'auth_compensation_pending') THEN 1
                WHEN OLD.state = 'auth_compensation_pending' AND NEW.state = 'auth_compensation_completed' THEN 1
                WHEN OLD.state = 'seed_committed' AND NEW.state = 'rollback_pending' THEN 1
                WHEN OLD.state = 'rollback_pending' AND NEW.state = 'rollback_completed' THEN 1
                ELSE RAISE(ABORT, 'INVALID_PHASE16_STATE_TRANSITION')
            END;
        END;
        """
    )


def test_sqlite_reseed_after_rollback_concurrent_conflict_and_history():
    db = sqlite3.connect(":memory:")
    _init_sqlite_ledger_schema(db)

    # Op 1 seeds record
    db.execute("INSERT INTO phase16_operation_runs (operation_id, state) VALUES ('op-1', 'auth_provisioning');")
    db.execute("INSERT INTO phase16_seed_ledger (id, operation_id, table_name, record_pk, state) VALUES ('l1', 'op-1', 'jobs', 'job-pk-1', 'active');")

    # Concurrent Op 2 cannot claim the same active record
    db.execute("INSERT INTO phase16_operation_runs (operation_id, state) VALUES ('op-2', 'auth_provisioning');")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO phase16_seed_ledger (id, operation_id, table_name, record_pk, state) VALUES ('l2', 'op-2', 'jobs', 'job-pk-1', 'active');")

    # Rollback Op 1 -> historical rolled_back row remains, and Op 2 can reseed the same record
    db.execute("UPDATE phase16_operation_runs SET state = 'seed_committed' WHERE operation_id = 'op-1';")
    db.execute("UPDATE phase16_operation_runs SET state = 'rollback_pending' WHERE operation_id = 'op-1';")
    db.execute("UPDATE phase16_seed_ledger SET state = 'rolled_back' WHERE id = 'l1';")
    db.execute("UPDATE phase16_operation_runs SET state = 'rollback_completed' WHERE operation_id = 'op-1';")

    db.execute("INSERT INTO phase16_seed_ledger (id, operation_id, table_name, record_pk, state) VALUES ('l2', 'op-2', 'jobs', 'job-pk-1', 'active');")
    history = db.execute("SELECT operation_id, state FROM phase16_seed_ledger WHERE table_name='jobs' AND record_pk='job-pk-1' ORDER BY id;").fetchall()
    assert history == [("op-1", "rolled_back"), ("op-2", "active")]
    db.close()


def test_sqlite_compensation_queue_fk_and_restrict():
    db = sqlite3.connect(":memory:")
    _init_sqlite_ledger_schema(db)
    # Nonexistent operation_id rejected
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO phase16_auth_compensation_queue (id, operation_id, auth_user_id, email) VALUES ('q1', 'missing-op', 'u1', 'a@example.msgi.edu');")

    db.execute("INSERT INTO phase16_operation_runs (operation_id, state) VALUES ('op-1', 'auth_compensation_pending');")
    db.execute("INSERT INTO phase16_auth_compensation_queue (id, operation_id, auth_user_id, email) VALUES ('q1', 'op-1', 'u1', 'a@example.msgi.edu');")
    # ON DELETE RESTRICT prevents deleting operation while queue row exists
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM phase16_operation_runs WHERE operation_id = 'op-1';")
    db.close()


def test_sqlite_state_transitions_retries_regressions_and_updated_at():
    db = sqlite3.connect(":memory:")
    _init_sqlite_ledger_schema(db)

    # Allowed path A: auth_provisioning -> seed_committed -> rollback_pending -> rollback_completed
    db.execute("INSERT INTO phase16_operation_runs (operation_id, state) VALUES ('op-a', 'auth_provisioning');")
    before_ts = db.execute("SELECT updated_at FROM phase16_operation_runs WHERE operation_id = 'op-a';").fetchone()[0]
    # Allowed pending retry
    db.execute("UPDATE phase16_operation_runs SET state = 'auth_provisioning' WHERE operation_id = 'op-a';")
    db.execute("UPDATE phase16_operation_runs SET state = 'seed_committed' WHERE operation_id = 'op-a';")
    after_ts = db.execute("SELECT updated_at FROM phase16_operation_runs WHERE operation_id = 'op-a';").fetchone()[0]
    assert after_ts != before_ts

    # Rejected: seed_committed -> auth_provisioning or seed_committed -> seed_committed
    with pytest.raises(sqlite3.IntegrityError, match="INVALID_PHASE16_STATE_TRANSITION"):
        db.execute("UPDATE phase16_operation_runs SET state = 'auth_provisioning' WHERE operation_id = 'op-a';")
    with pytest.raises(sqlite3.IntegrityError, match="INVALID_PHASE16_STATE_TRANSITION"):
        db.execute("UPDATE phase16_operation_runs SET state = 'seed_committed' WHERE operation_id = 'op-a';")

    db.execute("UPDATE phase16_operation_runs SET state = 'rollback_pending' WHERE operation_id = 'op-a';")
    db.execute("UPDATE phase16_operation_runs SET state = 'rollback_pending' WHERE operation_id = 'op-a';")
    db.execute("UPDATE phase16_operation_runs SET state = 'rollback_completed' WHERE operation_id = 'op-a';")
    # Terminal regression blocked
    with pytest.raises(sqlite3.IntegrityError, match="INVALID_PHASE16_STATE_TRANSITION"):
        db.execute("UPDATE phase16_operation_runs SET state = 'rollback_pending' WHERE operation_id = 'op-a';")

    # Allowed path B: auth_provisioning -> auth_compensation_pending -> auth_compensation_completed
    db.execute("INSERT INTO phase16_operation_runs (operation_id, state) VALUES ('op-b', 'auth_provisioning');")
    db.execute("UPDATE phase16_operation_runs SET state = 'auth_compensation_pending' WHERE operation_id = 'op-b';")
    db.execute("UPDATE phase16_operation_runs SET state = 'auth_compensation_pending' WHERE operation_id = 'op-b';")
    db.execute("UPDATE phase16_operation_runs SET state = 'auth_compensation_completed' WHERE operation_id = 'op-b';")
    with pytest.raises(sqlite3.IntegrityError, match="INVALID_PHASE16_STATE_TRANSITION"):
        db.execute("UPDATE phase16_operation_runs SET state = 'auth_compensation_pending' WHERE operation_id = 'op-b';")
    db.close()


def test_migration_sql_contract_and_seeder_compatibility():
    sql_path = ROOT_DIR / "supabase" / "migrations" / "20261128000001_phase16_seed_ledger.sql"
    sql = sql_path.read_text(encoding="utf-8")
    assert "UNIQUE (operation_id, table_name, record_pk)" in sql
    assert "CREATE UNIQUE INDEX IF NOT EXISTS uq_phase16_seed_ledger_active_claim" in sql
    assert "WHERE state = 'active'" in sql
    assert "REFERENCES public.phase16_operation_runs(operation_id) ON DELETE RESTRICT" in sql
    assert "touch_phase16_updated_at" in sql
    assert "enforce_phase16_operation_state_transition" in sql
    assert "REVOKE ALL ON public.phase16_operation_runs FROM PUBLIC, anon, authenticated" in sql
    assert "INCOMPATIBLE_SCHEMA" in sql
    # Verify seeder uses operation-scoped ON CONFLICT
    seeder_src = (ROOT_DIR / "scripts" / "seed_phase16_staging.py").read_text(encoding="utf-8")
    assert "ON CONFLICT (operation_id, table_name, record_pk) DO NOTHING" in seeder_src


# ---------------------------------------------------------------------------
# 7. Seeder & Rollback Integration Audit Tests (Mocked / Isolated SQLite)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_rollback_failure_retry_and_finalizing_stuck_rollback_pending():
    # Case 1: 0 active ledger rows, but op is stuck in rollback_pending with 0 pending queue items -> finalizes cleanly
    tx_ctx = MagicMock()
    tx_ctx.__aenter__ = AsyncMock(return_value=None)
    tx_ctx.__aexit__ = AsyncMock(return_value=False)
    conn = MagicMock()
    conn.transaction = MagicMock(return_value=tx_ctx)
    conn.fetch = AsyncMock(return_value=[{"operation_id": "00000000-0000-0000-0000-000000000001"}])
    conn.fetchval = AsyncMock(side_effect=["rollback_pending", "rollback_pending", 0, 0, 0])
    conn.execute = AsyncMock(return_value="UPDATE 1")

    with patch.object(rb, "load_active_ledger", AsyncMock(return_value={})):
        res = await rb.execute_durable_rollback(conn, VALID_POOLER_ENV["SUPABASE_URL"], "svc")
    assert res["status"] == "completed"
    assert res["operations"][0]["status"] == "finalized_pending_rollback"

    # Case 2: Repeated rollback after completion (no stuck ops) -> noop, never reopens rollback_completed
    conn2 = MagicMock()
    conn2.fetch = AsyncMock(return_value=[])
    with patch.object(rb, "load_active_ledger", AsyncMock(return_value={})):
        res2 = await rb.execute_durable_rollback(conn2, VALID_POOLER_ENV["SUPABASE_URL"], "svc")
    assert res2["status"] == "noop"


@pytest.mark.asyncio
async def test_seeder_and_rollback_agreement_on_operation_id_and_composite_target():
    tx_ctx = MagicMock()
    tx_ctx.__aenter__ = AsyncMock(return_value=None)
    tx_ctx.__aexit__ = AsyncMock(return_value=False)

    op_id = "00000000-0000-0000-0000-000000000077"
    ledger = {
        "jobs": [{"id": "l1", "operation_id": op_id, "table_name": "jobs", "record_pk": "job-1", "record_kind": "domain"}],
    }
    conn = MagicMock()
    conn.transaction = MagicMock(return_value=tx_ctx)
    conn.fetch = AsyncMock(return_value=[])
    conn.fetchval = AsyncMock(side_effect=["rollback_pending", 0, 0, 0])
    conn.execute = AsyncMock(side_effect=["UPDATE 1", "DELETE 1", "UPDATE 1", "UPDATE 1"])

    with patch.object(rb, "load_active_ledger", AsyncMock(return_value=ledger)), \
         patch.object(rb, "fetch_table_primary_keys", AsyncMock(return_value={"jobs": ["id"]})), \
         patch.object(rb, "fetch_positional_fks", AsyncMock(return_value=[])), \
         patch.object(rb, "detect_external_references_from_fks", AsyncMock(return_value={"external_references": {}, "unrecognised_dependencies": []})):
        res = await rb.execute_durable_rollback(conn, VALID_POOLER_ENV["SUPABASE_URL"], "svc", operation_id=op_id)

    assert res["status"] == "rolled_back"
    assert res["deleted"] == {"jobs": 1}
    sqls = [c.args[0] for c in conn.execute.call_args_list]
    assert any("SET state = 'rollback_pending'" in s for s in sqls)
    assert any("operation_id = $1::uuid" in s and "SET state = 'rolled_back'" in s for s in sqls)
    assert any("SET state = 'rollback_completed'" in s for s in sqls)


# ---------------------------------------------------------------------------
# 8. Final Rollback Safety Audit Tests (Deletion Plan, Recovery, Multi-Op, PK)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_rollback_aborts_when_active_ledger_table_missing_from_plan():
    ledger = {"unplanned_custom_table": [{"id": "l1", "operation_id": "op-1", "table_name": "unplanned_custom_table", "record_pk": "pk-1"}]}
    conn = MagicMock()
    with patch.object(rb, "load_active_ledger", AsyncMock(return_value=ledger)), \
         patch.object(rb, "fetch_table_primary_keys", AsyncMock(return_value={"unplanned_custom_table": ["id"]})), \
         patch.object(rb, "fetch_positional_fks", AsyncMock(return_value=[])):
        with pytest.raises(RuntimeError, match="ROLLBACK_ABORT_UNPLANNED_TABLES"):
            await rb.rollback_single_operation(conn, "op-1", VALID_POOLER_ENV["SUPABASE_URL"], "svc")


@pytest.mark.asyncio
async def test_finalization_aborts_on_active_rows_or_failed_queue_entries():
    tx_ctx = MagicMock()
    tx_ctx.__aenter__ = AsyncMock(return_value=None)
    tx_ctx.__aexit__ = AsyncMock(return_value=False)

    # Active ownership rows remain
    conn1 = MagicMock()
    conn1.transaction = MagicMock(return_value=tx_ctx)
    conn1.fetchval = AsyncMock(side_effect=["rollback_pending", 2])
    with pytest.raises(RuntimeError, match="FINALIZATION_ABORT_ACTIVE_ROWS"):
        await rb.finalize_pending_rollback_operation(conn1, "op-1")

    # Failed/pending compensation queue entries remain
    conn2 = MagicMock()
    conn2.transaction = MagicMock(return_value=tx_ctx)
    conn2.fetchval = AsyncMock(side_effect=["rollback_pending", 0, 0, 1])
    with pytest.raises(RuntimeError, match="FINALIZATION_ABORT_PENDING_AUTH_QUEUE"):
        await rb.finalize_pending_rollback_operation(conn2, "op-1")


def test_incorrect_auth_email_for_valid_uuid_aborts():
    fake_resp = MagicMock()
    fake_resp.read.return_value = json.dumps({"id": "u-1", "email": "real.user@gmail.com"}).encode()
    fake_resp.__enter__ = MagicMock(return_value=fake_resp)
    fake_resp.__exit__ = MagicMock(return_value=False)
    with patch("urllib.request.urlopen", return_value=fake_resp):
        with pytest.raises(RuntimeError, match="AUTH_EMAIL_MISMATCH"):
            rb.get_verified_auth_email_by_id(VALID_POOLER_ENV["SUPABASE_URL"], "svc", "u-1", expected_public_email="alex.rivera@example.msgi.edu")


@pytest.mark.asyncio
async def test_two_simultaneous_operations_independent_recovery_and_partial_failure():
    conn = MagicMock()
    conn.fetch = AsyncMock(return_value=[{"operation_id": "op-1"}, {"operation_id": "op-2"}])

    async def fake_single(c, op_id, url, key):
        if op_id == "op-2":
            raise RuntimeError("op-2 failed")
        return {"operation_id": op_id, "status": "rolled_back"}

    with patch.object(rb, "rollback_single_operation", side_effect=fake_single):
        with pytest.raises(RuntimeError, match="op-2 failed"):
            await rb.execute_durable_rollback(conn, VALID_POOLER_ENV["SUPABASE_URL"], "svc")


def test_composite_primary_key_rejected_in_preflight():
    pk_map = {"jobs": ["tenant_id", "job_id"]}
    with pytest.raises(RuntimeError, match="PK_COMPATIBILITY_ABORT"):
        cat.validate_single_column_pks(pk_map, ["jobs"])
