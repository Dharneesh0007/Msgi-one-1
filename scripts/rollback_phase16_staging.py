"""
MSGI One — Phase 16 Operation-Scoped, Ledger-Backed Synthetic Staging Rollback
"""

import argparse
import asyncio
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
from urllib.parse import unquote, urlparse

import asyncpg

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from phase16_catalog import (  # noqa: E402
    compute_reverse_fk_order,
    fetch_positional_fks,
    fetch_table_primary_keys,
    quote_ident,
    quote_qualified_table,
    validate_single_column_pks,
)
from seed_phase16_staging import (  # noqa: E402
    ADVISORY_LOCK_KEY,
    REQUIRED_TABLES_ORDER,
    SYNTHETIC_DOMAIN,
    acquire_advisory_lock,
    build_strict_ssl_context,
    delete_auth_user_via_admin,
    load_env,
    release_advisory_lock,
    verify_staging_destination,
)

KNOWN_PUBLIC_TABLES = set(REQUIRED_TABLES_ORDER) | {
    "roles",
    "skills",
    "user_skills",
    "audit_logs",
    "admin_audit_logs",
    "agent_actions",
    "consent_records",
    "student_skills",
}


def get_verified_auth_email_by_id(
    supabase_url: str,
    service_key: str,
    user_id: str,
    expected_public_email: Optional[str] = None,
) -> Optional[str]:
    """
    Fetch the authoritative Auth user email by UUID from Supabase Auth Admin API.
    Returns None if Auth user is already deleted (404).
    Aborts if Auth email mismatches expected_public_email or is not synthetic.
    """
    url = f"{supabase_url}/auth/v1/admin/users/{user_id}"
    headers = {"apikey": service_key, "Authorization": f"Bearer {service_key}"}
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
    except urllib.error.HTTPError as he:
        if he.code == 404:
            return None
        raise RuntimeError(f"Auth Admin lookup failed for {user_id}: HTTP {he.code}") from he

    auth_email = (data.get("email") or "").strip().lower()
    if not auth_email or not auth_email.endswith(SYNTHETIC_DOMAIN):
        raise RuntimeError(f"AUTH_EMAIL_MISMATCH: Auth user {user_id} has non-synthetic email '{auth_email}'.")
    if expected_public_email and auth_email != expected_public_email.strip().lower():
        raise RuntimeError(
            f"AUTH_EMAIL_MISMATCH: Auth email '{auth_email}' does not match public.users '{expected_public_email}'."
        )
    return auth_email


async def load_active_ledger(
    conn: asyncpg.Connection, operation_id: Optional[str] = None
) -> Dict[str, List[Dict[str, str]]]:
    if operation_id:
        rows = await conn.fetch(
            """
            SELECT id::text, operation_id::text, table_name, record_pk, record_kind
            FROM public.phase16_seed_ledger
            WHERE state = 'active' AND operation_id = $1::uuid
            ORDER BY created_at DESC;
            """,
            operation_id,
        )
    else:
        rows = await conn.fetch(
            """
            SELECT id::text, operation_id::text, table_name, record_pk, record_kind
            FROM public.phase16_seed_ledger
            WHERE state = 'active'
            ORDER BY created_at DESC;
            """
        )
    grouped: Dict[str, List[Dict[str, str]]] = {}
    for r in rows:
        grouped.setdefault(r["table_name"], []).append(dict(r))
    return grouped


def _single_pk_col(pk_map: Dict[str, List[str]], table: str) -> str:
    cols = pk_map.get(table)
    if not cols or len(cols) != 1:
        raise RuntimeError(f"PK_COMPATIBILITY_ABORT: Expected single-column PK for '{table}', got {cols}.")
    return cols[0]


