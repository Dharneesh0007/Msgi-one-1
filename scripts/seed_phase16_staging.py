"""
MSGI One — Phase 16 Crash-Safe, Authoritative State-Machine Staging Seeder
"""

import argparse
import asyncio
import json
import os
import secrets
import ssl
import sys
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import unquote, urlparse

import asyncpg

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from phase16_catalog import (  # noqa: E402
    compute_reverse_fk_order,
    fetch_positional_fks,
    fetch_table_primary_keys,
    validate_single_column_pks,
)

SYNTHETIC_DOMAIN = "@example.msgi.edu"
EXPECTED_STAGING_PROJECT_REF = "mwoteosgwhkbcuwrccii"
APPROVED_POOLER_HOSTS = {"aws-1-ap-southeast-1.pooler.supabase.com"}
APPROVED_PORTS = {5432, 6543}
ADVISORY_LOCK_KEY = 16001600
COMPENSATION_JOURNAL_NAME = "phase16_auth_compensation_pending.json"

REQUIRED_TABLES_ORDER = [
    "users",
    "user_roles",
    "user_preferences",
    "student_profiles",
    "alumni_profiles",
    "faculty_profiles",
    "recruiter_profiles",
    "alumni_chapters",
    "alumni_locations",
    "mentor_profiles",
    "mentor_requests",
    "jobs",
    "job_applications",
    "events",
    "event_registrations",
    "career_role_skills",
    "learning_resources",
    "course_enrollments",
    "communities",
    "community_memberships",
    "projects",
    "project_members",
    "startups",
    "startup_connection_requests",
    "impact_programmes",
    "volunteer_interests",
    "verification_requests",
    "notifications",
    "agent_runs",
    "approval_requests",
]

SYNTHETIC_USERS = [
    {"alias": "student_1", "email": f"alex.rivera{SYNTHETIC_DOMAIN}", "first": "Alex", "last": "Rivera", "role": "student", "verified": True},
    {"alias": "student_2", "email": f"priya.nair{SYNTHETIC_DOMAIN}", "first": "Priya", "last": "Nair", "role": "student", "verified": True},
    {"alias": "student_3", "email": f"lucas.vance{SYNTHETIC_DOMAIN}", "first": "Lucas", "last": "Vance", "role": "student", "verified": True},
    {"alias": "alumni_1", "email": f"kenji.sato{SYNTHETIC_DOMAIN}", "first": "Kenji", "last": "Sato", "role": "alumni", "verified": True},
    {"alias": "alumni_2", "email": f"ananya.sharma{SYNTHETIC_DOMAIN}", "first": "Ananya", "last": "Sharma", "role": "alumni", "verified": True},
    {"alias": "alumni_3", "email": f"david.chen{SYNTHETIC_DOMAIN}", "first": "David", "last": "Chen", "role": "alumni", "verified": True},
    {"alias": "candidate_1", "email": f"maya.patel{SYNTHETIC_DOMAIN}", "first": "Maya", "last": "Patel", "role": "alumni", "verified": False},
    {"alias": "faculty_1", "email": f"robert.zhang{SYNTHETIC_DOMAIN}", "first": "Robert", "last": "Zhang", "role": "faculty", "verified": True},
    {"alias": "recruiter_1", "email": f"elena.rostova{SYNTHETIC_DOMAIN}", "first": "Elena", "last": "Rostova", "role": "recruiter", "verified": True},
    {"alias": "admin_1", "email": f"sarah.jenkins{SYNTHETIC_DOMAIN}", "first": "Sarah", "last": "Jenkins", "role": "admin", "verified": True},
]

ROLE_SKILLS_SPEC = [
    ("ai_engineer", "AI Engineer", "Python", "Advanced", 5),
    ("ai_engineer", "AI Engineer", "PyTorch", "Intermediate", 4),
    ("ai_engineer", "AI Engineer", "FastAPI", "Intermediate", 4),
    ("cloud_architect", "Cloud Architect", "Docker", "Advanced", 5),
    ("cloud_architect", "Cloud Architect", "Kubernetes", "Advanced", 5),
]

LEARNING_RESOURCES_SPEC = [
    ("res-p16-fastapi", "FastAPI Microservices (Synthetic)", "MSGI Academy", "FastAPI", "Intermediate", 10.0),
    ("res-p16-pytorch", "Deep Learning with PyTorch (Synthetic)", "MSGI Academy", "PyTorch", "Advanced", 20.0),
    ("res-p16-docker", "Docker & Kubernetes Foundations (Synthetic)", "MSGI Academy", "Docker", "Intermediate", 14.0),
]

CHAPTERS_SPEC = [
    ("MSGI Tokyo Synthetic Chapter", "Tokyo", "Japan", "APAC", "alumni_1", "Synthetic APAC engineering chapter."),
    ("MSGI London Synthetic Chapter", "London", "United Kingdom", "Europe", "alumni_2", "Synthetic European alumni chapter."),
    ("MSGI Bengaluru Synthetic Chapter", "Bengaluru", "India", "South Asia", "alumni_3", "Synthetic South Asia alumni chapter."),
]


@dataclass(frozen=True)
class StagingDestination:
    environment: str
    supabase_url: str
    project_ref: str
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    connection_mode: str
    ca_cert_path: Path


def load_env(env_path: Path, override: bool = False) -> None:
    if not env_path.exists():
        raise FileNotFoundError(f"Missing env file: {env_path}")
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        key, val = k.strip(), v.strip().strip('"').strip("'")
        if override or key not in os.environ:
            os.environ[key] = val


