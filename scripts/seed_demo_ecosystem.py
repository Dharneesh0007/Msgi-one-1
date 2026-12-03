"""
MSGI One — Idempotent Complete Demo Ecosystem Seeder (Development Only)
Reconciles and seeds in PostgreSQL:
  1. 20 synthetic alumni locations across 8 countries (India 7, US 3, UK 2, DE 2, SG 2, UAE 2, JP 1, AU 1)
  2. 10 synthetic CareerBridge internships
  3. 10 synthetic CareerBridge alumni referral opportunities
  4. 15 synthetic MentorMatch profiles (5 Career, 5 Higher Studies, 5 Startups)
  5. 10 synthetic Events & Reunions (upcoming + past)
Strictly refuses to run in staging or production environments.
"""

import asyncio
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import asyncpg
from dotenv import dotenv_values

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"

# Exact 8-country distribution (Total = 20):
# India: 7, US: 3, UK: 2, Germany: 2, Singapore: 2, UAE: 2, Japan: 1, Australia: 1
LOCATION_UPDATES = [
    # India (7)
    ("ananya.sharma@example.msgi.edu", "IN", "India", "Bengaluru", 12.9716, 77.5946),
    ("vikram.nair@example.msgi.edu", "IN", "India", "Hyderabad", 17.3850, 78.4867),
    ("aarav.krishnan@example.msgi.edu", "IN", "India", "Chennai", 13.0827, 80.2707),
    ("divya.subramanian@example.msgi.edu", "IN", "India", "Chennai", 13.0827, 80.2707),
    ("karthik.iyer@example.msgi.edu", "IN", "India", "Chennai", 13.0827, 80.2707),
    ("sneha.kulkarni@example.msgi.edu", "IN", "India", "Mumbai", 19.0760, 72.8777),
    ("priya.venkatesh@example.msgi.edu", "IN", "India", "Bengaluru", 12.9716, 77.5946),
    # United States (3)
    ("rohan.deshmukh@example.msgi.edu", "US", "United States", "San Francisco", 37.7749, -122.4194),
    ("noah.tremblay@example.msgi.edu", "US", "United States", "Seattle", 47.6062, -122.3321),
    ("yuki.tanaka@example.msgi.edu", "US", "United States", "New York", 40.7128, -74.0060),
    # United Kingdom (2)
    ("arjun.menon@example.msgi.edu", "GB", "United Kingdom", "London", 51.5072, -0.1276),
    ("clara.fernandez@example.msgi.edu", "GB", "United Kingdom", "London", 51.5072, -0.1276),
    # Germany (2)
    ("lukas.weber@example.msgi.edu", "DE", "Germany", "Berlin", 52.5200, 13.4050),
    ("sora.watanabe@example.msgi.edu", "DE", "Germany", "Munich", 48.1351, 11.5820),
    # Singapore (2)
    ("david.chen@example.msgi.edu", "SG", "Singapore", "Singapore", 1.3521, 103.8198),
    ("meilin.tan@example.msgi.edu", "SG", "Singapore", "Singapore", 1.3521, 103.8198),
    # United Arab Emirates (2)
    ("farhan.siddiqui@example.msgi.edu", "AE", "United Arab Emirates", "Dubai", 25.2048, 55.2708),
    ("zainab.almansoor@example.msgi.edu", "AE", "United Arab Emirates", "Abu Dhabi", 24.4539, 54.3773),
    # Japan (1)
    ("kenji.sato@example.msgi.edu", "JP", "Japan", "Tokyo", 35.6762, 139.6503),
    # Australia (1)
    ("haruto.takahashi@example.msgi.edu", "AU", "Australia", "Sydney", -33.8688, 151.2093),
]