async def detect_external_references_from_fks(
    conn: asyncpg.Connection,
    ledger_by_table: Dict[str, List[Dict[str, str]]],
    fks: List[Dict[str, Any]],
    pk_map: Dict[str, List[str]],
) -> Dict[str, Any]:
    """
    Dynamically inspect EVERY incoming FK onto any Phase 16-owned table.
    Fails closed on unrecognised dependencies or unsupported composite PKs.
    """
    owned_pks_by_table: Dict[str, Set[str]] = {
        tbl: {row["record_pk"] for row in rows}
        for tbl, rows in ledger_by_table.items()
    }
    blockers: Dict[str, int] = {}
    unrecognised: List[str] = []

    for fk in fks:
        if fk.get("parent_schema", "public") != "public":
            continue
        parent = fk["parent_table"]
        child = fk["child_table"]
        if parent not in owned_pks_by_table or not owned_pks_by_table[parent]:
            continue
        if child not in KNOWN_PUBLIC_TABLES:
            unrecognised.append(f"{child}({','.join(fk['child_cols'])}) -> {parent}({','.join(fk['parent_cols'])})")
            continue
        if parent not in pk_map or child not in pk_map:
            unrecognised.append(f"MISSING_PK_METADATA:{child}->{parent}")
            continue

        parent_pk_col = _single_pk_col(pk_map, parent)
        child_pk_col = _single_pk_col(pk_map, child)
        parent_pks = sorted(owned_pks_by_table[parent])
        owned_child_pks = sorted(owned_pks_by_table.get(child, set()))

        child_tbl_sql = quote_qualified_table("public", child)
        parent_tbl_sql = quote_qualified_table("public", parent)
        child_pk_sql = quote_ident(child_pk_col)
        parent_pk_sql = quote_ident(parent_pk_col)

        join_cond = " AND ".join(
            f"c.{quote_ident(cc)}::text = p.{quote_ident(pc)}::text"
            for cc, pc in zip(fk["child_cols"], fk["parent_cols"])
        )
        sql = f"""
            SELECT count(*)
            FROM {child_tbl_sql} c
            JOIN {parent_tbl_sql} p ON {join_cond}
            WHERE p.{parent_pk_sql}::text = ANY($1::text[])
              AND NOT (c.{child_pk_sql}::text = ANY($2::text[]));
        """
        cnt = await conn.fetchval(sql, parent_pks, owned_child_pks)
        if cnt and int(cnt) > 0:
            cols_desc = ",".join(fk["child_cols"])
            key = f"{child}({cols_desc})->{parent}(on_delete={fk['del_rule']})"
            blockers[key] = int(cnt)

    return {"external_references": blockers, "unrecognised_dependencies": unrecognised}


async def finalize_pending_rollback_operation(conn: asyncpg.Connection, operation_id: str) -> bool:
    """
    Strictly verify that ALL work for an operation in rollback_pending is complete
    before transitioning rollback_pending -> rollback_completed inside a transaction.
    """
    async with conn.transaction():
        op_state = await conn.fetchval(
            "SELECT state FROM public.phase16_operation_runs WHERE operation_id = $1::uuid;",
            operation_id,
        )
        if op_state != "rollback_pending":
            raise RuntimeError(
                f"INVALID_FINALIZATION_STATE: Operation {operation_id} is in state '{op_state}', expected 'rollback_pending'."
            )

        active_cnt = await conn.fetchval(
            "SELECT count(*) FROM public.phase16_seed_ledger WHERE operation_id = $1::uuid AND state = 'active';",
            operation_id,
        )
        if active_cnt and int(active_cnt) > 0:
            raise RuntimeError(
                f"FINALIZATION_ABORT_ACTIVE_ROWS: Operation {operation_id} still has {active_cnt} active ledger rows."
            )

        unrolled_cnt = await conn.fetchval(
            "SELECT count(*) FROM public.phase16_seed_ledger WHERE operation_id = $1::uuid AND state != 'rolled_back';",
            operation_id,
        )
        if unrolled_cnt and int(unrolled_cnt) > 0:
            raise RuntimeError(
                f"FINALIZATION_ABORT_UNROLLED_ROWS: Operation {operation_id} has {unrolled_cnt} non-rolled_back rows."
            )

        pending_q = await conn.fetchval(
            "SELECT count(*) FROM public.phase16_auth_compensation_queue WHERE operation_id = $1::uuid AND status != 'deleted';",
            operation_id,
        )
        if pending_q and int(pending_q) > 0:
            raise RuntimeError(
                f"FINALIZATION_ABORT_PENDING_AUTH_QUEUE: Operation {operation_id} still has {pending_q} non-deleted queue items."
            )

        await conn.execute(
            "UPDATE public.phase16_operation_runs SET state = 'rollback_completed' WHERE operation_id = $1::uuid;",
            operation_id,
        )
    return True