def verify_staging_destination(
    env: Optional[Dict[str, str]] = None,
    ca_cert_path: Optional[Path] = None,
    require_service_role_key: bool = True,
) -> StagingDestination:
    """Strictly verify staging environment, exact URL host, exact DB host/user/port/name, and CA cert."""
    cfg = env if env is not None else os.environ
    environment = cfg.get("ENVIRONMENT", "").strip().lower()
    if environment != "staging":
        raise RuntimeError(f"DESTINATION_ABORT: ENVIRONMENT must be 'staging' (got '{environment or '<unset>'}').")

    supabase_url = cfg.get("SUPABASE_URL", "").strip()
    database_url = cfg.get("DATABASE_URL", "").strip()
    if not supabase_url or not database_url:
        raise RuntimeError("DESTINATION_ABORT: SUPABASE_URL and DATABASE_URL are required.")
    if require_service_role_key and not cfg.get("SUPABASE_SERVICE_ROLE_KEY", "").strip():
        raise RuntimeError("DESTINATION_ABORT: SUPABASE_SERVICE_ROLE_KEY is required.")

    expected_ref = cfg.get("EXPECTED_STAGING_PROJECT_REF", EXPECTED_STAGING_PROJECT_REF).strip()
    expected_supa_host = f"{expected_ref}.supabase.co"
    supa_parsed = urlparse(supabase_url)
    if supa_parsed.scheme != "https" or supa_parsed.hostname != expected_supa_host or supa_parsed.port not in (None, 443):
        raise RuntimeError(f"DESTINATION_ABORT: SUPABASE_URL must match https://{expected_supa_host}.")

    db_clean = database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
    db_parsed = urlparse(db_clean)
    db_host = (db_parsed.hostname or "").lower()
    db_user = unquote(db_parsed.username or "")
    db_name = db_parsed.path.lstrip("/")
    db_port = db_parsed.port

    if db_port not in APPROVED_PORTS:
        raise RuntimeError(f"DESTINATION_ABORT: Unapproved database port '{db_port}'; expected {sorted(APPROVED_PORTS)}.")
    if db_name != "postgres":
        raise RuntimeError(f"DESTINATION_ABORT: Expected database 'postgres', got '{db_name or '<unset>'}'.")

    expected_direct_host = f"db.{expected_ref}.supabase.co"
    if db_host in APPROVED_POOLER_HOSTS:
        if db_port not in APPROVED_PORTS or db_user != f"postgres.{expected_ref}":
            raise RuntimeError("DESTINATION_ABORT: Pooler connection requires approved port and exact project-scoped username.")
        conn_mode = "pooler"
    elif db_host == expected_direct_host:
        if db_port != 5432 or db_user != "postgres":
            raise RuntimeError("DESTINATION_ABORT: Direct connection requires port 5432 and username 'postgres'.")
        conn_mode = "direct"
    else:
        raise RuntimeError(f"DESTINATION_ABORT: Unapproved database host '{db_host}'.")

    repo_root = Path(__file__).resolve().parent.parent
    cert_path = ca_cert_path or (repo_root / "services" / "api" / "certs" / "prod-ca-2021.crt")
    if not cert_path.exists() or cert_path.stat().st_size == 0:
        raise RuntimeError(f"DESTINATION_ABORT: Missing or empty SSL CA certificate at {cert_path}.")

    return StagingDestination(
        environment=environment,
        supabase_url=f"https://{expected_supa_host}",
        project_ref=expected_ref,
        db_host=db_host,
        db_port=db_port,
        db_name=db_name,
        db_user=db_user,
        connection_mode=conn_mode,
        ca_cert_path=cert_path,
    )


def build_strict_ssl_context(ca_cert_path: Path) -> ssl.SSLContext:
    ctx = ssl.create_default_context(cafile=str(ca_cert_path))
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    return ctx


def generate_ephemeral_password() -> str:
    """Generate a per-account high-entropy CSPRNG password; never logged or stored."""
    return f"Msgi!{secrets.token_urlsafe(24)}9a"


def _write_json_durable(path: Path, payload: Dict[str, Any]) -> None:
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def list_auth_users_by_email(supabase_url: str, service_key: str) -> Dict[str, str]:
    admin_url = f"{supabase_url}/auth/v1/admin/users"
    headers = {"apikey": service_key, "Authorization": f"Bearer {service_key}"}
    found: Dict[str, str] = {}
    page = 1
    while True:
        req = urllib.request.Request(f"{admin_url}?page={page}&per_page=200", headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            users = json.loads(resp.read().decode()).get("users", [])
        if not users:
            break
        for u in users:
            em = (u.get("email") or "").lower()
            if em:
                found[em] = u["id"]
        if len(users) < 200:
            break
        page += 1
    return found


def create_auth_user_via_admin(supabase_url: str, service_key: str, email: str, metadata: dict) -> str:
    if not email.endswith(SYNTHETIC_DOMAIN):
        raise ValueError(f"Refusing non-synthetic email: {email}")
    admin_url = f"{supabase_url}/auth/v1/admin/users"
    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "email": email,
        "password": generate_ephemeral_password(),
        "email_confirm": True,
        "user_metadata": metadata,
        "app_metadata": {
            "provider": "email",
            "providers": ["email"],
            "roles": [metadata.get("requested_role", "student")],
        },
    }
    req = urllib.request.Request(admin_url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())["id"]
    except urllib.error.HTTPError as he:
        raise RuntimeError(f"Auth Admin create failed for {email}: HTTP {he.code}") from he


def delete_auth_user_via_admin(supabase_url: str, service_key: str, user_id: str) -> str:
    """Delete an Auth user via Admin API. Returns 'deleted' or 'already_deleted'."""
    url = f"{supabase_url}/auth/v1/admin/users/{user_id}"
    headers = {"apikey": service_key, "Authorization": f"Bearer {service_key}"}
    req = urllib.request.Request(url, headers=headers, method="DELETE")
    try:
        with urllib.request.urlopen(req, timeout=15):
            return "deleted"
    except urllib.error.HTTPError as he:
        if he.code == 404:
            return "already_deleted"
        raise RuntimeError(f"Auth Admin delete failed for {user_id}: HTTP {he.code}") from he