SYNTHETIC_INTERNSHIPS = [
    ("AI Engineering Intern", "AstraCloud Systems", "Chennai, India", "India", "hybrid", ["Python", "PyTorch", "FastAPI"], "6 months • Stipend: Demo Fixture • Open to 3rd/4th year CSE/IT students."),
    ("Cloud Platform Intern", "Microsoft", "Bengaluru, India", "India", "hybrid", ["Kubernetes", "Azure", "Go"], "6 months • Cloud infrastructure engineering internship (synthetic demo)."),
    ("Data Science Intern", "Grab", "Singapore", "Singapore", "onsite", ["SQL", "Python", "Machine Learning"], "4 months • Analytics & marketplace modeling internship (synthetic demo)."),
    ("Generative AI Research Intern", "Vanguard AI Labs", "San Francisco, US", "United States", "remote", ["LLMs", "LangGraph", "Python"], "12 weeks • Research & agentic workflows internship (synthetic demo)."),
    ("Backend Systems Intern", "Rakuten Symphony", "Tokyo, Japan", "Japan", "hybrid", ["Go", "Microservices", "PostgreSQL"], "6 months • Distributed telecom cloud internship (synthetic demo)."),
    ("FinTech Quant Intern", "Meridian FinTech", "London, UK", "United Kingdom", "hybrid", ["Python", "Statistics", "C++"], "10 weeks • Quantitative risk systems internship (synthetic demo)."),
    ("Embedded Robotics Intern", "Kestrel Robotics", "Munich, Germany", "Germany", "onsite", ["C++", "ROS2", "Computer Vision"], "6 months • Autonomous perception internship (synthetic demo)."),
    ("Bioinformatics Data Intern", "Solaris BioCompute", "Toronto, Canada", "Canada", "remote", ["Python", "Genomics", "Pandas"], "16 weeks • Computational biology pipelines (synthetic demo)."),
    ("5G Edge Network Intern", "Helios Edge Networks", "Dubai, UAE", "United Arab Emirates", "onsite", ["Linux", "Networking", "Docker"], "4 months • Edge compute automation internship (synthetic demo)."),
    ("Computer Vision Intern", "Sony", "Berlin, Germany", "Germany", "hybrid", ["PyTorch", "OpenCV", "CUDA"], "6 months • Media perception & vision R&D (synthetic demo)."),
]

SYNTHETIC_REFERRALS = [
    ("Software Engineer — AI Systems", "Rakuten Symphony", "Tokyo, Japan", "Japan", "Kenji Sato", ["Python", "FastAPI", "LangGraph"]),
    ("Product Manager — Cloud Data", "Microsoft", "Bengaluru, India", "India", "Ananya Sharma", ["Product Strategy", "SQL", "Cloud"]),
    ("Senior Data Scientist", "Grab", "Singapore", "Singapore", "David Chen", ["Python", "Experimentation", "ML"]),
    ("ML Perception Engineer", "Sony", "Munich, Germany", "Germany", "Yuki Tanaka", ["PyTorch", "Computer Vision", "C++"]),
    ("Platform Reliability Engineer", "AstraCloud Systems", "Chennai, India", "India", "Aarav Krishnan", ["Kubernetes", "Terraform", "Go"]),
    ("Applied AI Scientist", "Vanguard AI Labs", "San Francisco, US", "United States", "Rohan Deshmukh", ["Transformers", "PyTorch", "RAG"]),
    ("Quantitative Developer", "Meridian FinTech", "London, UK", "United Kingdom", "Arjun Menon", ["Python", "Low-Latency", "SQL"]),
    ("Robotics Autonomy Engineer", "Kestrel Robotics", "Munich, Germany", "Germany", "Lukas Weber", ["ROS2", "C++", "Control Systems"]),
    ("BioCompute Platform Engineer", "Solaris BioCompute", "Mumbai, India", "India", "Sneha Kulkarni", ["Python", "PostgreSQL", "Cloud"]),
    ("Edge Cloud Architect", "Helios Edge Networks", "Dubai, UAE", "United Arab Emirates", "Farhan Siddiqui", ["5G", "Kubernetes", "Networking"]),
]