async def rollback_single_operation(
    conn: asyncpg.Connection,
    operation_id: str,
    supabase_url: str,
    service_key: str,
) -> Dict[str, Any]:
    """Roll back one specific Phase 16 operation_id with full isolation."""
    ledger_by_table = await load_active_ledger(conn, operation_id=operation_id)
    if not ledger_by_table:
        op_state = await conn.fetchval(
            "SELECT state FROM public.phase16_operation_runs WHERE operation_id = $1::uuid;",
            operation_id,
        )
        if op_state == "rollback_pending":
            await finalize_pending_rollback_operation(conn, operation_id)
            return {"operation_id": operation_id, "status": "finalized_pending_rollback", "deleted": {}, "auth_deleted": 0, "auth_already_deleted": 0}
        return {"operation_id": operation_id, "status": "noop", "deleted": {}, "auth_deleted": 0, "auth_already_deleted": 0}

    pk_map = await fetch_table_primary_keys(conn)
    fks = await fetch_positional_fks(conn)
    reverse_tables = compute_reverse_fk_order(REQUIRED_TABLES_ORDER, fks)

    # 1. Verify complete deletion-plan coverage (never silently omit any active ledger table)
    active_tables = set(ledger_by_table.keys())
    unplanned = active_tables - {"auth.users"} - set(reverse_tables)
    if unplanned:
        raise RuntimeError(f"ROLLBACK_ABORT_UNPLANNED_TABLES: Active ledger tables not in deletion plan: {sorted(unplanned)}")

    # 2. Verify single-column PK compatibility for all active public tables
    validate_single_column_pks(pk_map, sorted(active_tables - {"auth.users"}))

    # 3. Verify external references & unrecognised dependencies
    dep_check = await detect_external_references_from_fks(conn, ledger_by_table, fks, pk_map)
    if dep_check["unrecognised_dependencies"]:
        raise RuntimeError(f"ROLLBACK_ABORT_UNRECOGNISED_DEPENDENCY: {dep_check['unrecognised_dependencies']}")
    if dep_check["external_references"]:
        raise RuntimeError(f"ROLLBACK_BLOCKED_EXTERNAL_REFERENCES: {dep_check['external_references']}")

    # 4. Resolve & validate actual Auth emails BEFORE deleting public.users
    verified_auth_entries: List[Dict[str, str]] = []
    for ar in ledger_by_table.get("auth.users", []):
        uid = ar["record_pk"]
        pub_email = await conn.fetchval("SELECT email FROM public.users WHERE id = $1::uuid;", uid)
        auth_email = get_verified_auth_email_by_id(supabase_url, service_key, uid, expected_public_email=pub_email)
        verified_auth_entries.append(
            {
                "id": uid,
                "email": auth_email or (pub_email or ""),
                "already_deleted": "1" if auth_email is None else "0",
            }
        )

    deleted_counts: Dict[str, int] = {}
    async with conn.transaction():
        await conn.execute(
            "UPDATE public.phase16_operation_runs SET state = 'rollback_pending' WHERE operation_id = $1::uuid;",
            operation_id,
        )

        for tbl in reverse_tables:
            rows = ledger_by_table.get(tbl, [])
            if not rows:
                continue
            pks = [r["record_pk"] for r in rows]
            pk_col = _single_pk_col(pk_map, tbl)
            tbl_sql = quote_qualified_table("public", tbl)
            pk_sql = quote_ident(pk_col)

            res = await conn.execute(f"DELETE FROM {tbl_sql} WHERE {pk_sql}::text = ANY($1::text[]);", pks)
            deleted = int(res.split()[-1])
            if deleted != len(pks):
                raise RuntimeError(f"ROLLBACK_ROW_COUNT_MISMATCH: Expected {len(pks)} deletes on {tbl}, got {deleted}.")
            deleted_counts[tbl] = deleted

            await conn.execute(
                """
                UPDATE public.phase16_seed_ledger
                SET state = 'rolled_back'
                WHERE operation_id = $1::uuid AND table_name = $2 AND record_pk = ANY($3::text[]) AND state = 'active';
                """,
                operation_id,
                tbl,
                pks,
            )

        for entry in verified_auth_entries:
            if not entry["email"]:
                raise RuntimeError(f"AUTH_EMAIL_MISSING: Cannot queue Auth user {entry['id']} without verified email.")
            await conn.execute(
                """
                INSERT INTO public.phase16_auth_compensation_queue (operation_id, auth_user_id, email, status)
                VALUES ($1::uuid, $2::uuid, $3, 'pending_delete')
                ON CONFLICT (auth_user_id) DO UPDATE SET status = 'pending_delete';
                """,
                operation_id,
                entry["id"],
                entry["email"],
            )

    # 5. Delete Auth users via Supabase Auth Admin API
    auth_deleted = 0
    auth_already_deleted = 0
    auth_errors: List[str] = []
    for entry in verified_auth_entries:
        uid = entry["id"]
        try:
            outcome = "already_deleted" if entry["already_deleted"] == "1" else delete_auth_user_via_admin(supabase_url, service_key, uid)
            if outcome == "already_deleted":
                auth_already_deleted += 1
            else:
                auth_deleted += 1
            await conn.execute(
                "UPDATE public.phase16_auth_compensation_queue SET status = 'deleted', attempts = attempts + 1 WHERE auth_user_id = $1::uuid;",
                uid,
            )
            await conn.execute(
                "UPDATE public.phase16_seed_ledger SET state = 'rolled_back' WHERE operation_id = $1::uuid AND table_name = 'auth.users' AND record_pk = $2 AND state = 'active';",
                operation_id,
                uid,
            )
        except Exception as exc:
            auth_errors.append(f"{uid}: {exc}")
            await conn.execute(
                "UPDATE public.phase16_auth_compensation_queue SET status = 'failed', attempts = attempts + 1, last_error = $2 WHERE auth_user_id = $1::uuid;",
                uid,
                str(exc)[:500],
            )

    if auth_errors:
        raise RuntimeError(f"ROLLBACK_PARTIAL_AUTH_FAILURE: {auth_errors}")

    # 6. Strict finalization check before rollback_completed
    await finalize_pending_rollback_operation(conn, operation_id)
    return {
        "operation_id": operation_id,
        "status": "rolled_back",
        "deleted": deleted_counts,
        "auth_deleted": auth_deleted,
        "auth_already_deleted": auth_already_deleted,
    }


