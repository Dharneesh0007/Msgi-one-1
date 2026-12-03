"""
MSGI One — Idempotent Development-Only Synthetic Alumni & Company Seeder
Provisions exactly 20 synthetic alumni across 10 companies (2 alumni per company),
with 20 valid public demo locations in PostgreSQL.
Strictly refuses to run in staging or production environments.
"""

import asyncio
import json
import sys
import uuid
from pathlib import Path

import asyncpg
from dotenv import dotenv_values

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"

# 20 synthetic alumni across 10 companies (2 per company) with valid city/country coordinates
SYNTHETIC_ALUMNI_FIXTURE = [
    # 1. Rakuten Symphony (2)
    ("kenji.sato@example.msgi.edu", "Kenji", "Sato", 2018, "B.Tech", "Computer Science", "Staff AI Engineer", "Rakuten Symphony", "Artificial Intelligence", "JP", "Japan", "Tokyo", 35.6762, 139.6503),
    ("haruto.takahashi@example.msgi.edu", "Haruto", "Takahashi", 2019, "B.Tech", "Information Technology", "Distributed Systems Engineer", "Rakuten Symphony", "Artificial Intelligence", "JP", "Japan", "Tokyo", 35.6762, 139.6503),
    # 2. Microsoft (2)
    ("ananya.sharma@example.msgi.edu", "Ananya", "Sharma", 2019, "B.Tech", "Computer Science", "Senior Product Manager", "Microsoft", "Cloud Computing", "IN", "India", "Bengaluru", 12.9716, 77.5946),
    ("vikram.nair@example.msgi.edu", "Vikram", "Nair", 2017, "B.E.", "Computer Science", "Principal Cloud Architect", "Microsoft", "Cloud Computing", "IN", "India", "Hyderabad", 17.3850, 78.4867),
    # 3. Grab (2)
    ("david.chen@example.msgi.edu", "David", "Chen", 2015, "B.Tech", "Business & IT", "Principal Product Manager", "Grab", "Technology", "SG", "Singapore", "Singapore", 1.3521, 103.8198),
    ("meilin.tan@example.msgi.edu", "Mei Lin", "Tan", 2020, "B.Tech", "Data Science", "Senior Data Scientist", "Grab", "Technology", "SG", "Singapore", "Singapore", 1.3521, 103.8198),
    # 4. Sony (2)
    ("yuki.tanaka@example.msgi.edu", "Yuki", "Tanaka", 2021, "M.Tech", "Data Science", "ML Specialist", "Sony", "Entertainment & AI", "JP", "Japan", "Tokyo", 35.6762, 139.6503),
    ("sora.watanabe@example.msgi.edu", "Sora", "Watanabe", 2018, "B.Tech", "Electronics & Communication", "Computer Vision Engineer", "Sony", "Entertainment & AI", "JP", "Japan", "Osaka", 34.6937, 135.5023),
    # 5. AstraCloud Systems (2)
    ("aarav.krishnan@example.msgi.edu", "Aarav", "Krishnan", 2016, "B.E.", "Computer Science", "VP of Platform Engineering", "AstraCloud Systems", "Cloud Infrastructure", "IN", "India", "Chennai", 13.0827, 80.2707),
    ("divya.subramanian@example.msgi.edu", "Divya", "Subramanian", 2020, "B.Tech", "Information Technology", "Site Reliability Engineer", "AstraCloud Systems", "Cloud Infrastructure", "IN", "India", "Chennai", 13.0827, 80.2707),
    # 6. Vanguard AI Labs (2)
    ("rohan.deshmukh@example.msgi.edu", "Rohan", "Deshmukh", 2017, "M.S.", "Artificial Intelligence", "Lead Research Scientist", "Vanguard AI Labs", "Generative AI", "US", "United States", "San Francisco", 37.7749, -122.4194),
    ("priya.venkatesh@example.msgi.edu", "Priya", "Venkatesh", 2021, "B.Tech", "Computer Science", "Applied ML Engineer", "Vanguard AI Labs", "Generative AI", "US", "United States", "Seattle", 47.6062, -122.3321),
    # 7. Meridian FinTech (2)
    ("arjun.menon@example.msgi.edu", "Arjun", "Menon", 2016, "B.Tech", "Information Technology", "Quantitative Systems Lead", "Meridian FinTech", "FinTech", "GB", "United Kingdom", "London", 51.5072, -0.1276),
    ("clara.fernandez@example.msgi.edu", "Clara", "Fernandez", 2019, "B.E.", "Computer Science", "Security & Risk Architect", "Meridian FinTech", "FinTech", "GB", "United Kingdom", "London", 51.5072, -0.1276),
    # 8. Kestrel Robotics (2)
    ("karthik.iyer@example.msgi.edu", "Karthik", "Iyer", 2018, "B.E.", "Mechanical & Automation", "Autonomy Controls Lead", "Kestrel Robotics", "Robotics & IoT", "DE", "Germany", "Munich", 48.1351, 11.5820),
    ("lukas.weber@example.msgi.edu", "Lukas", "Weber", 2020, "M.Tech", "Electronics & Communication", "Embedded AI Engineer", "Kestrel Robotics", "Robotics & IoT", "DE", "Germany", "Berlin", 52.5200, 13.4050),
    # 9. Solaris BioCompute (2)
    ("sneha.kulkarni@example.msgi.edu", "Sneha", "Kulkarni", 2019, "M.Tech", "Biotechnology & AI", "Computational Biologist", "Solaris BioCompute", "Bioinformatics", "CA", "Canada", "Toronto", 43.6532, -79.3832),
    ("noah.tremblay@example.msgi.edu", "Noah", "Tremblay", 2017, "B.Tech", "Data Science", "BioData Platform Lead", "Solaris BioCompute", "Bioinformatics", "CA", "Canada", "Montreal", 45.5017, -73.5673),
    # 10. Helios Edge Networks (2)
    ("farhan.siddiqui@example.msgi.edu", "Farhan", "Siddiqui", 2018, "B.E.", "Electronics & Communication", "5G Edge Architect", "Helios Edge Networks", "Telecommunications", "AE", "United Arab Emirates", "Dubai", 25.2048, 55.2708),
    ("zainab.almansoor@example.msgi.edu", "Zainab", "Al-Mansoor", 2021, "B.Tech", "Computer Science", "Network Automation Engineer", "Helios Edge Networks", "Telecommunications", "AE", "United Arab Emirates", "Abu Dhabi", 24.4539, 54.3773),
]