# 15 Mentors: 5 Career, 5 Higher Studies, 5 Startups
SYNTHETIC_MENTORS = [
    # 5 Career
    ("ananya.sharma@example.msgi.edu", ["Career", "Product Management", "Cloud Computing"], "Senior Product Manager guiding students on PM interviews and cloud careers."),
    ("kenji.sato@example.msgi.edu", ["Career", "Software Engineering", "AI Systems"], "Staff AI Engineer mentoring on distributed systems and LLM engineering."),
    ("david.chen@example.msgi.edu", ["Career", "Data Science", "Analytics"], "Principal Product & Data leader mentoring on ML productization."),
    ("clara.fernandez@example.msgi.edu", ["Career", "Cybersecurity", "FinTech"], "Security & Risk Architect advising on AppSec and cloud security roles."),
    ("vikram.nair@example.msgi.edu", ["Career", "Cloud Engineering", "Architecture"], "Principal Cloud Architect mentoring on system design and certifications."),
    # 5 Higher Studies
    ("rohan.deshmukh@example.msgi.edu", ["Higher Studies", "Postgraduate Admissions", "Research Preparation"], "MS/PhD admissions & AI research publication mentor."),
    ("yuki.tanaka@example.msgi.edu", ["Higher Studies", "International Study Planning", "AI Research"], "Advising on graduate research applications in the US, Europe, and Japan."),
    ("sneha.kulkarni@example.msgi.edu", ["Higher Studies", "Scholarships", "Bioinformatics"], "Mentoring on international fellowships, SOPs, and research grants."),
    ("noah.tremblay@example.msgi.edu", ["Higher Studies", "Academic Career Guidance", "Data Science"], "Supporting thesis planning and graduate school shortlisting."),
    ("sora.watanabe@example.msgi.edu", ["Higher Studies", "Research Preparation", "Computer Vision"], "Advising on M.Tech/MS research tracks and lab outreach."),
    # 5 Startups
    ("aarav.krishnan@example.msgi.edu", ["Startups", "Entrepreneurship", "Platform Scaling"], "VP Engineering advising early-stage technical founders on MVP architecture."),
    ("farhan.siddiqui@example.msgi.edu", ["Startups", "Startup Operations", "DeepTech"], "Advising on B2B telecom/edge startup GTM and operations."),
    ("meilin.tan@example.msgi.edu", ["Startups", "Product Validation", "Growth"], "Mentoring student founders on user discovery and product-market fit."),
    ("karthik.iyer@example.msgi.edu", ["Startups", "Startup Ideation", "Hardware & Robotics"], "Hardware/robotics venture mentor guiding prototype-to-pilot."),
    ("arjun.menon@example.msgi.edu", ["Startups", "Business Development", "FinTech"], "Advising on FinTech compliance, partnerships, and unit economics."),
]

SYNTHETIC_EVENTS = [
    ("MSEC Global Alumni Technology Summit 2026", "conference", "Annual synthetic demo technology summit featuring AI & Cloud panels.", "Chennai Campus / Hybrid", True, 20),
    ("CareerBridge Resume & System Design Workshop", "workshop", "Hands-on technical interview and portfolio review session (synthetic demo).", "Virtual Zoom Hall", True, 5),
    ("Higher Studies & Global Fellowships Webinar", "webinar", "SOP, GRE/IELTS, and international scholarship guidance (synthetic demo).", "Online Webinar", True, 8),
    ("MSGI Startup Founders & Ideation Pitch Night", "workshop", "Student and alumni startup ideation and validation showcase (synthetic demo).", "Innovation Lab, Chennai", False, 12),
    ("Bengaluru & Hyderabad Alumni Chapter Meetup", "reunion", "Regional alumni networking evening for South India chapters (synthetic demo).", "Bengaluru Hub", False, 15),
    ("AI & Agentic Systems Research Seminar", "webinar", "Technical seminar on LangGraph, RAG, and production AI safety (synthetic demo).", "Virtual Auditorium", True, 25),
    ("Global Career Fair: Internships & Referrals", "career_fair", "Connect with alumni mentors and explore CareerBridge openings (synthetic demo).", "Virtual Expo", True, 30),
    ("MentorMatch Speed Networking Session", "reunion", "Live mentor-mentee matching across Career, Higher Studies & Startups (synthetic demo).", "Online Breakout Rooms", True, 35),
    ("MSEC Batch of 2020 Five-Year Reunion (Past)", "reunion", "Past reunion archive highlighting alumni stories and chapter updates (synthetic demo).", "MSEC Auditorium, Chennai", False, -30),
    ("Cloud Native & Kubernetes Bootcamp (Past)", "workshop", "Completed hands-on cloud engineering bootcamp archive (synthetic demo).", "Online Lab", True, -14),
]

# 4 new Startups (combined with existing NeuralFlow Dynamics = 5 Startups)
SYNTHETIC_STARTUPS = [
    ("CampusGrid AI", "EdTech & Smart Campus", "seed", "Autonomous energy & timetable optimization platform for engineering campuses (synthetic_demo).", "https://example.msgi.edu/startups/campusgrid", True, True, True),
    ("MedPulse Diagnostics", "HealthTech AI", "early", "Point-of-care retinal & ECG triage assistant built by MSEC alumni (synthetic_demo).", "https://example.msgi.edu/startups/medpulse", True, True, True),
    ("FinLedger Flow", "FinTech", "growth", "Automated GST & treasury reconciliation engine for MSME exporters (synthetic_demo).", "https://example.msgi.edu/startups/finledger", False, True, True),
    ("AeroSense Robotics", "Robotics & IoT", "seed", "Autonomous warehouse inspection drones with edge vision (synthetic_demo).", "https://example.msgi.edu/startups/aerosense", True, True, False),
]