async def recover_or_verify_pending_journal(
    conn: asyncpg.Connection,
    supabase_url: str,
    service_key: str,
    journal_path: Path,
) -> Dict[str, Any]:
    """
    Authoritative recovery check before seeding:
      - Never deletes an Auth user solely because it appears in a local JSON journal.
      - Verifies operation commit state in PostgreSQL (phase16_operation_runs / phase16_seed_ledger).
      - If DB seed committed, clears stale local journal without deleting Auth users.
      - If DB seed did NOT commit, resolves any in-flight creating_email and runs verified Auth compensation.
    """
    if not journal_path.exists():
        return {"status": "clean"}

    data = json.loads(journal_path.read_text(encoding="utf-8"))
    op_id = data.get("operation_id")
    pending: List[Dict[str, str]] = list(data.get("pending", []))
    creating_email: Optional[str] = data.get("creating_email")

    if op_id:
        op_state = await conn.fetchval(
            "SELECT state FROM public.phase16_operation_runs WHERE operation_id = $1::uuid;",
            op_id,
        )
        ledger_cnt = await conn.fetchval(
            "SELECT count(*) FROM public.phase16_seed_ledger WHERE operation_id = $1::uuid AND state = 'active';",
            op_id,
        )
        if op_state == "seed_committed" or (ledger_cnt and int(ledger_cnt) > 0):
            journal_path.unlink()
            return {"status": "stale_journal_cleared", "operation_id": op_id}

    if creating_email:
        existing = list_auth_users_by_email(supabase_url, service_key)
        if creating_email.lower() in existing:
            cid = existing[creating_email.lower()]
            if not any(p["id"] == cid for p in pending):
                pending.append({"operation_id": op_id or "", "id": cid, "email": creating_email})

    if not pending:
        journal_path.unlink()
        return {"status": "empty_journal_cleared"}

    if op_id:
        await conn.execute(
            """
            INSERT INTO public.phase16_operation_runs (operation_id, state)
            VALUES ($1::uuid, 'auth_provisioning')
            ON CONFLICT (operation_id) DO NOTHING;
            """,
            op_id,
        )
        await conn.execute(
            """
            UPDATE public.phase16_operation_runs
            SET state = 'auth_compensation_pending'
            WHERE operation_id = $1::uuid;
            """,
            op_id,
        )

    res = compensate_auth_users(supabase_url, service_key, pending, journal_path=journal_path)
    if op_id:
        await conn.execute(
            """
            UPDATE public.phase16_operation_runs
            SET state = 'auth_compensation_completed'
            WHERE operation_id = $1::uuid;
            """,
            op_id,
        )
    return {"status": "compensated_incomplete_run", "details": res}