async def execute_durable_rollback(
    conn: asyncpg.Connection,
    supabase_url: str,
    service_key: str,
    operation_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Roll back either one explicit operation_id or each active/pending operation independently."""
    if operation_id:
        return await rollback_single_operation(conn, operation_id, supabase_url, service_key)

    op_rows = await conn.fetch(
        """
        SELECT DISTINCT operation_id::text AS operation_id
        FROM public.phase16_operation_runs
        WHERE state IN ('seed_committed', 'rollback_pending')
        ORDER BY operation_id;
        """
    )
    if not op_rows:
        return {"status": "noop", "operations": [], "deleted": {}, "auth_deleted": 0, "auth_already_deleted": 0}

    results: List[Dict[str, Any]] = []
    for row in op_rows:
        results.append(await rollback_single_operation(conn, row["operation_id"], supabase_url, service_key))
    return {"status": "completed", "operations": results}


async def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 16 operation-scoped ledger rollback.")
    parser.add_argument("--confirm-staging-rollback", action="store_true", help="Execute rollback.")
    parser.add_argument("--operation-id", type=str, default=None, help="Optional single operation_id to roll back.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    load_env(repo_root / "services" / "api" / ".env")
    dest = verify_staging_destination(require_service_role_key=args.confirm_staging_rollback)
    ssl_ctx = build_strict_ssl_context(dest.ca_cert_path)

    db_url = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://", 1)
    parsed = urlparse(db_url)
    conn = await asyncpg.connect(
        user=dest.db_user,
        password=unquote(parsed.password or ""),
        database=dest.db_name,
        host=dest.db_host,
        port=dest.db_port,
        ssl=ssl_ctx,
        statement_cache_size=0,
    )
    try:
        ledger_exists = await conn.fetchval(
            "SELECT EXISTS (SELECT 1 FROM pg_tables WHERE schemaname = 'public' AND tablename = 'phase16_seed_ledger');"
        )
        if not ledger_exists:
            print(
                json.dumps(
                    {
                        "rollback_preflight": {
                            "destination": {"environment": dest.environment, "project_ref": dest.project_ref},
                            "ledger_table_present": False,
                            "owned_records": 0,
                            "writes_executed": 0,
                        }
                    },
                    indent=2,
                )
            )
            if args.confirm_staging_rollback:
                raise RuntimeError("PREFLIGHT_ABORT: public.phase16_seed_ledger table is not present.")
            print("DRY RUN COMPLETE: Ledger table not yet migrated; 0 records eligible.")
            return

        ledger_by_table = await load_active_ledger(conn, operation_id=args.operation_id)
        pk_map = await fetch_table_primary_keys(conn)
        fks = await fetch_positional_fks(conn)
        reverse_order = compute_reverse_fk_order(REQUIRED_TABLES_ORDER, fks)
        dep_check = await detect_external_references_from_fks(conn, ledger_by_table, fks, pk_map)
        print(
            json.dumps(
                {
                    "rollback_preflight": {
                        "destination": {"environment": dest.environment, "project_ref": dest.project_ref},
                        "operation_id_filter": args.operation_id,
                        "ledger_table_present": True,
                        "owned_counts": {k: len(v) for k, v in ledger_by_table.items()},
                        "external_references": dep_check["external_references"],
                        "unrecognised_dependencies": dep_check["unrecognised_dependencies"],
                        "reverse_fk_order": reverse_order,
                        "writes_executed": 0,
                    }
                },
                indent=2,
            )
        )
        if not args.confirm_staging_rollback:
            print("DRY RUN COMPLETE: Zero writes performed.")
            return

        if not await acquire_advisory_lock(conn):
            raise RuntimeError(f"CONCURRENCY_ABORT: Advisory lock {ADVISORY_LOCK_KEY} already held.")
        try:
            res = await execute_durable_rollback(
                conn, dest.supabase_url, os.environ["SUPABASE_SERVICE_ROLE_KEY"], operation_id=args.operation_id
            )
            print(json.dumps({"rollback_result": res}, indent=2))
        finally:
            await release_advisory_lock(conn)
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