# 5 Co-founder Opportunities (stage = 'idea' to satisfy startups_stage_check)
SYNTHETIC_COFOUNDERS = [
    ("Co-founder — CTO (CampusGrid AI)", "EdTech & AI", "idea", "Seeking technical co-founder with Python/FastAPI & IoT background • Equity: 20-30% (synthetic_demo).", "https://example.msgi.edu/cofounders/cto-campusgrid", False, True, True),
    ("Co-founder — ML Lead (AgriVision)", "AgriTech", "idea", "Seeking computer vision specialist for drone crop health analytics • Seed-ready (synthetic_demo).", "https://example.msgi.edu/cofounders/ml-agrivision", False, True, False),
    ("Co-founder — Product & Growth (FinBridge)", "FinTech", "idea", "Seeking alumni product strategist for student micro-credit & fee planning (synthetic_demo).", "https://example.msgi.edu/cofounders/product-finbridge", True, True, True),
    ("Co-founder — Embedded Systems (VoltGrid)", "CleanTech", "idea", "Seeking hardware/firmware co-founder for EV smart charging controllers (synthetic_demo).", "https://example.msgi.edu/cofounders/embedded-voltgrid", False, True, False),
    ("Co-founder — Full-Stack Founding Engineer (StudySync)", "EdTech", "idea", "Seeking React Native + PostgreSQL builder for peer study & placement prep (synthetic_demo).", "https://example.msgi.edu/cofounders/fullstack-studysync", True, True, False),
]

# 5 Synthetic Investor Profiles (stage = 'mature' to satisfy startups_stage_check)
SYNTHETIC_INVESTORS = [
    ("MSEC Alumni Angel Syndicate", "Investor • Multi-Sector Seed", "mature", "Alumni angel collective backing pre-seed & seed student/alumni ventures ($25K-$150K, synthetic_demo).", "https://example.msgi.edu/investors/msec-angels", False, False, True),
    ("Chennai DeepTech Ventures", "Investor • AI, Robotics & Cloud", "mature", "Early-stage institutional micro-VC focused on B2B SaaS and deep-tech spinouts ($100K-$500K, synthetic_demo).", "https://example.msgi.edu/investors/chennai-deeptech", False, False, True),
    ("Aarav Krishnan (Angel Partner)", "Investor • Cloud & DevTools", "mature", "VP Engineering & active alumni angel advising technical founders on pre-seed rounds (synthetic_demo).", "https://example.msgi.edu/investors/aarav-angel", False, False, True),
    ("South Asia Impact Capital", "Investor • EdTech, HealthTech & Climate", "mature", "Impact-first seed fund supporting sustainable campus and healthcare startups (synthetic_demo).", "https://example.msgi.edu/investors/impact-capital", False, False, True),
    ("Bay-to-Bengaluru Seed Fund", "Investor • Cross-Border SaaS & AI", "mature", "Cross-border alumni syndicate connecting Chennai founders with global enterprise pilots (synthetic_demo).", "https://example.msgi.edu/investors/bay-bengaluru", False, False, True),
]

# 7 new Courses (combined with existing 3 = 10 distinct courses)
SYNTHETIC_COURSES = [
    ("res-langgraph-01", "Agentic AI Systems with LangGraph", "MSGI AI Guild", "Agentic AI", "Advanced", 14.0, "https://example.msgi.edu/courses/langgraph", 4.9),
    ("res-sql-01", "PostgreSQL Performance & Data Modeling", "MSGI Data Systems", "PostgreSQL", "Intermediate", 10.5, "https://example.msgi.edu/courses/postgres", 4.8),
    ("res-reactnative-01", "Cross-Platform Apps with Expo & React Native", "MSGI Mobile Lab", "React Native", "Intermediate", 12.0, "https://example.msgi.edu/courses/expo", 4.7),
    ("res-sysdesign-01", "Distributed Systems & High-Scale Architecture", "MSGI Alumni Academy", "System Design", "Advanced", 16.0, "https://example.msgi.edu/courses/system-design", 4.9),
    ("res-k8s-01", "Kubernetes & Production GitOps", "MSGI Cloud Guild", "Kubernetes", "Intermediate", 11.0, "https://example.msgi.edu/courses/kubernetes", 4.7),
    ("res-sec-01", "Cloud Security, OAuth2 & RBAC Engineering", "MSGI Cyber Lab", "Cybersecurity", "Beginner", 8.0, "https://example.msgi.edu/courses/security", 4.6),
    ("res-pm-01", "AI Product Management & GTM Strategy", "MSGI Leadership School", "Product Strategy", "Beginner", 6.5, "https://example.msgi.edu/courses/ai-pm", 4.8),
]

