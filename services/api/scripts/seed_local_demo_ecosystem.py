"""
MSGI One — Idempotent Local Demo Ecosystem Seeder (120 Indian Synthetic Alumni + Locations + 15 CareerBridge Listings)
STRICTLY LOCAL DEVELOPMENT ONLY: refuses to connect to non-local PostgreSQL hosts.
All synthetic records are clearly labeled [DEMO] and use deterministic UUIDv5 IDs.
"""

import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

import psycopg


FIRST_NAMES = [
    "Aarav", "Vihaan", "Aditya", "Rohan", "Kabir", "Arjun", "Karthik", "Siddharth",
    "Ananya", "Diya", "Ishita", "Kavya", "Meera", "Nandini", "Priya",
]
LAST_NAMES = [
    "Sharma", "Verma", "Iyer", "Nair", "Patel", "Kulkarni", "Reddy", "Deshmukh",
    "Joshi", "Menon", "Chatterjee", "Bhat", "Subramanian", "Agarwal", "Rao",
]
DEPARTMENTS = [
    ("Computer Science & AI", "B.Tech / M.S.", "AI & Software Systems"),
    ("Data Science & Analytics", "M.S.", "Machine Learning & Data Engineering"),
    ("Cloud & Distributed Systems", "B.Tech", "Cloud Infrastructure"),
    ("Robotics & Embedded Systems", "M.Tech", "Autonomous Systems"),
    ("Product & Technology Management", "MBA", "Product Strategy"),
    ("Cybersecurity & Networks", "B.Tech", "Application & Cloud Security"),
]
COMPANIES = [
    ("AetherCloud Labs", "Cloud Infrastructure", "Bengaluru, India", "IN", "India", "Bengaluru", 12.9716, 77.5946),
    ("Deccan AI Systems", "Artificial Intelligence", "Hyderabad, India", "IN", "India", "Hyderabad", 17.3850, 78.4867),
    ("Coromandel TechWorks", "Enterprise Software", "Chennai, India", "IN", "India", "Chennai", 13.0827, 80.2707),
    ("Veridian FinTech", "Financial Technology", "Mumbai, India", "IN", "India", "Mumbai", 19.0760, 72.8777),
    ("Sahyadri Robotics", "Robotics & AI", "Pune, India", "IN", "India", "Pune", 18.5204, 73.8567),
    ("Indraprastha CyberSec", "Cybersecurity", "Delhi NCR, India", "IN", "India", "New Delhi", 28.6139, 77.2090),
    ("Kurogane Robotics", "Robotics & AI", "Tokyo, Japan", "JP", "Japan", "Tokyo", 35.6762, 139.6503),
    ("Meridian Cloud APAC", "Cloud Infrastructure", "Singapore", "SG", "Singapore", "Singapore", 1.3521, 103.8198),
    ("Solstice BioAI", "Biotech & AI", "San Francisco, USA", "US", "United States", "San Francisco", 37.7749, -122.4194),
    ("Thames Quantum Labs", "Enterprise Software", "London, UK", "GB", "United Kingdom", "London", 51.5072, -0.1276),
]
TITLES = [
    "Senior ML Engineer", "Staff Cloud Architect", "Product Manager",
    "Principal Security Engineer", "Data Platform Lead", "Robotics Systems Engineer",
    "Full-Stack Tech Lead", "Applied AI Researcher",
]
SKILL_SETS = [
    ["Python", "PyTorch", "FastAPI", "PostgreSQL"],
    ["Kubernetes", "Terraform", "Cloud Architecture", "Go"],
    ["TypeScript", "React Native", "GraphQL", "Node.js"],
    ["Spark", "dbt", "SQL", "Machine Learning"],
    ["ROS2", "C++", "Computer Vision", "Edge AI"],
    ["Zero Trust", "OAuth2", "OWASP", "Python"],
]


def _load_local_dsn() -> str:
    pw = os.environ.get("LOCAL_PG_PASSWORD", "")
    if not pw:
        env_path = Path(__file__).resolve().parent.parent / ".env.local_pg"
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if line.startswith("LOCAL_PG_PASSWORD="):
                    pw = line.split("=", 1)[1].strip()
                    break
    if not pw:
        raise RuntimeError("LOCAL_PG_PASSWORD is required in environment or .env.local_pg")
    dsn = f"postgresql://postgres:{pw}@127.0.0.1:5433/msgi_phase16_test"
    host = urlparse(dsn).hostname
    if host not in ("127.0.0.1", "localhost"):
        raise RuntimeError(f"Refusing to seed non-local host: {host}")
    return dsn