def compensate_auth_users(
    supabase_url: str,
    service_key: str,
    pending_items: List[Dict[str, str]],
    journal_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Strictly compensate newly created Auth users and verify each deletion; never discard failures."""
    deleted: List[str] = []
    already_deleted: List[str] = []
    remaining: List[Dict[str, str]] = []
    errors: List[str] = []

    for item in pending_items:
        uid = item["id"]
        try:
            outcome = delete_auth_user_via_admin(supabase_url, service_key, uid)
            if outcome == "already_deleted":
                already_deleted.append(uid)
            else:
                deleted.append(uid)
        except Exception as exc:
            remaining.append(item)
            errors.append(f"{item.get('email', uid)}: {exc}")

    if journal_path is not None:
        if remaining:
            op_id = remaining[0].get("operation_id")
            _write_json_durable(journal_path, {"operation_id": op_id, "pending": remaining, "errors": errors})
        elif journal_path.exists():
            journal_path.unlink()

    if errors:
        raise RuntimeError(f"AUTH_COMPENSATION_INCOMPLETE: {errors}")

    return {"deleted": deleted, "already_deleted": already_deleted, "remaining": 0}


def provision_auth_users(
    supabase_url: str,
    service_key: str,
    ledger_owned_auth_ids: Set[str],
    operation_id: str,
    journal_path: Optional[Path] = None,
) -> Tuple[Dict[str, str], List[Dict[str, str]], List[Dict[str, str]]]:
    """Provision synthetic Auth users; abort on unowned pre-existing accounts and journal intent before creation."""
    if journal_path is not None and journal_path.exists():
        raise RuntimeError(f"PENDING_COMPENSATION_ABORT: Unresolved journal exists at {journal_path.name}.")

    existing = list_auth_users_by_email(supabase_url, service_key)
    uid_map: Dict[str, str] = {}
    newly_created: List[Dict[str, str]] = []
    reused_owned: List[Dict[str, str]] = []

    for u in SYNTHETIC_USERS:
        em = u["email"].lower()
        if em in existing:
            existing_id = existing[em]
            if existing_id not in ledger_owned_auth_ids:
                raise RuntimeError(
                    f"PREEXISTING_UNOWNED_ACCOUNT: Reserved email {u['email']} already exists without Phase 16 ledger ownership."
                )
            uid_map[u["alias"]] = existing_id
            reused_owned.append({"alias": u["alias"], "id": existing_id, "email": u["email"]})

    try:
        for u in SYNTHETIC_USERS:
            if u["alias"] in uid_map:
                continue
            if journal_path is not None:
                _write_json_durable(
                    journal_path,
                    {"operation_id": operation_id, "creating_email": u["email"], "pending": newly_created},
                )
            meta = {
                "first_name": u["first"],
                "last_name": u["last"],
                "requested_role": "faculty" if u["role"] == "admin" else u["role"],
            }
            uid = create_auth_user_via_admin(supabase_url, service_key, u["email"], meta)
            entry = {"operation_id": operation_id, "alias": u["alias"], "id": uid, "email": u["email"]}
            uid_map[u["alias"]] = uid
            newly_created.append(entry)
            if journal_path is not None:
                _write_json_durable(journal_path, {"operation_id": operation_id, "pending": newly_created})
    except Exception:
        compensate_auth_users(supabase_url, service_key, newly_created, journal_path=journal_path)
        raise

    return uid_map, newly_created, reused_owned


async def acquire_advisory_lock(conn: asyncpg.Connection) -> bool:
    return bool(await conn.fetchval("SELECT pg_try_advisory_lock($1);", ADVISORY_LOCK_KEY))


async def release_advisory_lock(conn: asyncpg.Connection) -> None:
    await conn.execute("SELECT pg_advisory_unlock($1);", ADVISORY_LOCK_KEY)


async def run_preflight(
    conn: asyncpg.Connection,
    dest: StagingDestination,
    service_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Genuine read-only preflight inspection. Zero writes."""
    existing_tables = {
        r["tablename"]
        for r in await conn.fetch("SELECT tablename FROM pg_tables WHERE schemaname = 'public';")
    }
    missing_tables = [t for t in REQUIRED_TABLES_ORDER if t not in existing_tables]
    if missing_tables:
        raise RuntimeError(f"PREFLIGHT_ABORT: Missing required tables: {missing_tables}")

    col_count = await conn.fetchval(
        "SELECT count(*) FROM information_schema.columns WHERE table_schema = 'public' AND table_name = ANY($1::text[]);",
        REQUIRED_TABLES_ORDER,
    )
    pk_map = await fetch_table_primary_keys(conn)
    validate_single_column_pks(pk_map, REQUIRED_TABLES_ORDER)
    fks = await fetch_positional_fks(conn)
    reverse_order = compute_reverse_fk_order(REQUIRED_TABLES_ORDER, fks)

    trig_rows = await conn.fetch(
        """
        SELECT tgname, p.proname
        FROM pg_trigger t
        JOIN pg_proc p ON p.oid = t.tgfoid
        WHERE NOT t.tgisinternal AND tgname = 'on_auth_user_created';
        """
    )
    trigger_ok = any(r["tgname"] == "on_auth_user_created" and r["proname"] == "handle_new_auth_user" for r in trig_rows)

    ledger_present = all(
        t in existing_tables for t in ("phase16_operation_runs", "phase16_seed_ledger", "phase16_auth_compensation_queue")
    )
    owned_auth_ids: Set[str] = set()
    owned_records_count = 0
    if ledger_present:
        l_rows = await conn.fetch(
            "SELECT table_name, record_pk, record_kind FROM public.phase16_seed_ledger WHERE state = 'active';"
        )
        owned_records_count = len(l_rows)
        owned_auth_ids = {r["record_pk"] for r in l_rows if r["record_kind"] == "auth_user"}

    synthetic_emails = {u["email"].lower() for u in SYNTHETIC_USERS}
    public_users = await conn.fetch("SELECT id::text, email FROM public.users;")
    real_users = [r for r in public_users if r["email"].lower() not in synthetic_emails]
    conflicting_public = [
        r["email"] for r in public_users if r["email"].lower() in synthetic_emails and r["id"] not in owned_auth_ids
    ]

    auth_status: Any = "UNKNOWN"
    if service_key:
        auth_by_email = list_auth_users_by_email(dest.supabase_url, service_key)
        auth_status = {
            "total_auth_users": len(auth_by_email),
            "conflicting_unowned_auth": [
                em for em in synthetic_emails if em in auth_by_email and auth_by_email[em] not in owned_auth_ids
            ],
        }

    lock_busy = await conn.fetchval(
        "SELECT EXISTS (SELECT 1 FROM pg_locks WHERE locktype = 'advisory' AND objid = $1);",
        ADVISORY_LOCK_KEY,
    )

    return {
        "destination": {
            "environment": dest.environment,
            "project_ref": dest.project_ref,
            "connection_mode": dest.connection_mode,
            "db_host": dest.db_host,
            "db_port": dest.db_port,
            "db_name": dest.db_name,
            "ssl_verified": True,
        },
        "schema_audit": {
            "required_tables_verified": len(REQUIRED_TABLES_ORDER),
            "columns_inspected": int(col_count),
            "primary_keys_inspected": len(pk_map),
            "positional_foreign_keys_inspected": len(fks),
            "cascade_fk_count": sum(1 for f in fks if f["del_rule"] == "c"),
            "auth_trigger_verified": trigger_ok,
            "ledger_tables_present": ledger_present,
        },
        "ownership_and_conflicts": {
            "real_users_untouched": len(real_users),
            "ledger_owned_records": owned_records_count,
            "conflicting_unowned_public_users": conflicting_public,
            "auth_inspection": auth_status,
            "advisory_lock_currently_held": bool(lock_busy),
        },
        "computed_reverse_fk_order_count": len(reverse_order),
        "writes_executed": 0,
    }


async def _record_ledger_row(
    conn: asyncpg.Connection,
    operation_id: str,
    table_name: str,
    record_pk: str,
    record_kind: str = "domain",
) -> None:
    await conn.execute(
        """
        INSERT INTO public.phase16_seed_ledger (operation_id, table_name, record_pk, record_kind, state)
        VALUES ($1::uuid, $2, $3, $4, 'active')
        ON CONFLICT (operation_id, table_name, record_pk) DO NOTHING;
        """,
        operation_id,
        table_name,
        record_pk,
        record_kind,
    )


async def verify_and_record_trigger_rows(
    conn: asyncpg.Connection,
    operation_id: str,
    uid: str,
    expected_email: str,
) -> None:
    """
    Strictly verify every Auth-trigger-created row (public.users, user_preferences, user_roles)
    exists and belongs to the exact Auth user before recording it in phase16_seed_ledger.
    Aborts the entire transaction if any expected row is missing or inconsistent.
    """
    user_row = await conn.fetchrow(
        "SELECT id::text, email FROM public.users WHERE id = $1::uuid;", uid
    )
    if not user_row or user_row["email"].lower() != expected_email.lower():
        raise RuntimeError(
            f"TRIGGER_ROW_VERIFICATION_FAILED: public.users row missing or mismatched for {expected_email}."
        )

    pref_id = await conn.fetchval(
        "SELECT id::text FROM public.user_preferences WHERE user_id = $1::uuid;", uid
    )
    if not pref_id:
        raise RuntimeError(
            f"TRIGGER_ROW_VERIFICATION_FAILED: public.user_preferences row missing for {expected_email}."
        )

    ur_id = await conn.fetchval(
        "SELECT id::text FROM public.user_roles WHERE user_id = $1::uuid AND role_id = 'student';", uid
    )
    if not ur_id:
        raise RuntimeError(
            f"TRIGGER_ROW_VERIFICATION_FAILED: default student user_roles row missing for {expected_email}."
        )

    await _record_ledger_row(conn, operation_id, "auth.users", uid, "auth_user")
    await _record_ledger_row(conn, operation_id, "users", uid, "trigger_row")
    await _record_ledger_row(conn, operation_id, "user_preferences", pref_id, "trigger_row")
    await _record_ledger_row(conn, operation_id, "user_roles", ur_id, "trigger_row")


async def seed_database_with_ledger(
    conn: asyncpg.Connection,
    uid_map: Dict[str, str],
    newly_created_auth: List[Dict[str, str]],
    operation_id: str,
) -> Dict[str, int]:
    """Insert synthetic domain records + verified trigger & ledger rows inside ONE transaction."""
    new_auth_ids = {item["id"] for item in newly_created_auth}
    counts: Dict[str, int] = {}

    async with conn.transaction():
        await conn.execute(
            """
            INSERT INTO public.phase16_operation_runs (operation_id, state)
            VALUES ($1::uuid, 'auth_provisioning')
            ON CONFLICT (operation_id) DO NOTHING;
            """,
            operation_id,
        )

        for u in SYNTHETIC_USERS:
            uid = uid_map[u["alias"]]
            if uid in new_auth_ids:
                await verify_and_record_trigger_rows(conn, operation_id, uid, u["email"])
                counts["users"] = counts.get("users", 0) + 1
                if u["verified"]:
                    await conn.execute(
                        "UPDATE public.users SET is_verified = true WHERE id = $1::uuid AND email = $2;",
                        uid,
                        u["email"],
                    )
            if u["role"] != "student":
                ur_id = await conn.fetchval(
                    """
                    INSERT INTO public.user_roles (user_id, role_id)
                    VALUES ($1::uuid, $2)
                    ON CONFLICT (user_id, role_id) DO NOTHING
                    RETURNING id::text;
                    """,
                    uid,
                    u["role"],
                )
                if ur_id:
                    await _record_ledger_row(conn, operation_id, "user_roles", ur_id)

        for alias, roll, ey, gy, dept, prog, cgpa in [
            ("student_1", "MSGI-SYN-2022-CS-001", 2022, 2026, "Computer Science", "B.Tech Computer Science", 8.9),
            ("student_2", "MSGI-SYN-2023-AI-002", 2023, 2027, "Artificial Intelligence", "B.Tech AI & Data", 9.1),
            ("student_3", "MSGI-SYN-2022-EE-003", 2022, 2026, "Electrical Engineering", "B.Tech Electrical", 8.6),
        ]:
            pid = await conn.fetchval(
                """
                INSERT INTO public.student_profiles (user_id, roll_number, enrollment_year, expected_graduation_year, department, degree_program, cgpa)
                VALUES ($1::uuid, $2, $3, $4, $5, $6, $7)
                ON CONFLICT (user_id) DO NOTHING
                RETURNING id::text;
                """,
                uid_map[alias], roll, ey, gy, dept, prog, cgpa,
            )
            if pid:
                await _record_ledger_row(conn, operation_id, "student_profiles", pid)

        alumni_profile_ids: Dict[str, str] = {}
        for alias, yr, deg, maj, head, comp, titl, ind, bio in [
            ("alumni_1", 2018, "B.Tech", "Computer Science", "Staff AI Engineer (Synthetic)", "SynthCorp AI", "Staff AI Engineer", "Artificial Intelligence", "Synthetic alumni mentor."),
            ("alumni_2", 2019, "B.Tech", "Computer Science", "Senior Cloud PM (Synthetic)", "CloudScale Labs", "Senior Product Manager", "Cloud Computing", "Synthetic alumni mentor."),
            ("alumni_3", 2016, "M.Tech", "Robotics", "Principal Robotics Lead (Synthetic)", "AeroBotics", "Principal Engineer", "Robotics", "Synthetic alumni mentor."),
        ]:
            aid = uid_map[alias]
            pid = await conn.fetchval(
                """
                INSERT INTO public.alumni_profiles (user_id, graduation_year, degree, major, headline, current_company, current_title, industry, bio, visibility)
                VALUES ($1::uuid, $2, $3, $4, $5, $6, $7, $8, $9, 'institutional')
                ON CONFLICT (user_id) DO NOTHING
                RETURNING id::text;
                """,
                aid, yr, deg, maj, head, comp, titl, ind, bio,
            )
            if pid:
                await _record_ledger_row(conn, operation_id, "alumni_profiles", pid)
                alumni_profile_ids[aid] = pid
            else:
                alumni_profile_ids[aid] = await conn.fetchval(
                    "SELECT id::text FROM public.alumni_profiles WHERE user_id = $1::uuid;", aid
                )

        fac_pid = await conn.fetchval(
            """
            INSERT INTO public.faculty_profiles (user_id, department, designation, office_location)
            VALUES ($1::uuid, 'Computer Science', 'Associate Professor (Synthetic)', 'Block B-204')
            ON CONFLICT (user_id) DO NOTHING
            RETURNING id::text;
            """,
            uid_map["faculty_1"],
        )
        if fac_pid:
            await _record_ledger_row(conn, operation_id, "faculty_profiles", fac_pid)

        rec_pid = await conn.fetchval(
            """
            INSERT INTO public.recruiter_profiles (user_id, company_name, corporate_email, verification_status)
            VALUES ($1::uuid, 'CloudNative Labs (Synthetic)', $2, 'approved')
            ON CONFLICT (user_id) DO NOTHING
            RETURNING id::text;
            """,
            uid_map["recruiter_1"], f"elena.rostova{SYNTHETIC_DOMAIN}",
        )
        if rec_pid:
            await _record_ledger_row(conn, operation_id, "recruiter_profiles", rec_pid)

        for name, city, country, region, lead_alias, desc in CHAPTERS_SPEC:
            chid = await conn.fetchval(
                """
                INSERT INTO public.alumni_chapters (name, city, country, region, lead_alumni_id, description)
                VALUES ($1, $2, $3, $4, $5::uuid, $6)
                ON CONFLICT (country, city) DO NOTHING
                RETURNING id::text;
                """,
                name, city, country, region, uid_map[lead_alias], desc,
            )
            if chid:
                await _record_ledger_row(conn, operation_id, "alumni_chapters", chid)

        for alias, cc, cn, city, lat, lon, ch_name in [
            ("alumni_1", "JP", "Japan", "Tokyo", 35.6762, 139.6503, "MSGI Tokyo Synthetic Chapter"),
            ("alumni_2", "JP", "Japan", "Tokyo", 35.6895, 139.6917, "MSGI Tokyo Synthetic Chapter"),
            ("alumni_3", "JP", "Japan", "Tokyo", 35.6586, 139.7454, "MSGI Tokyo Synthetic Chapter"),
            ("faculty_1", "IN", "India", "Bengaluru", 12.9716, 77.5946, "MSGI Bengaluru Synthetic Chapter"),
        ]:
            lid = await conn.fetchval(
                """
                INSERT INTO public.alumni_locations (user_id, country_code, country_name, city, latitude, longitude, chapter_name, is_public)
                VALUES ($1::uuid, $2, $3, $4, $5, $6, $7, true)
                ON CONFLICT (user_id) DO NOTHING
                RETURNING id::text;
                """,
                uid_map[alias], cc, cn, city, lat, lon, ch_name,
            )
            if lid:
                await _record_ledger_row(conn, operation_id, "alumni_locations", lid)

        mentor_profile_ids: Dict[str, str] = {}
        for alias in ("alumni_1", "alumni_2", "alumni_3"):
            aid = uid_map[alias]
            mpid = await conn.fetchval(
                """
                INSERT INTO public.mentor_profiles (alumni_id, user_id, is_accepting_requests, max_active_mentees, current_active_mentees, advisory_topics, preferred_frequency, bio)
                VALUES ($1::uuid, $2::uuid, true, 4, 1, ARRAY['AI Systems', 'Cloud Architecture'], 'bi-weekly', 'Synthetic mentor profile.')
                ON CONFLICT (user_id) DO NOTHING
                RETURNING id::text;
                """,
                alumni_profile_ids[aid], aid,
            )
            if mpid:
                await _record_ledger_row(conn, operation_id, "mentor_profiles", mpid)
                mentor_profile_ids[aid] = mpid
            else:
                mentor_profile_ids[aid] = await conn.fetchval(
                    "SELECT id::text FROM public.mentor_profiles WHERE user_id = $1::uuid;", aid
                )

        mrid = await conn.fetchval(
            """
            INSERT INTO public.mentor_requests (mentor_id, student_id, topic, career_goal, message, status)
            SELECT $1::uuid, $2::uuid, 'AI Systems', 'Become an AI Systems Engineer', 'Synthetic mentorship request.', 'pending'
            WHERE NOT EXISTS (
                SELECT 1 FROM public.mentor_requests WHERE mentor_id = $1::uuid AND student_id = $2::uuid AND topic = 'AI Systems'
            )
            RETURNING id::text;
            """,
            mentor_profile_ids[uid_map["alumni_1"]], uid_map["student_1"],
        )
        if mrid:
            await _record_ledger_row(conn, operation_id, "mentor_requests", mrid)

        first_job_id = None
        for alias, title, comp, loc, ctry, otype, wtype, skills in [
            ("alumni_1", "Graduate AI Engineer (Synthetic)", "SynthCorp AI", "Tokyo", "Japan", "full_time", "hybrid", ["Python", "PyTorch"]),
            ("recruiter_1", "Cloud Infrastructure Intern (Synthetic)", "CloudNative Labs", "London", "United Kingdom", "internship", "remote", ["Docker", "Kubernetes"]),
        ]:
            jid = await conn.fetchval("SELECT id::text FROM public.jobs WHERE title = $1 AND creator_id = $2::uuid;", title, uid_map[alias])
            if not jid:
                jid = await conn.fetchval(
                    """
                    INSERT INTO public.jobs (creator_id, title, company, location, country, opportunity_type, workplace_type, description, required_skills, is_active, is_verified_listing)
                    VALUES ($1::uuid, $2, $3, $4, $5, $6, $7, 'Synthetic staging job.', $8, true, true)
                    RETURNING id::text;
                    """,
                    uid_map[alias], title, comp, loc, ctry, otype, wtype, skills,
                )
                if jid:
                    await _record_ledger_row(conn, operation_id, "jobs", jid)
            if first_job_id is None:
                first_job_id = jid

        if first_job_id:
            jaid = await conn.fetchval(
                """
                INSERT INTO public.job_applications (job_id, applicant_id, cover_note, status)
                VALUES ($1::uuid, $2::uuid, 'Synthetic staging job application.', 'submitted')
                ON CONFLICT (job_id, applicant_id) DO NOTHING
                RETURNING id::text;
                """,
                first_job_id, uid_map["student_1"],
            )
            if jaid:
                await _record_ledger_row(conn, operation_id, "job_applications", jaid)

        eid = await conn.fetchval("SELECT id::text FROM public.events WHERE title = 'MSGI Synthetic Tech Summit 2026' AND organizer_id = $1::uuid;", uid_map["admin_1"])
        if not eid:
            eid = await conn.fetchval(
                """
                INSERT INTO public.events (organizer_id, title, event_type, description, location, is_virtual, start_time, end_time, max_capacity, is_published)
                VALUES ($1::uuid, 'MSGI Synthetic Tech Summit 2026', 'conference', 'Synthetic event.', 'Tokyo Innovation Hall', false, now() + interval '14 days', now() + interval '15 days', 200, true)
                RETURNING id::text;
                """,
                uid_map["admin_1"],
            )
            if eid:
                await _record_ledger_row(conn, operation_id, "events", eid)
        if eid:
            erid = await conn.fetchval(
                """
                INSERT INTO public.event_registrations (event_id, user_id, status, ticket_code)
                VALUES ($1::uuid, $2::uuid, 'confirmed', 'MSGI-SYN-TKT-001')
                ON CONFLICT (event_id, user_id) DO NOTHING
                RETURNING id::text;
                """,
                eid, uid_map["student_1"],
            )
            if erid:
                await _record_ledger_row(conn, operation_id, "event_registrations", erid)

        for rid, rname, sname, lvl, wt in ROLE_SKILLS_SPEC:
            rsid = await conn.fetchval(
                """
                INSERT INTO public.career_role_skills (role_id, role_name, skill_name, required_level, importance_weight)
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (role_id, skill_name) DO NOTHING
                RETURNING id::text;
                """,
                rid, rname, sname, lvl, wt,
            )
            if rsid:
                await _record_ledger_row(conn, operation_id, "career_role_skills", rsid)

        for res_id, title, prov, skill, diff, hrs in LEARNING_RESOURCES_SPEC:
            lrid = await conn.fetchval(
                """
                INSERT INTO public.learning_resources (resource_id, title, provider, target_skill, difficulty, duration_hours, url, rating)
                VALUES ($1, $2, $3, $4, $5, $6, $7, 4.8)
                ON CONFLICT (resource_id) DO NOTHING
                RETURNING id::text;
                """,
                res_id, title, prov, skill, diff, hrs, f"https://academy.example.msgi.edu/{res_id}",
            )
            if lrid:
                await _record_ledger_row(conn, operation_id, "learning_resources", lrid)

        ceid = await conn.fetchval(
            """
            INSERT INTO public.course_enrollments (user_id, resource_id, progress_percentage, status)
            VALUES ($1::uuid, 'res-p16-fastapi', 40, 'in_progress')
            ON CONFLICT (user_id, resource_id) DO NOTHING
            RETURNING id::text;
            """,
            uid_map["student_1"],
        )
        if ceid:
            await _record_ledger_row(conn, operation_id, "course_enrollments", ceid)

        comm_id = await conn.fetchval("SELECT id::text FROM public.communities WHERE slug = 'msgi-p16-ai-robotics';")
        if not comm_id:
            comm_id = await conn.fetchval(
                """
                INSERT INTO public.communities (name, slug, description, category, is_private, creator_id, member_count, topics)
                VALUES ('MSGI AI & Robotics Guild (Synthetic)', 'msgi-p16-ai-robotics', 'Synthetic community.', 'Technology', false, $1::uuid, 1, ARRAY['AI', 'Robotics'])
                ON CONFLICT (slug) DO NOTHING
                RETURNING id::text;
                """,
                uid_map["alumni_1"],
            )
            if comm_id:
                await _record_ledger_row(conn, operation_id, "communities", comm_id)
        if comm_id:
            cmid = await conn.fetchval(
                """
                INSERT INTO public.community_memberships (community_id, user_id, role, status)
                VALUES ($1::uuid, $2::uuid, 'member', 'active')
                ON CONFLICT (community_id, user_id) DO NOTHING
                RETURNING id::text;
                """,
                comm_id, uid_map["student_1"],
            )
            if cmid:
                await _record_ledger_row(conn, operation_id, "community_memberships", cmid)

        proj_id = await conn.fetchval("SELECT id::text FROM public.projects WHERE title = 'Autonomous Drone Perception (Synthetic)' AND owner_id = $1::uuid;", uid_map["alumni_1"])
        if not proj_id:
            proj_id = await conn.fetchval(
                """
                INSERT INTO public.projects (title, description, owner_id, required_skills, status, member_count)
                VALUES ('Autonomous Drone Perception (Synthetic)', 'Synthetic collaborative project.', $1::uuid, ARRAY['Python', 'PyTorch'], 'active', 2)
                RETURNING id::text;
                """,
                uid_map["alumni_1"],
            )
            if proj_id:
                await _record_ledger_row(conn, operation_id, "projects", proj_id)
        if proj_id:
            pmid = await conn.fetchval(
                """
                INSERT INTO public.project_members (project_id, user_id, role, status)
                VALUES ($1::uuid, $2::uuid, 'contributor', 'active')
                ON CONFLICT (project_id, user_id) DO NOTHING
                RETURNING id::text;
                """,
                proj_id, uid_map["student_1"],
            )
            if pmid:
                await _record_ledger_row(conn, operation_id, "project_members", pmid)

        st_id = await conn.fetchval("SELECT id::text FROM public.startups WHERE name = 'NeuralFlow Dynamics (Synthetic)' AND founder_id = $1::uuid;", uid_map["alumni_1"])
        if not st_id:
            st_id = await conn.fetchval(
                """
                INSERT INTO public.startups (name, founder_id, industry, stage, tagline, website_url, seeking_mentors, seeking_talent, is_verified)
                VALUES ('NeuralFlow Dynamics (Synthetic)', $1::uuid, 'Artificial Intelligence', 'seed', 'Synthetic startup.', 'https://neuralflow.example.msgi.edu', true, true, true)
                RETURNING id::text;
                """,
                uid_map["alumni_1"],
            )
            if st_id:
                await _record_ledger_row(conn, operation_id, "startups", st_id)
        if st_id:
            scid = await conn.fetchval(
                """
                INSERT INTO public.startup_connection_requests (startup_id, user_id, intent, message, status)
                VALUES ($1::uuid, $2::uuid, 'mentorship', 'Synthetic startup connection.', 'pending')
                ON CONFLICT (startup_id, user_id) DO NOTHING
                RETURNING id::text;
                """,
                st_id, uid_map["student_1"],
            )
            if scid:
                await _record_ledger_row(conn, operation_id, "startup_connection_requests", scid)

        imp_id = await conn.fetchval("SELECT id::text FROM public.impact_programmes WHERE title = 'STEM Youth Outreach (Synthetic)' AND coordinator_id = $1::uuid;", uid_map["admin_1"])
        if not imp_id:
            imp_id = await conn.fetchval(
                """
                INSERT INTO public.impact_programmes (title, description, coordinator_id, programme_type, target_volunteers, current_volunteers, is_active)
                VALUES ('STEM Youth Outreach (Synthetic)', 'Synthetic volunteering programme.', $1::uuid, 'volunteering', 25, 1, true)
                RETURNING id::text;
                """,
                uid_map["admin_1"],
            )
            if imp_id:
                await _record_ledger_row(conn, operation_id, "impact_programmes", imp_id)
        if imp_id:
            viid = await conn.fetchval(
                """
                INSERT INTO public.volunteer_interests (programme_id, user_id, interest_note, status)
                VALUES ($1::uuid, $2::uuid, 'Synthetic volunteer registration.', 'registered')
                ON CONFLICT (programme_id, user_id) DO NOTHING
                RETURNING id::text;
                """,
                imp_id, uid_map["student_1"],
            )
            if viid:
                await _record_ledger_row(conn, operation_id, "volunteer_interests", viid)

        vrid = await conn.fetchval(
            """
            INSERT INTO public.verification_requests (user_id, requested_role, evidence_payload, status)
            VALUES ($1::uuid, 'alumni', '{"graduation_year": 2024, "synthetic": true}'::jsonb, 'pending')
            ON CONFLICT (user_id, requested_role, status) DO NOTHING
            RETURNING id::text;
            """,
            uid_map["candidate_1"],
        )
        if vrid:
            await _record_ledger_row(conn, operation_id, "verification_requests", vrid)

        nid = await conn.fetchval(
            """
            INSERT INTO public.notifications (user_id, event_type, entity_id, title, message, is_read)
            SELECT $1::uuid, 'system_welcome', 'p16-welcome', 'Welcome to MSGI One Staging (Synthetic)', 'Synthetic notification.', false
            WHERE NOT EXISTS (SELECT 1 FROM public.notifications WHERE user_id = $1::uuid AND entity_id = 'p16-welcome')
            RETURNING id::text;
            """,
            uid_map["student_1"],
        )
        if nid:
            await _record_ledger_row(conn, operation_id, "notifications", nid)

        run_id = await conn.fetchval("SELECT id::text FROM public.agent_runs WHERE session_id = 'p16-synth-session-001' AND user_id = $1::uuid;", uid_map["student_1"])
        if not run_id:
            run_id = await conn.fetchval(
                """
                INSERT INTO public.agent_runs (user_id, session_id, intent, prompt_summary, status, total_tokens, latency_ms)
                VALUES ($1::uuid, 'p16-synth-session-001', 'mentor_matching', 'Find AI mentor (Synthetic)', 'interrupted', 0, 12)
                RETURNING id::text;
                """,
                uid_map["student_1"],
            )
            if run_id:
                await _record_ledger_row(conn, operation_id, "agent_runs", run_id)
        if run_id:
            arid = await conn.fetchval(
                """
                INSERT INTO public.approval_requests (run_id, user_id, action_type, action_payload, target_entity_id, target_entity_name, status, idempotency_key)
                VALUES ($1::uuid, $2::uuid, 'send_mentor_request', $3::jsonb, $4, 'Kenji Sato', 'pending', 'p16-synth-idem-001')
                ON CONFLICT (idempotency_key) DO NOTHING
                RETURNING id::text;
                """,
                run_id, uid_map["student_1"], json.dumps({"mentor_user_id": uid_map["alumni_1"], "topic": "AI Systems"}), uid_map["alumni_1"],
            )
            if arid:
                await _record_ledger_row(conn, operation_id, "approval_requests", arid)

        await conn.execute(
            """
            UPDATE public.phase16_operation_runs
            SET state = 'seed_committed', updated_at = now()
            WHERE operation_id = $1::uuid;
            """,
            operation_id,
        )
        ledger_total = await conn.fetchval(
            "SELECT count(*) FROM public.phase16_seed_ledger WHERE operation_id = $1::uuid AND state = 'active';",
            operation_id,
        )
        counts["ledger_rows_written"] = int(ledger_total or 0)
    return counts


async def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 16 crash-safe synthetic staging seeder.")
    parser.add_argument("--confirm-staging-seed", action="store_true", help="Execute writes against verified staging.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    load_env(repo_root / "services" / "api" / ".env")
    dest = verify_staging_destination(require_service_role_key=args.confirm_staging_seed)
    ssl_ctx = build_strict_ssl_context(dest.ca_cert_path)
    journal_path = repo_root / "scripts" / COMPENSATION_JOURNAL_NAME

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
        service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        preflight = await run_preflight(conn, dest, service_key=service_key)
        print(json.dumps({"preflight": preflight}, indent=2))
        if not args.confirm_staging_seed:
            print("DRY RUN COMPLETE: Zero writes performed.")
            return

        if not preflight["schema_audit"]["auth_trigger_verified"]:
            raise RuntimeError("PREFLIGHT_ABORT: Required Auth trigger on_auth_user_created -> handle_new_auth_user missing.")
        if not preflight["schema_audit"]["ledger_tables_present"]:
            raise RuntimeError("PREFLIGHT_ABORT: public.phase16_seed_ledger migration has not been applied.")

        if not await acquire_advisory_lock(conn):
            raise RuntimeError("CONCURRENCY_ABORT: Another Phase 16 seed or rollback operation holds advisory lock.")

        try:
            await recover_or_verify_pending_journal(conn, dest.supabase_url, service_key, journal_path)
            operation_id = str(uuid.uuid4())
            owned_auth_ids = {
                r["record_pk"]
                for r in await conn.fetch(
                    "SELECT record_pk FROM public.phase16_seed_ledger WHERE record_kind = 'auth_user' AND state = 'active';"
                )
            }
            uid_map, newly_created_auth, _ = provision_auth_users(
                dest.supabase_url, service_key, owned_auth_ids, operation_id, journal_path=journal_path
            )
            try:
                counts = await seed_database_with_ledger(conn, uid_map, newly_created_auth, operation_id)
            except Exception:
                compensate_auth_users(dest.supabase_url, service_key, newly_created_auth, journal_path=journal_path)
                raise
            if journal_path.exists():
                journal_path.unlink()
            print(json.dumps({"seed_completed": counts, "operation_id": operation_id}, indent=2))
        finally:
            await release_advisory_lock(conn)
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