# 8 new Communities (combined with existing 2 = 10 synthetic demo communities)
SYNTHETIC_COMMUNITIES = [
    ("Data Science & Analytics Circle", "data-science-analytics", "Peer community for SQL, experimentation, ML modeling, and analytics case studies (synthetic_demo).", "Data & AI", 64, ["Data Science", "Analytics", "Python"]),
    ("MSGI Founders & Entrepreneurs", "msgi-founders-entrepreneurs", "Alumni and student founders sharing pitch decks, customer discovery, and fundraising notes (synthetic_demo).", "Entrepreneurship", 52, ["Startups", "Venture", "GTM"]),
    ("Chennai Campus & South India Chapter", "chennai-south-india-chapter", "Regional alumni and student meetup group centered around MSEC Chennai & Bengaluru (synthetic_demo).", "Regional Chapters", 120, ["Chennai", "Networking", "Reunions"]),
    ("Global Higher Studies & Research", "global-higher-studies-research", "MS/PhD applicants, GRE/TOEFL prep peers, and international research fellows (synthetic_demo).", "Academics", 45, ["Higher Studies", "SOP", "Research"]),
    ("Cybersecurity & Cloud Architecture", "cybersecurity-cloud-arch", "AppSec, zero-trust identity, and resilient cloud infrastructure discussions (synthetic_demo).", "Technology", 38, ["Security", "Cloud", "IAM"]),
    ("Women in Engineering & Leadership", "women-engineering-leadership", "Mentorship, technical leadership, and career growth network for MSGI women engineers (synthetic_demo).", "Leadership", 71, ["Leadership", "Mentorship", "Career"]),
    ("Robotics, Embedded & IoT Makers", "robotics-embedded-iot", "Hardware prototyping, ROS2, edge vision, and smart campus electronics builders (synthetic_demo).", "Hardware", 29, ["Robotics", "IoT", "Embedded"]),
    ("Product Management & Design Guild", "product-management-design", "UI/UX craft, product strategy, PRDs, and user research critiques (synthetic_demo).", "Product", 41, ["Product", "UX Design", "Strategy"]),
]

# 4 new Volunteer Programmes (combined with existing 1 = 5 Volunteer listings)
SYNTHETIC_IMPACT_VOLUNTEER = [
    ("Rural Digital Literacy & Python Camp", "Alumni-led weekend coding and digital skills workshops for government school students (synthetic_demo).", "volunteering", 30, 12),
    ("MSEC Alumni Career Mock Interview Drive", "Volunteer 2 hours/month to conduct resume reviews and mock interviews for final-year students (synthetic_demo).", "volunteering", 40, 18),
    ("Green Campus Solar & Tree Plantation Drive", "Sustainability volunteering initiative for campus solar monitoring and urban afforestation (synthetic_demo).", "volunteering", 50, 24),
    ("Assistive Tech & Accessibility Hackathon", "Build open-source assistive tools with NGO partners and student engineering teams (synthetic_demo).", "volunteering", 25, 9),
]

# 5 Scholarship Listings (programme_type = 'community_outreach' to satisfy impact_programmes_programme_type_check)
SYNTHETIC_IMPACT_SCHOLARSHIPS = [
    ("MSEC Merit-Cum-Means Tuition Scholarship 2026", "[Scholarship] Full/partial semester tuition support funded by the Class of 2015 Alumni Endowment (synthetic_demo).", "community_outreach", 20, 7),
    ("Global Research Conference Travel Grant", "[Scholarship] Up to INR 75,000 travel & registration support for students presenting peer-reviewed papers (synthetic_demo).", "community_outreach", 15, 5),
    ("Women in STEM Innovation Fellowship", "[Scholarship] Annual stipend and mentorship fellowship supporting female undergraduate researchers (synthetic_demo).", "community_outreach", 12, 4),
    ("First-Generation Engineer Laptop & Lab Grant", "[Scholarship] Hardware and cloud compute credits grant for incoming first-generation engineering students (synthetic_demo).", "community_outreach", 25, 11),
    ("Alumni Founders Seed Micro-Grant", "[Scholarship] Non-dilutive INR 50,000 prototype grant for student teams building campus impact solutions (synthetic_demo).", "community_outreach", 10, 3),
]


