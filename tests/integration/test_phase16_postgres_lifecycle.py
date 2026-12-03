"""
MSGI One — Phase 16 Genuine PostgreSQL 17.12 Lifecycle & Security Integration Suite
Runs ONLY against the isolated local PostgreSQL instance (services/api/.env.local_pg).
Uses a local `auth.users`-backed Auth test double (never touches live Supabase Auth or staging).
"""

import json
import sys
import uuid
from pathlib import Path
from typing import Dict

import asyncpg
import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import rollback_phase16_staging as rb  # noqa: E402
import seed_phase16_staging as seeder  # noqa: E402


def _load_local_pg_dsn() -> str:
    env_path = ROOT_DIR / "services" / "api" / ".env.local_pg"
    if not env_path.exists():
        pytest.skip("services/api/.env.local_pg not configured")
    vals: Dict[str, str] = {}
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip()
    host = vals.get("LOCAL_PG_HOST", "127.0.0.1")
    port = vals.get("LOCAL_PG_PORT", "5433")
    user = vals.get("LOCAL_PG_USER", "postgres")
    pw = vals["LOCAL_PG_PASSWORD"]
    db = vals.get("LOCAL_PG_DB", "msgi_phase16_test")
    assert host in ("127.0.0.1", "localhost"), "Refusing non-local PostgreSQL host"
    return f"postgresql://{user}:{pw}@{host}:{port}/{db}"


@pytest.mark.asyncio
async def test_phase16_triggers_constraints_rls_and_advisory_locks():
    dsn = _load_local_pg_dsn()
    conn = await asyncpg.connect(dsn)
    conn2 = await asyncpg.connect(dsn)
    try:
        # 1. Advisory lock contention across two real PostgreSQL sessions
        assert await conn.fetchval("SELECT pg_try_advisory_lock($1)", seeder.ADVISORY_LOCK_KEY) is True
        assert await conn2.fetchval("SELECT pg_try_advisory_lock($1)", seeder.ADVISORY_LOCK_KEY) is False
        await conn.execute("SELECT pg_advisory_unlock($1)", seeder.ADVISORY_LOCK_KEY)
        assert await conn2.fetchval("SELECT pg_try_advisory_lock($1)", seeder.ADVISORY_LOCK_KEY) is True
        await conn2.execute("SELECT pg_advisory_unlock($1)", seeder.ADVISORY_LOCK_KEY)

        # 2. State transition trigger & updated_at trigger
        op_id = str(uuid.uuid4())
        await conn.execute(
            "INSERT INTO public.phase16_operation_runs (operation_id, state) VALUES ($1::uuid, 'auth_provisioning')",
            op_id,
        )
        t0 = await conn.fetchval("SELECT updated_at FROM public.phase16_operation_runs WHERE operation_id=$1::uuid", op_id)

        # Invalid jump: auth_provisioning -> rollback_completed must raise
        with pytest.raises(asyncpg.PostgresError):
            await conn.execute(
                "UPDATE public.phase16_operation_runs SET state='rollback_completed' WHERE operation_id=$1::uuid",
                op_id,
            )

        # Valid transitions: auth_provisioning -> seed_committed -> rollback_pending -> rollback_completed
        await conn.execute("UPDATE public.phase16_operation_runs SET state='seed_committed' WHERE operation_id=$1::uuid", op_id)
        t1 = await conn.fetchval("SELECT updated_at FROM public.phase16_operation_runs WHERE operation_id=$1::uuid", op_id)
        assert t1 >= t0
        await conn.execute("UPDATE public.phase16_operation_runs SET state='rollback_pending' WHERE operation_id=$1::uuid", op_id)
        await conn.execute("UPDATE public.phase16_operation_runs SET state='rollback_completed' WHERE operation_id=$1::uuid", op_id)

        # Reopening rollback_completed must fail
        with pytest.raises(asyncpg.PostgresError):
            await conn.execute("UPDATE public.phase16_operation_runs SET state='rollback_pending' WHERE operation_id=$1::uuid", op_id)

        # 3. Partial unique index + operation-scoped uniqueness + re-claim after rollback
        op_a = str(uuid.uuid4())
        op_b = str(uuid.uuid4())
        await conn.execute("INSERT INTO public.phase16_operation_runs (operation_id, state) VALUES ($1::uuid, 'seed_committed')", op_a)
        await conn.execute("INSERT INTO public.phase16_operation_runs (operation_id, state) VALUES ($1::uuid, 'seed_committed')", op_b)

        pk_test = str(uuid.uuid4())
        await conn.execute(
            "INSERT INTO public.phase16_seed_ledger (operation_id, table_name, record_pk, state) VALUES ($1::uuid, 'users', $2, 'active')",
            op_a, pk_test,
        )
        with pytest.raises(asyncpg.UniqueViolationError):
            await conn.execute(
                "INSERT INTO public.phase16_seed_ledger (operation_id, table_name, record_pk, state) VALUES ($1::uuid, 'users', $2, 'active')",
                op_b, pk_test,
            )
        await conn.execute("UPDATE public.phase16_seed_ledger SET state='rolled_back' WHERE operation_id=$1::uuid AND record_pk=$2", op_a, pk_test)
        await conn.execute(
            "INSERT INTO public.phase16_seed_ledger (operation_id, table_name, record_pk, state) VALUES ($1::uuid, 'users', $2, 'active')",
            op_b, pk_test,
        )

        # 4. ON DELETE RESTRICT on phase16_auth_compensation_queue
        comp_user = str(uuid.uuid4())
        await conn.execute(
            "INSERT INTO public.phase16_auth_compensation_queue (operation_id, auth_user_id, email, status) VALUES ($1::uuid, $2::uuid, 'comp@example.msgi.edu', 'pending_delete')",
            op_a, comp_user,
        )
        with pytest.raises(asyncpg.ForeignKeyViolationError):
            await conn.execute("DELETE FROM public.phase16_operation_runs WHERE operation_id=$1::uuid", op_a)

        # 5. Least-privilege grants: anon & authenticated cannot read phase16_seed_ledger
        async with conn.transaction():
            await conn.execute("SET LOCAL ROLE anon")
            with pytest.raises(asyncpg.InsufficientPrivilegeError):
                await conn.fetch("SELECT * FROM public.phase16_seed_ledger LIMIT 1")
        async with conn.transaction():
            await conn.execute("SET LOCAL ROLE authenticated")
            with pytest.raises(asyncpg.InsufficientPrivilegeError):
                await conn.fetch("SELECT * FROM public.phase16_seed_ledger LIMIT 1")
    finally:
        await conn.execute("DELETE FROM public.phase16_auth_compensation_queue")
        await conn.execute("DELETE FROM public.phase16_seed_ledger")
        await conn.execute("DELETE FROM public.phase16_operation_runs")
        await conn.close()
        await conn2.close()