async def main() -> int:
    env = dotenv_values(ENV_PATH)
    environment = (env.get("ENVIRONMENT") or "development").strip().lower()
    if environment in ("staging", "production"):
        print(f"REFUSED: Synthetic demo seeding is forbidden in ENVIRONMENT={environment}")
        return 1

    db_url = (env.get("DATABASE_URL") or "").replace("postgresql+asyncpg://", "postgresql://")
    if not db_url:
        print("ERROR: DATABASE_URL is missing in .env")
        return 1

    conn = await asyncpg.connect(db_url, statement_cache_size=0)
    inserted = 0
    updated = 0
    try:
        async with conn.transaction():
            for (
                email,
                first_name,
                last_name,
                grad_year,
                degree,
                major,
                title,
                company,
                industry,
                country_code,
                country_name,
                city,
                lat,
                lng,
            ) in SYNTHETIC_ALUMNI_FIXTURE:
                existing = await conn.fetchrow("SELECT id::text FROM public.users WHERE email = $1", email)
                if existing:
                    uid = existing["id"]
                    updated += 1
                else:
                    auth_row = await conn.fetchrow("SELECT id::text FROM auth.users WHERE email = $1", email)
                    uid = auth_row["id"] if auth_row else str(uuid.uuid5(uuid.NAMESPACE_DNS, f"msgi-synthetic:{email}"))
                    if not auth_row:
                        await conn.execute(
                            """
                            INSERT INTO auth.users (
                                id, email, role, aud, created_at, updated_at,
                                email_confirmed_at, raw_app_meta_data, raw_user_meta_data
                            )
                            VALUES (
                                $1::uuid, $2, 'authenticated', 'authenticated',
                                NOW(), NOW(), NOW(), $3::jsonb, $4::jsonb
                            )
                            ON CONFLICT (id) DO NOTHING
                            """,
                            uid,
                            email,
                            json.dumps({"roles": ["alumni"], "provenance": "synthetic_demo"}),
                            json.dumps({"first_name": first_name, "last_name": last_name, "requested_role": "alumni"}),
                        )
                    inserted += 1

                await conn.execute(
                    """
                    INSERT INTO public.users (
                        id, email, first_name, last_name, requested_role,
                        is_verified, is_active, created_at, updated_at
                    )
                    VALUES ($1::uuid, $2, $3, $4, 'alumni', TRUE, TRUE, NOW(), NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        first_name = EXCLUDED.first_name,
                        last_name = EXCLUDED.last_name,
                        is_verified = TRUE,
                        is_active = TRUE,
                        updated_at = NOW()
                    """,
                    uid,
                    email,
                    first_name,
                    last_name,
                )

                await conn.execute(
                    """
                    INSERT INTO public.user_roles (user_id, role_id)
                    VALUES ($1::uuid, 'alumni')
                    ON CONFLICT (user_id, role_id) DO NOTHING
                    """,
                    uid,
                )

                await conn.execute(
                    "INSERT INTO public.user_preferences (user_id) VALUES ($1::uuid) ON CONFLICT (user_id) DO NOTHING",
                    uid,
                )

                headline = f"{title} at {company}"
                bio = f"Synthetic demo alumni profile ({industry}) representing {city}, {country_name}."
                await conn.execute(
                    """
                    INSERT INTO public.alumni_profiles (
                        id, user_id, graduation_year, degree, major, headline, bio,
                        current_company, current_title, industry, visibility, created_at, updated_at
                    )
                    VALUES (
                        gen_random_uuid(), $1::uuid, $2, $3, $4, $5, $6,
                        $7, $8, $9, 'institutional', NOW(), NOW()
                    )
                    ON CONFLICT (user_id) DO UPDATE SET
                        graduation_year = EXCLUDED.graduation_year,
                        degree = EXCLUDED.degree,
                        major = EXCLUDED.major,
                        headline = EXCLUDED.headline,
                        current_company = EXCLUDED.current_company,
                        current_title = EXCLUDED.current_title,
                        industry = EXCLUDED.industry,
                        visibility = 'institutional',
                        updated_at = NOW()
                    """,
                    uid,
                    grad_year,
                    degree,
                    major,
                    headline,
                    bio,
                    company,
                    title,
                    industry,
                )

                await conn.execute(
                    """
                    INSERT INTO public.alumni_locations (
                        id, user_id, country_code, country_name, city,
                        latitude, longitude, is_public, updated_at
                    )
                    VALUES (
                        gen_random_uuid(), $1::uuid, $2, $3, $4,
                        $5, $6, TRUE, NOW()
                    )
                    ON CONFLICT (user_id) DO UPDATE SET
                        country_code = EXCLUDED.country_code,
                        country_name = EXCLUDED.country_name,
                        city = EXCLUDED.city,
                        latitude = EXCLUDED.latitude,
                        longitude = EXCLUDED.longitude,
                        is_public = TRUE,
                        updated_at = NOW()
                    """,
                    uid,
                    country_code,
                    country_name,
                    city,
                    lat,
                    lng,
                )

        total_alumni = await conn.fetchval("SELECT COUNT(*) FROM public.alumni_profiles")
        total_locs = await conn.fetchval("SELECT COUNT(*) FROM public.alumni_locations WHERE is_public = TRUE")
        total_companies = await conn.fetchval("SELECT COUNT(DISTINCT current_company) FROM public.alumni_profiles WHERE current_company IS NOT NULL")
        print(f"SEED_COMPLETE: inserted={inserted}, updated={updated}, total_alumni={total_alumni}, public_locations={total_locs}, distinct_companies={total_companies}")
    finally:
        await conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