async def main() -> int:
    env = dotenv_values(ENV_PATH)
    environment = (env.get("ENVIRONMENT") or "development").strip().lower()
    if environment in ("staging", "production"):
        print(f"REFUSED: Demo seeding is forbidden in ENVIRONMENT={environment}")
        return 1

    db_url = (env.get("DATABASE_URL") or "").replace("postgresql+asyncpg://", "postgresql://")
    conn = await asyncpg.connect(db_url, statement_cache_size=0)

    try:
        async with conn.transaction():
            # 1. Update 20 alumni locations to exact 8-country distribution
            for email, cc, cname, city, lat, lng in LOCATION_UPDATES:
                row = await conn.fetchrow("SELECT id::text FROM public.users WHERE email = $1", email)
                if not row:
                    raise RuntimeError(f"Expected seeded alumnus {email} not found in public.users")
                uid = row["id"]
                await conn.execute(
                    """
                    INSERT INTO public.alumni_locations (id, user_id, country_code, country_name, city, latitude, longitude, is_public, updated_at)
                    VALUES (gen_random_uuid(), $1::uuid, $2, $3, $4, $5, $6, TRUE, NOW())
                    ON CONFLICT (user_id) DO UPDATE SET
                        country_code = EXCLUDED.country_code,
                        country_name = EXCLUDED.country_name,
                        city = EXCLUDED.city,
                        latitude = EXCLUDED.latitude,
                        longitude = EXCLUDED.longitude,
                        is_public = TRUE,
                        updated_at = NOW()
                    """,
                    uid, cc, cname, city, lat, lng,
                )

            # Creator for synthetic jobs/events (Sarah Jenkins admin demo account)
            creator = await conn.fetchrow("SELECT id::text FROM public.users WHERE email = 'sarah.jenkins@example.msgi.edu'")
            creator_id = creator["id"] if creator else (await conn.fetchval("SELECT id::text FROM public.users LIMIT 1"))

            # 2. Seed 10 Synthetic Internships (idempotent by deterministic UUID)
            now = datetime.now(timezone.utc)
            deadline = now + timedelta(days=45)
            for idx, (title, company, location, country, workplace, skills, desc) in enumerate(SYNTHETIC_INTERNSHIPS, start=1):
                jid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"msgi-demo-internship:{idx}:{title}"))
                await conn.execute(
                    """
                    INSERT INTO public.jobs (
                        id, creator_id, title, company, location, country,
                        opportunity_type, workplace_type, description,
                        requirements, required_skills, application_deadline,
                        is_active, is_verified_listing, created_at, updated_at
                    )
                    VALUES (
                        $1::uuid, $2::uuid, $3, $4, $5, $6,
                        'internship', $7, $8,
                        $9::text[], $10::text[], $11,
                        TRUE, FALSE, NOW(), NOW()
                    )
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        company = EXCLUDED.company,
                        location = EXCLUDED.location,
                        country = EXCLUDED.country,
                        opportunity_type = 'internship',
                        workplace_type = EXCLUDED.workplace_type,
                        description = EXCLUDED.description,
                        requirements = EXCLUDED.requirements,
                        required_skills = EXCLUDED.required_skills,
                        is_active = TRUE,
                        updated_at = NOW()
                    """,
                    jid, creator_id, title, company, location, country, workplace, desc,
                    ["Provenance: synthetic_demo", "Currently enrolled MSGI student"], skills, deadline,
                )

            # 3. Seed 10 Synthetic Referral Opportunities (stored as full_time with explicit Alumni Referral tag)
            for idx, (title, company, location, country, referrer, skills) in enumerate(SYNTHETIC_REFERRALS, start=1):
                jid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"msgi-demo-referral:{idx}:{title}"))
                desc = f"Alumni Referral Opportunity via {referrer} ({company}). Synthetic demo referral listing."
                reqs = [f"Alumni Referral • Referrer: {referrer}", "Provenance: synthetic_demo", "Attach updated resume & portfolio"]
                await conn.execute(
                    """
                    INSERT INTO public.jobs (
                        id, creator_id, title, company, location, country,
                        opportunity_type, workplace_type, description,
                        requirements, required_skills, application_deadline,
                        is_active, is_verified_listing, created_at, updated_at
                    )
                    VALUES (
                        $1::uuid, $2::uuid, $3, $4, $5, $6,
                        'full_time', 'hybrid', $7,
                        $8::text[], $9::text[], $10,
                        TRUE, FALSE, NOW(), NOW()
                    )
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        company = EXCLUDED.company,
                        location = EXCLUDED.location,
                        country = EXCLUDED.country,
                        description = EXCLUDED.description,
                        requirements = EXCLUDED.requirements,
                        required_skills = EXCLUDED.required_skills,
                        is_active = TRUE,
                        updated_at = NOW()
                    """,
                    jid, creator_id, title, company, location, country, desc, reqs, skills, deadline,
                )

            # 4. Seed 15 Synthetic Mentors (5 Career, 5 Higher Studies, 5 Startups)
            for email, topics, bio in SYNTHETIC_MENTORS:
                row = await conn.fetchrow(
                    """
                    SELECT u.id::text AS uid, ap.id::text AS aid
                    FROM public.users u
                    JOIN public.alumni_profiles ap ON ap.user_id = u.id
                    WHERE u.email = $1
                    """,
                    email,
                )
                if not row:
                    raise RuntimeError(f"Mentor base alumnus {email} missing")
                await conn.execute(
                    """
                    INSERT INTO public.mentor_profiles (
                        id, alumni_id, user_id, is_accepting_requests,
                        max_active_mentees, current_active_mentees,
                        advisory_topics, preferred_frequency, bio,
                        created_at, updated_at
                    )
                    VALUES (
                        gen_random_uuid(), $1::uuid, $2::uuid, TRUE,
                        5, 0, $3::text[], 'bi-weekly', $4, NOW(), NOW()
                    )
                    ON CONFLICT (user_id) DO UPDATE SET
                        is_accepting_requests = TRUE,
                        max_active_mentees = 5,
                        advisory_topics = EXCLUDED.advisory_topics,
                        bio = EXCLUDED.bio,
                        updated_at = NOW()
                    """,
                    row["aid"], row["uid"], topics, bio,
                )

            # 5. Seed 10 Synthetic Events (keep existing Global MSGI Tech Summit & add/update 9 deterministic events -> 10 total)
            existing_events = await conn.fetchval("SELECT COUNT(*) FROM public.events")
            target_events = SYNTHETIC_EVENTS[:9] if existing_events >= 1 else SYNTHETIC_EVENTS
            for idx, (title, ev_type, desc, location, is_virtual, day_offset) in enumerate(target_events, start=1):
                eid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"msgi-demo-event:{idx}:{title}"))
                start_dt = now + timedelta(days=day_offset, hours=10)
                end_dt = start_dt + timedelta(hours=2)
                await conn.execute(
                    """
                    INSERT INTO public.events (
                        id, organizer_id, title, event_type, description,
                        location, is_virtual, start_time, end_time,
                        max_capacity, current_registrations, is_published,
                        created_at, updated_at
                    )
                    VALUES (
                        $1::uuid, $2::uuid, $3, $4, $5,
                        $6, $7, $8, $9,
                        150, 0, TRUE, NOW(), NOW()
                    )
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        event_type = EXCLUDED.event_type,
                        description = EXCLUDED.description,
                        location = EXCLUDED.location,
                        is_virtual = EXCLUDED.is_virtual,
                        start_time = EXCLUDED.start_time,
                        end_time = EXCLUDED.end_time,
                        is_published = TRUE,
                        updated_at = NOW()
                    """,
                    eid, creator_id, title, ev_type, desc, location, is_virtual, start_dt, end_dt,
                )

            # 6. Seed Startup Hub (5 Startups + 5 Co-founders + 5 Investors = 15 total)
            for idx, (name, industry, stage, tagline, website, seeking_mentors, seeking_talent, is_verified) in enumerate(
                SYNTHETIC_STARTUPS + SYNTHETIC_COFOUNDERS + SYNTHETIC_INVESTORS, start=1
            ):
                sid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"msgi-demo-startup:{idx}:{name}"))
                await conn.execute(
                    """
                    INSERT INTO public.startups (
                        id, name, founder_id, industry, stage, tagline, website_url,
                        seeking_mentors, seeking_talent, is_verified, created_at
                    )
                    VALUES ($1::uuid, $2, $3::uuid, $4, $5, $6, $7, $8, $9, $10, NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        industry = EXCLUDED.industry,
                        stage = EXCLUDED.stage,
                        tagline = EXCLUDED.tagline,
                        website_url = EXCLUDED.website_url,
                        seeking_mentors = EXCLUDED.seeking_mentors,
                        seeking_talent = EXCLUDED.seeking_talent,
                        is_verified = EXCLUDED.is_verified
                    """,
                    sid, name, creator_id, industry, stage, tagline, website,
                    seeking_mentors, seeking_talent, is_verified,
                )

            # 7. Seed Learning Academy (7 new courses -> 10 total)
            for rid, title, provider, skill, difficulty, hours, url, rating in SYNTHETIC_COURSES:
                await conn.execute(
                    """
                    INSERT INTO public.learning_resources (
                        id, resource_id, title, provider, target_skill,
                        difficulty, duration_hours, url, rating, created_at
                    )
                    VALUES (gen_random_uuid(), $1, $2, $3, $4, $5, $6, $7, $8, NOW())
                    ON CONFLICT (resource_id) DO UPDATE SET
                        title = EXCLUDED.title,
                        provider = EXCLUDED.provider,
                        target_skill = EXCLUDED.target_skill,
                        difficulty = EXCLUDED.difficulty,
                        duration_hours = EXCLUDED.duration_hours,
                        url = EXCLUDED.url,
                        rating = EXCLUDED.rating
                    """,
                    rid, title, provider, skill, difficulty, hours, url, rating,
                )

            # 8. Seed Communities (8 new communities -> 10 total)
            for name, slug, desc, category, member_count, topics in SYNTHETIC_COMMUNITIES:
                await conn.execute(
                    """
                    INSERT INTO public.communities (
                        id, name, slug, description, category, is_private,
                        creator_id, member_count, topics, created_at
                    )
                    VALUES (gen_random_uuid(), $1, $2, $3, $4, FALSE, $5::uuid, $6, $7::text[], NOW())
                    ON CONFLICT (slug) DO UPDATE SET
                        name = EXCLUDED.name,
                        description = EXCLUDED.description,
                        category = EXCLUDED.category,
                        topics = EXCLUDED.topics
                    """,
                    name, slug, desc, category, creator_id, member_count, topics,
                )

            # 9. Seed Social Impact (4 new volunteer + 5 scholarships -> 10 total)
            for idx, (title, desc, ptype, target_v, current_v) in enumerate(
                SYNTHETIC_IMPACT_VOLUNTEER + SYNTHETIC_IMPACT_SCHOLARSHIPS, start=1
            ):
                pid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"msgi-demo-impact:{idx}:{title}"))
                await conn.execute(
                    """
                    INSERT INTO public.impact_programmes (
                        id, title, description, coordinator_id, programme_type,
                        target_volunteers, current_volunteers, is_active, created_at
                    )
                    VALUES ($1::uuid, $2, $3, $4::uuid, $5, $6, $7, TRUE, NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        description = EXCLUDED.description,
                        programme_type = EXCLUDED.programme_type,
                        target_volunteers = EXCLUDED.target_volunteers,
                        is_active = TRUE
                    """,
                    pid, title, desc, creator_id, ptype, target_v, current_v,
                )

        # Print verified summary counts
        loc_dist = await conn.fetch("SELECT country_name, COUNT(*) AS cnt FROM public.alumni_locations WHERE is_public = TRUE GROUP BY country_name ORDER BY cnt DESC, country_name")
        intern_cnt = await conn.fetchval("SELECT COUNT(*) FROM public.jobs WHERE opportunity_type = 'internship' AND is_active = TRUE")
        ref_cnt = await conn.fetchval("SELECT COUNT(*) FROM public.jobs WHERE is_active = TRUE AND array_to_string(requirements, ' ') ILIKE '%Alumni Referral%'")
        mentor_cnt = await conn.fetchval("SELECT COUNT(*) FROM public.mentor_profiles WHERE is_accepting_requests = TRUE")
        event_cnt = await conn.fetchval("SELECT COUNT(*) FROM public.events WHERE is_published = TRUE")
        startup_cnt = await conn.fetchval("SELECT COUNT(*) FROM public.startups")
        learning_cnt = await conn.fetchval("SELECT COUNT(*) FROM public.learning_resources")
        community_cnt = await conn.fetchval("SELECT COUNT(*) FROM public.communities")
        impact_cnt = await conn.fetchval("SELECT COUNT(*) FROM public.impact_programmes WHERE is_active = TRUE")
        print("COUNTRY_DIST:", [(r["country_name"], r["cnt"]) for r in loc_dist])
        print(f"COUNTS: internships={intern_cnt}, referrals={ref_cnt}, mentors={mentor_cnt}, events={event_cnt}, startups={startup_cnt}, learning={learning_cnt}, communities={community_cnt}, impact={impact_cnt}")
    finally:
        await conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