def seed_local_demo() -> dict:
    dsn = _load_local_dsn()
    now = datetime.now(timezone.utc)
    alumni_upserted = 0
    jobs_upserted = 0
    locations_upserted = 0

    with psycopg.connect(dsn, autocommit=False) as conn:
        # 1. Seed 120 deterministic Indian synthetic alumni profiles + public locations
        for i in range(1, 121):
            email = f"demo.alumni.{i:03d}@synthetic.msgi.local"
            uid = str(uuid.uuid5(uuid.NAMESPACE_DNS, email))
            aid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"alumni-profile:{email}"))
            loc_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"alumni-location:{email}"))
            fn = FIRST_NAMES[(i - 1) % len(FIRST_NAMES)]
            ln = LAST_NAMES[((i - 1) // len(FIRST_NAMES) + i) % len(LAST_NAMES)]
            dept, degree, industry_focus = DEPARTMENTS[i % len(DEPARTMENTS)]
            company, industry, location, c_code, c_name, city, lat, lng = COMPANIES[i % len(COMPANIES)]
            title = TITLES[i % len(TITLES)]
            grad_year = 2012 + (i % 14)
            skills = SKILL_SETS[i % len(SKILL_SETS)]
            # Small deterministic jitter so Snap-Map pins spread cleanly around each city center
            lat_j = round(lat + (((i % 7) - 3) * 0.03), 4)
            lng_j = round(lng + ((((i // 7) % 7) - 3) * 0.03), 4)

            conn.execute(
                """
                INSERT INTO auth.users (id, email, raw_user_meta_data)
                VALUES (%s::uuid, %s, %s::jsonb)
                ON CONFLICT (id) DO UPDATE SET raw_user_meta_data = EXCLUDED.raw_user_meta_data
                """,
                (uid, email, f'{{"first_name":"{fn}","last_name":"{ln}","role":"alumni","demo":true}}'),
            )
            conn.execute(
                """
                INSERT INTO public.users (id, email, first_name, last_name, requested_role, is_verified, is_active)
                VALUES (%s::uuid, %s, %s, %s, 'alumni', true, true)
                ON CONFLICT (id) DO UPDATE SET
                    first_name = EXCLUDED.first_name,
                    last_name = EXCLUDED.last_name,
                    is_verified = true,
                    is_active = true
                """,
                (uid, email, fn, ln),
            )
            conn.execute(
                """
                INSERT INTO public.user_roles (user_id, role_id)
                VALUES (%s::uuid, 'alumni')
                ON CONFLICT DO NOTHING
                """,
                (uid,),
            )
            res_a = conn.execute(
                """
                INSERT INTO public.alumni_profiles (
                    id, user_id, graduation_year, degree, major, headline, bio,
                    current_company, current_title, industry, visibility
                )
                VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, 'public')
                ON CONFLICT (id) DO UPDATE SET
                    headline = EXCLUDED.headline,
                    bio = EXCLUDED.bio,
                    current_company = EXCLUDED.current_company,
                    current_title = EXCLUDED.current_title,
                    industry = EXCLUDED.industry
                """,
                (
                    aid,
                    uid,
                    grad_year,
                    degree,
                    dept,
                    f"[DEMO] {title} at {company} | {location}",
                    (
                        f"[SYNTHETIC DEMO PROFILE] Class of {grad_year} ({dept}). "
                        f"Experienced in {', '.join(skills)}. Open to mentoring and {industry_focus} networking."
                    ),
                    company,
                    title,
                    industry,
                ),
            )
            if res_a.rowcount:
                alumni_upserted += 1

            res_loc = conn.execute(
                """
                INSERT INTO public.alumni_locations (
                    id, user_id, country_code, country_name, city,
                    latitude, longitude, chapter_name, is_public
                )
                VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s, true)
                ON CONFLICT (id) DO UPDATE SET
                    country_code = EXCLUDED.country_code,
                    country_name = EXCLUDED.country_name,
                    city = EXCLUDED.city,
                    latitude = EXCLUDED.latitude,
                    longitude = EXCLUDED.longitude,
                    is_public = true
                """,
                (loc_id, uid, c_code, c_name, city, lat_j, lng_j, f"MSGI {city} Chapter"),
            )
            if res_loc.rowcount:
                locations_upserted += 1

        # 2. Seed 15 deterministic synthetic CareerBridge jobs & internships
        creator_uid = str(uuid.uuid5(uuid.NAMESPACE_DNS, "demo.alumni.001@synthetic.msgi.local"))
        listings = [
            ("AI Systems Engineer [DEMO]", "AetherCloud Labs", "Bengaluru", "India", "full_time", "hybrid", ["Python", "FastAPI", "LangGraph", "PostgreSQL"], "INR 24-34 LPA", "2-4 years"),
            ("ML Research Intern [DEMO]", "Kurogane Robotics", "Tokyo", "Japan", "internship", "onsite", ["Python", "PyTorch", "Computer Vision"], "JPY 220,000/mo stipend", "Final-year / MS"),
            ("Cloud Platform Architect [DEMO]", "Meridian Cloud APAC", "Singapore", "Singapore", "full_time", "hybrid", ["Kubernetes", "Terraform", "Cloud Architecture"], "SGD 130k-165k/yr", "4-6 years"),
            ("Applied GenAI Intern [DEMO]", "Solstice BioAI", "San Francisco", "United States", "internship", "remote", ["Python", "PyTorch", "RAG"], "USD 6,500/mo stipend", "0-1 year"),
            ("Full-Stack Product Engineer [DEMO]", "Coromandel TechWorks", "Chennai", "India", "full_time", "hybrid", ["TypeScript", "React Native", "PostgreSQL"], "INR 16-24 LPA", "2-5 years"),
            ("Security & IAM Engineer [DEMO]", "Indraprastha CyberSec", "New Delhi", "India", "full_time", "hybrid", ["OAuth2", "OWASP", "Python"], "INR 20-28 LPA", "3-5 years"),
            ("Data Engineering Intern [DEMO]", "Deccan AI Systems", "Hyderabad", "India", "internship", "hybrid", ["SQL", "Spark", "dbt"], "INR 55,000/mo stipend", "Pre-final / Final year"),
            ("FinTech Product Manager [DEMO]", "Veridian FinTech", "Mumbai", "India", "full_time", "onsite", ["Product Strategy", "SQL", "AI Governance"], "INR 28-36 LPA", "3-5 years"),
            ("Backend FastAPI Developer [DEMO]", "AetherCloud Labs", "Bengaluru", "India", "full_time", "remote", ["Python", "FastAPI", "Docker"], "INR 18-26 LPA", "1-3 years"),
            ("Robotics Software Intern [DEMO]", "Sahyadri Robotics", "Pune", "India", "internship", "onsite", ["C++", "ROS2", "Python"], "INR 45,000/mo stipend", "0-1 year"),
            ("Mobile React Native Engineer [DEMO]", "Veridian FinTech", "Mumbai", "India", "full_time", "hybrid", ["TypeScript", "React Native", "Expo"], "INR 18-25 LPA", "2-4 years"),
            ("LLM Evaluation Intern [DEMO]", "Solstice BioAI", "San Francisco", "United States", "internship", "remote", ["Python", "Gemini", "Evaluation"], "USD 6,000/mo stipend", "0-1 year"),
            ("Distributed Systems Engineer [DEMO]", "Thames Quantum Labs", "London", "United Kingdom", "full_time", "onsite", ["Go", "Kubernetes", "PostgreSQL"], "GBP 85k-110k/yr", "4+ years"),
            ("Cloud Security Intern [DEMO]", "Indraprastha CyberSec", "New Delhi", "India", "internship", "remote", ["Zero Trust", "Docker", "Python"], "INR 40,000/mo stipend", "0-1 year"),
            ("Solutions Architect [DEMO]", "Deccan AI Systems", "Hyderabad", "India", "full_time", "hybrid", ["Cloud Architecture", "PostgreSQL", "API Design"], "INR 30-42 LPA", "4-6 years"),
        ]
        for idx, (title, company, loc, country, otype, wtype, skills, comp, exp) in enumerate(listings, start=1):
            jid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"demo-job-{idx:03d}"))
            deadline = now + timedelta(days=30 + idx * 3)
            desc = (
                f"[SYNTHETIC DEMO LISTING] {title} at {company} ({loc}, {country}). "
                f"Compensation: {comp}. Experience: {exp}. Work Mode: {wtype.title()}."
            )
            res_j = conn.execute(
                """
                INSERT INTO public.jobs (
                    id, creator_id, title, company, location, country,
                    opportunity_type, workplace_type, description,
                    requirements, required_skills, application_deadline,
                    is_active, is_verified_listing
                )
                VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, true, true)
                ON CONFLICT (id) DO NOTHING
                """,
                (
                    jid,
                    creator_uid,
                    title,
                    company,
                    loc,
                    country,
                    otype,
                    wtype,
                    desc,
                    [f"Experience: {exp}", f"Compensation: {comp}", "Strong engineering fundamentals"],
                    skills,
                    deadline,
                ),
            )
            if res_j.rowcount:
                jobs_upserted += 1

        conn.commit()

        # 3. Seed 40 deterministic Indian MSEC Student profiles
        msec_depts = [
            ("CSE", "B.E. Computer Science & Engineering (MSEC)", ["AI & ML", "Backend Systems", "Cloud"]),
            ("AI & DS", "B.Tech Artificial Intelligence & Data Science (MSEC)", ["Deep Learning", "LLMs", "Python"]),
            ("IT", "B.Tech Information Technology (MSEC)", ["Full-Stack", "TypeScript", "React Native"]),
            ("ECE", "B.E. Electronics & Communication (MSEC)", ["Embedded AI", "IoT", "VLSI"]),
            ("EEE", "B.E. Electrical & Electronics (MSEC)", ["EV Systems", "Smart Grid", "Automation"]),
            ("MECH", "B.E. Mechanical Engineering (MSEC)", ["Robotics", "CAD", "Autonomous Systems"]),
        ]
        students_upserted = 0
        for s_idx in range(1, 41):
            s_email = f"demo.student.{s_idx:03d}@synthetic.msgi.local"
            s_uid = str(uuid.uuid5(uuid.NAMESPACE_DNS, s_email))
            sp_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"student-profile:{s_email}"))
            s_fn = FIRST_NAMES[(s_idx + 3) % len(FIRST_NAMES)]
            s_ln = LAST_NAMES[((s_idx // len(FIRST_NAMES)) + s_idx + 2) % len(LAST_NAMES)]
            dept_code, degree_prog, interests = msec_depts[s_idx % len(msec_depts)]
            enroll_yr = 2023 + (s_idx % 4)  # 2023 (4th yr) .. 2026 (1st yr)
            grad_yr = enroll_yr + 4
            roll_no = f"MSEC{enroll_yr}{dept_code.replace(' ', '').replace('&', '')}{s_idx:03d}"

            conn.execute(
                """
                INSERT INTO auth.users (id, email, raw_user_meta_data)
                VALUES (%s::uuid, %s, %s::jsonb)
                ON CONFLICT (id) DO UPDATE SET raw_user_meta_data = EXCLUDED.raw_user_meta_data
                """,
                (s_uid, s_email, f'{{"first_name":"{s_fn}","last_name":"{s_ln}","role":"student","institution":"MSEC","demo":true}}'),
            )
            conn.execute(
                """
                INSERT INTO public.users (id, email, first_name, last_name, requested_role, is_verified, is_active)
                VALUES (%s::uuid, %s, %s, %s, 'student', true, true)
                ON CONFLICT (id) DO UPDATE SET
                    first_name = EXCLUDED.first_name,
                    last_name = EXCLUDED.last_name,
                    is_verified = true,
                    is_active = true
                """,
                (s_uid, s_email, s_fn, s_ln),
            )
            conn.execute(
                """
                INSERT INTO public.user_roles (user_id, role_id)
                VALUES (%s::uuid, 'student')
                ON CONFLICT DO NOTHING
                """,
                (s_uid,),
            )
            res_s = conn.execute(
                """
                INSERT INTO public.student_profiles (
                    id, user_id, roll_number, enrollment_year, expected_graduation_year,
                    department, degree_program, career_interests
                )
                VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    roll_number = EXCLUDED.roll_number,
                    enrollment_year = EXCLUDED.enrollment_year,
                    expected_graduation_year = EXCLUDED.expected_graduation_year,
                    department = EXCLUDED.department,
                    degree_program = EXCLUDED.degree_program,
                    career_interests = EXCLUDED.career_interests
                """,
                (sp_id, s_uid, roll_no, enroll_yr, grad_yr, dept_code, degree_prog, interests),
            )
            if res_s.rowcount:
                students_upserted += 1

        conn.commit()
        total_verified_alumni = conn.execute(
            "SELECT count(*) FROM public.alumni_profiles a JOIN public.users u ON a.user_id = u.id WHERE u.is_verified = true"
        ).fetchone()[0]
        total_students = conn.execute("SELECT count(*) FROM public.student_profiles").fetchone()[0]
        total_locations = conn.execute("SELECT count(*) FROM public.alumni_locations WHERE is_public = true").fetchone()[0]
        total_jobs = conn.execute("SELECT count(*) FROM public.jobs").fetchone()[0]

    return {
        "alumni_upserted": alumni_upserted,
        "students_upserted": students_upserted,
        "locations_upserted": locations_upserted,
        "jobs_upserted": jobs_upserted,
        "total_verified_alumni": total_verified_alumni,
        "total_students": total_students,
        "total_locations": total_locations,
        "total_jobs": total_jobs,
    }


if __name__ == "__main__":
    summary = seed_local_demo()
    print("LOCAL_DEMO_SEED_SUMMARY:", summary)
    if summary["total_verified_alumni"] < 120 or summary["total_locations"] < 120:
        sys.exit(1)