@pytest.mark.asyncio
async def test_phase16_full_seed_rollback_compensation_and_unowned_protection(monkeypatch):
    dsn = _load_local_pg_dsn()
    conn = await asyncpg.connect(dsn)
    unowned_id = str(uuid.uuid4())
    dest = seeder.StagingDestination(
        environment="local_pg",
        supabase_url="http://local-auth-double",
        project_ref="local-test",
        db_host="127.0.0.1",
        db_port=5433,
        db_name="msgi_phase16_test",
        db_user="postgres",
        connection_mode="direct_local",
        ca_cert_path=ROOT_DIR,
    )

    async def _auth_insert(email: str, meta: dict) -> str:
        uid = str(uuid.uuid4())
        await conn.execute(
            "INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES ($1::uuid, $2, $3::jsonb)",
            uid, email, json.dumps(meta),
        )
        return uid

    try:
        # Ensure clean slate for synthetic test emails
        await conn.execute("DELETE FROM auth.users WHERE email LIKE $1", f"%{seeder.SYNTHETIC_DOMAIN}")

        # Insert pre-existing UNOWNED non-synthetic user in auth.users
        await conn.execute(
            """
            INSERT INTO auth.users (id, email, raw_user_meta_data)
            VALUES ($1::uuid, 'real.faculty@msgi.edu', '{"first_name":"Real","last_name":"Faculty","role":"faculty"}'::jsonb)
            """,
            unowned_id,
        )

        # 1. Read-only preflight
        preflight = await seeder.run_preflight(conn, dest=dest)
        assert preflight["schema_audit"]["auth_trigger_verified"] is True
        assert preflight["schema_audit"]["ledger_tables_present"] is True
        assert preflight["writes_executed"] == 0

        # 2. Provision synthetic users via Local Auth Test Double (triggers handle_new_auth_user!)
        op_id = str(uuid.uuid4())
        await conn.execute(
            "INSERT INTO public.phase16_operation_runs (operation_id, state) VALUES ($1::uuid, 'auth_provisioning')",
            op_id,
        )
        alias_map: Dict[str, str] = {}
        newly_created_auth = []
        for u in seeder.SYNTHETIC_USERS:
            uid = await _auth_insert(
                u["email"],
                {"first_name": u["first"], "last_name": u["last"], "role": u["role"], "is_verified": u["verified"]},
            )
            alias_map[u["alias"]] = uid
            newly_created_auth.append({"id": uid, "email": u["email"]})

        # 3. Seed database with ledger
        counts = await seeder.seed_database_with_ledger(
            conn=conn,
            uid_map=alias_map,
            newly_created_auth=newly_created_auth,
            operation_id=op_id,
        )
        assert counts["users"] == len(seeder.SYNTHETIC_USERS)
        assert counts["ledger_rows_written"] >= 80
        assert await conn.fetchval("SELECT state FROM public.phase16_operation_runs WHERE operation_id=$1::uuid", op_id) == "seed_committed"

        # 4. Rollback via Local Auth Test Double
        deleted_auth_ids = []
        monkeypatch.setattr(rb, "get_verified_auth_email_by_id", lambda _u, _k, _id, expected_public_email=None: expected_public_email)
        monkeypatch.setattr(rb, "delete_auth_user_via_admin", lambda _u, _k, user_id: deleted_auth_ids.append(user_id) or "deleted")

        res = await rb.rollback_single_operation(conn, op_id, "http://local-auth-double", "local-key")
        assert res["status"] == "rolled_back"
        assert await conn.fetchval("SELECT state FROM public.phase16_operation_runs WHERE operation_id=$1::uuid", op_id) == "rollback_completed"
        assert len(deleted_auth_ids) == len(seeder.SYNTHETIC_USERS)
        await conn.execute("DELETE FROM auth.users WHERE id = ANY($1::uuid[])", deleted_auth_ids)

        active_left = await conn.fetchval("SELECT count(*) FROM public.phase16_seed_ledger WHERE operation_id=$1::uuid AND state='active'", op_id)
        assert active_left == 0

        # 5. Repeated rollback is idempotent no-op
        res_repeat = await rb.rollback_single_operation(conn, op_id, "http://local-auth-double", "local-key")
        assert res_repeat["status"] == "noop"

        # 6. Crash-recovery simulation: stuck in rollback_pending with 0 active ledger rows & deleted comp rows
        op_crash = str(uuid.uuid4())
        await conn.execute("INSERT INTO public.phase16_operation_runs (operation_id, state) VALUES ($1::uuid, 'seed_committed')", op_crash)
        await conn.execute("UPDATE public.phase16_operation_runs SET state='rollback_pending' WHERE operation_id=$1::uuid", op_crash)
        res_crash = await rb.rollback_single_operation(conn, op_crash, "http://local-auth-double", "local-key")
        assert res_crash["status"] == "finalized_pending_rollback"
        assert await conn.fetchval("SELECT state FROM public.phase16_operation_runs WHERE operation_id=$1::uuid", op_crash) == "rollback_completed"

        # 7. Partial failure + Auth compensation queue lifecycle
        op_comp = str(uuid.uuid4())
        comp_uid = await _auth_insert("comp.test@example.msgi.edu", {"first_name": "Comp", "last_name": "Test", "role": "student"})
        await conn.execute("INSERT INTO public.phase16_operation_runs (operation_id, state) VALUES ($1::uuid, 'auth_provisioning')", op_comp)
        await conn.execute(
            "INSERT INTO public.phase16_auth_compensation_queue (operation_id, auth_user_id, email, status) VALUES ($1::uuid, $2::uuid, 'comp.test@example.msgi.edu', 'pending_delete')",
            op_comp, comp_uid,
        )
        await conn.execute("UPDATE public.phase16_operation_runs SET state='auth_compensation_pending' WHERE operation_id=$1::uuid", op_comp)
        await conn.execute("UPDATE public.phase16_auth_compensation_queue SET status='deleted', attempts=1 WHERE operation_id=$1::uuid", op_comp)
        await conn.execute("DELETE FROM auth.users WHERE id=$1::uuid", comp_uid)
        await conn.execute("UPDATE public.phase16_operation_runs SET state='auth_compensation_completed' WHERE operation_id=$1::uuid", op_comp)

        # 8. Unowned user MUST remain completely untouched!
        assert await conn.fetchval("SELECT count(*) FROM public.users WHERE id=$1::uuid", unowned_id) == 1
    finally:
        await conn.execute("DELETE FROM public.phase16_auth_compensation_queue")
        await conn.execute("DELETE FROM public.phase16_seed_ledger")
        await conn.execute("DELETE FROM public.phase16_operation_runs")
        await conn.execute("DELETE FROM auth.users WHERE email LIKE $1 OR id=$2::uuid", f"%{seeder.SYNTHETIC_DOMAIN}", unowned_id)
        await conn.close()
