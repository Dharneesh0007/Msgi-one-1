"""
MSGI One — Idempotent Development-Only Synthetic Demo Account Provisioner
Ensures the 3 synthetic demo accounts (Student Alex, Alumni Kenji, Admin Sarah)
have consistent Supabase Auth identities, metadata, public.users, and public.user_roles.
Refuses to run in staging or production environments.
"""

import asyncio
import json
import sys
from pathlib import Path

import asyncpg
import httpx
from dotenv import dotenv_values

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"

DEMO_SPECS = [
    {
        "email": "alex.rivera@example.msgi.edu",
        "first_name": "Alex",
        "last_name": "Rivera",
        "requested_role": "student",
        "app_roles": ["student"],
        "db_roles": ["student"],
        "exact_db_roles": True,
    },
    {
        "email": "kenji.sato@example.msgi.edu",
        "first_name": "Kenji",
        "last_name": "Sato",
        "requested_role": "alumni",
        "app_roles": ["alumni"],
        "db_roles": ["student", "alumni"],
        "exact_db_roles": False,
    },
    {
        "email": "sarah.jenkins@example.msgi.edu",
        "first_name": "Sarah",
        "last_name": "Jenkins",
        "requested_role": "faculty",
        "app_roles": ["admin"],
        "db_roles": ["student", "admin"],
        "exact_db_roles": False,
    },
]


async def main() -> int:
    env = dotenv_values(ENV_PATH)
    environment = (env.get("ENVIRONMENT") or "development").strip().lower()
    if environment in ("staging", "production"):
        print(f"REFUSED: Demo provisioning is forbidden in ENVIRONMENT={environment}")
        return 1

    supabase_url = env.get("SUPABASE_URL", "").rstrip("/")
    service_key = env.get("SUPABASE_SERVICE_ROLE_KEY", "")
    db_url = (env.get("DATABASE_URL") or "").replace("postgresql+asyncpg://", "postgresql://")

    if not supabase_url or not service_key or not db_url:
        print("ERROR: Missing SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, or DATABASE_URL in .env")
        return 1

    conn = await asyncpg.connect(db_url, statement_cache_size=0)
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            for spec in DEMO_SPECS:
                email = spec["email"]
                row = await conn.fetchrow("SELECT id::text FROM auth.users WHERE email = $1", email)
                if not row:
                    # Create via Supabase Auth Admin API without hardcoding a static password
                    res = await client.post(
                        f"{supabase_url}/auth/v1/admin/users",
                        headers={
                            "apikey": service_key,
                            "Authorization": f"Bearer {service_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "email": email,
                            "email_confirm": True,
                            "app_metadata": {"roles": spec["app_roles"]},
                            "user_metadata": {
                                "first_name": spec["first_name"],
                                "last_name": spec["last_name"],
                                "requested_role": spec["requested_role"],
                            },
                        },
                    )
                    if res.status_code not in (200, 201):
                        print(f"ERROR creating {email}: {res.status_code} {res.text}")
                        return 1
                    uid = res.json()["id"]
                else:
                    uid = row["id"]
                    # Sync Supabase Auth metadata via Admin API
                    res = await client.put(
                        f"{supabase_url}/auth/v1/admin/users/{uid}",
                        headers={
                            "apikey": service_key,
                            "Authorization": f"Bearer {service_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "email_confirm": True,
                            "app_metadata": {"roles": spec["app_roles"]},
                            "user_metadata": {
                                "first_name": spec["first_name"],
                                "last_name": spec["last_name"],
                                "requested_role": spec["requested_role"],
                            },
                        },
                    )
                    if res.status_code != 200:
                        print(f"ERROR updating {email}: {res.status_code} {res.text}")
                        return 1

                await conn.execute(
                    """
                    INSERT INTO public.users (id, email, first_name, last_name, requested_role, is_verified, is_active, created_at, updated_at)
                    VALUES ($1::uuid, $2, $3, $4, $5, TRUE, TRUE, NOW(), NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        first_name = EXCLUDED.first_name,
                        last_name = EXCLUDED.last_name,
                        requested_role = EXCLUDED.requested_role,
                        is_verified = TRUE,
                        is_active = TRUE,
                        updated_at = NOW()
                    """,
                    uid,
                    email,
                    spec["first_name"],
                    spec["last_name"],
                    spec["requested_role"],
                )

                if spec["exact_db_roles"]:
                    await conn.execute(
                        "DELETE FROM public.user_roles WHERE user_id = $1::uuid AND role_id <> ALL($2::text[])",
                        uid,
                        spec["db_roles"],
                    )

                for role_id in spec["db_roles"]:
                    await conn.execute(
                        """
                        INSERT INTO public.user_roles (user_id, role_id)
                        VALUES ($1::uuid, $2)
                        ON CONFLICT (user_id, role_id) DO NOTHING
                        """,
                        uid,
                        role_id,
                    )

                await conn.execute(
                    "INSERT INTO public.user_preferences (user_id) VALUES ($1::uuid) ON CONFLICT (user_id) DO NOTHING",
                    uid,
                )
                print(f"PROVISIONED {email} (id={uid}, app_roles={spec['app_roles']}, db_roles={spec['db_roles']})")
    finally:
        await conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
