"""
MSGI One — Deterministic 1,000 Alumni + 1,000 MSEC Student Synthetic Dataset Generator.
Supports SOP Parameter 2 ("Response speed and performance with larger datasets")
while keeping all synthetic records clearly labelled as `synthetic_demo`.
"""

from typing import Any, Dict, List

_FIRST_NAMES = [
    "Aarav", "Aditi", "Akash", "Ananya", "Arjun", "Arvind", "Aswin", "Bhavya",
    "Deepak", "Divya", "Gautam", "Gayathri", "Harish", "Harini", "Ishaan", "Janani",
    "Karthik", "Kavya", "Keerthana", "Kiran", "Lakshmi", "Madhav", "Meenakshi", "Mithun",
    "Nandini", "Naveen", "Neha", "Nikhil", "Nithya", "Pooja", "Pranav", "Priya",
    "Rahul", "Rakshitha", "Ramesh", "Rhea", "Rohan", "Sahana", "Sanjay", "Shreya",
    "Siddharth", "Sneha", "Srinivas", "Subhash", "Swathi", "Tarun", "Varun", "Vidya",
    "Vignesh", "Vikram", "Vishal", "Yamini",
]

_LAST_NAMES = [
    "Subramanian", "Sundaram", "Natarajan", "Venkatesh", "Balasubramanian", "Krishnamurthy",
    "Raghavan", "Srinivasan", "Narayanan", "Chandrasekhar", "Iyengar", "Iyer", "Menon",
    "Nair", "Reddy", "Sharma", "Kulkarni", "Patel", "Desai", "Mehta", "Joshi", "Verma",
    "Gupta", "Rao", "Pillai", "Rajagopal", "Anand", "Murugan", "Selvam", "Kumar",
]

_DEPARTMENTS = [
    "Computer Science",
    "Information Technology",
    "AI & Data Science",
    "ECE",
    "EEE",
    "Mechanical Engineering",
    "Civil Engineering",
]

_COMPANIES = [
    ("Google", "Artificial Intelligence"),
    ("Microsoft", "Cloud Computing"),
    ("Amazon", "E-Commerce"),
    ("Rakuten Symphony", "Artificial Intelligence"),
    ("Zoho", "SaaS & Enterprise"),
    ("Freshworks", "SaaS & Enterprise"),
    ("Bosch Mobility", "Automotive & AI"),
    ("NVIDIA", "Semiconductors"),
    ("Qualcomm", "Semiconductors"),
    ("Stripe", "FinTech"),
    ("Atlassian", "Cloud Computing"),
    ("Flipkart", "E-Commerce"),
    ("Swiggy", "E-Commerce"),
    ("TCS Research", "Artificial Intelligence"),
    ("Razorpay", "FinTech"),
    ("Grab", "Mobility & Cloud"),
    ("Mercari", "E-Commerce"),
    ("CrowdStrike", "Cybersecurity"),
]

_LOCATIONS = [
    ("Chennai", "India"),
    ("Bengaluru", "India"),
    ("Hyderabad", "India"),
    ("Pune", "India"),
    ("Tokyo", "Japan"),
    ("San Francisco", "United States"),
    ("Seattle", "United States"),
    ("Berlin", "Germany"),
    ("Singapore", "Singapore"),
    ("London", "United Kingdom"),
    ("Toronto", "Canada"),
    ("Sydney", "Australia"),
]

_DESIGNATIONS = [
    "Software Engineer",
    "Senior Software Engineer",
    "Staff AI Engineer",
    "Machine Learning Engineer",
    "Product Manager",
    "Cloud Solutions Architect",
    "Data Scientist",
    "DevOps & SRE Lead",
    "Robotics Engineer",
    "Embedded Systems Engineer",
    "Co-Founder & CTO",
    "Founder & CEO",
]

_SKILL_PACKS = [
    ["Python", "FastAPI", "PostgreSQL", "Docker", "System Design"],
    ["PyTorch", "Machine Learning", "LangGraph", "NLP", "Python"],
    ["TypeScript", "React Native", "Node.js", "GraphQL", "AWS"],
    ["Java", "Spring Boot", "Kafka", "Microservices", "Kubernetes"],
    ["Go", "Distributed Systems", "GCP", "Terraform", "Kubernetes"],
    ["Embedded C++", "ROS 2", "VLSI", "Control Systems", "Python"],
    ["Product Strategy", "Cloud Architecture", "Azure", "Agile", "AI Ops"],
    ["Cybersecurity", "Zero Trust", "Cloud Security", "Linux", "Python"],
]

_HIGHER_STUDIES_DEGREES = [
    "M.S. Computer Science (Stanford)",
    "M.S. Autonomous Systems (TU Munich)",
    "M.Tech AI (IIT Madras)",
    "MBA Tech Management (IIM Bangalore)",
    "Ph.D. Machine Learning (NUS)",
]

_CAREER_GOALS = [
    "AI Systems & Backend Engineer",
    "Machine Learning Engineer / MS in AI",
    "Cloud & DevOps Architect",
    "Full-Stack Product Engineer",
    "Robotics & Autonomous Hardware",
    "FinTech Backend & Distributed Systems",
    "Data Science & Analytics Lead",
    "Cybersecurity & Cloud Defense Engineer",
]


def build_synthetic_alumni_records(base_records: List[Dict[str, Any]], target_total: int = 1000) -> List[Dict[str, Any]]:
    """Expand base alumni records deterministically up to `target_total` (default 1,000)."""
    records = list(base_records)
    existing_ids = {r["id"] for r in records}
    needed = max(0, target_total - len(records))

    for i in range(needed):
        fn = _FIRST_NAMES[(i * 7 + 3) % len(_FIRST_NAMES)]
        ln = _LAST_NAMES[(i * 11 + 5) % len(_LAST_NAMES)]
        dept = _DEPARTMENTS[i % len(_DEPARTMENTS)]
        company, industry = _COMPANIES[(i * 3) % len(_COMPANIES)]
        city, country = _LOCATIONS[(i * 5) % len(_LOCATIONS)]
        title = _DESIGNATIONS[(i * 7) % len(_DESIGNATIONS)]
        skills = _SKILL_PACKS[i % len(_SKILL_PACKS)]
        grad_year = 2012 + (i % 13)  # 2012..2024

        is_entrepreneur = "Founder" in title
        is_higher_studies = (i % 5 == 0) and not is_entrepreneur
        degree = _HIGHER_STUDIES_DEGREES[i % len(_HIGHER_STUDIES_DEGREES)] if is_higher_studies else (
            "B.E." if dept in ("ECE", "EEE", "Mechanical Engineering", "Civil Engineering") else "B.Tech"
        )
        if is_entrepreneur:
            company = f"{fn}Labs AI" if i % 2 == 0 else f"MSEC Venture {i + 1}"

        rec_id = f"alumni-syn-{i + 1:04d}"
        if rec_id in existing_ids:
            continue

        advisory_topics = []
        mentor_opt_in = (i % 4 != 3)
        if mentor_opt_in:
            advisory_topics = [f"{dept} Career Path", f"{industry} Interviews"]
            if is_higher_studies:
                advisory_topics.append("Higher Studies & MS Applications")
            if is_entrepreneur:
                advisory_topics.append("Startups & Entrepreneurship")

        records.append(
            {
                "id": rec_id,
                "user_id": f"user-syn-alumni-{i + 1:04d}",
                "full_name": f"{fn} {ln} (Demo)",
                "avatar_url": None,
                "graduation_year": grad_year,
                "degree": degree,
                "major": dept,
                "headline": f"{title} at {company}" + (f" • {degree}" if is_higher_studies else ""),
                "current_company": company,
                "current_title": title,
                "industry": industry,
                "country": country,
                "city": city,
                "skills": list(skills),
                "is_verified": True,
                "mentor_opt_in": mentor_opt_in,
                "is_profile_public": True,
                "is_higher_studies": is_higher_studies,
                "is_entrepreneur": is_entrepreneur,
                "provenance": "synthetic_demo",
                "bio": f"MSEC {dept} Class of {grad_year} alumnus working as {title} in {city}, {country}.",
                "advisory_topics": advisory_topics,
            }
        )
    return records


def build_synthetic_student_records(target_total: int = 1000) -> List[Dict[str, Any]]:
    """Generate `target_total` (default 1,000) deterministic MSEC student records."""
    base_students: List[Dict[str, Any]] = [
        {
            "id": "stu-demo-01",
            "user_id": "00000000-0000-0000-0000-000000000001",
            "full_name": "Alex Rivera (Demo)",
            "department": "Computer Science",
            "degree_program": "B.Tech",
            "roll_number": "311523104001",
            "year_of_study": "3rd Year",
            "enrollment_year": 2023,
            "expected_graduation_year": 2027,
            "skills": ["Python", "FastAPI", "React Native", "SQL"],
            "career_goal": "AI Systems & Backend Engineer",
            "provenance": "synthetic_demo",
        },
        {
            "id": "stu-demo-02",
            "user_id": "stu-demo-002",
            "full_name": "Aishwarya Sundaram (Demo)",
            "department": "AI & Data Science",
            "degree_program": "B.Tech",
            "roll_number": "311522243014",
            "year_of_study": "4th Year",
            "enrollment_year": 2022,
            "expected_graduation_year": 2026,
            "skills": ["PyTorch", "LangGraph", "Python", "NLP"],
            "career_goal": "Machine Learning Engineer / MS in AI",
            "provenance": "synthetic_demo",
        },
        {
            "id": "stu-demo-03",
            "user_id": "stu-demo-003",
            "full_name": "Pranav Venkatesh (Demo)",
            "department": "Information Technology",
            "degree_program": "B.Tech",
            "roll_number": "311523205022",
            "year_of_study": "3rd Year",
            "enrollment_year": 2023,
            "expected_graduation_year": 2027,
            "skills": ["TypeScript", "AWS", "Docker", "Kubernetes"],
            "career_goal": "Cloud & DevOps Architect",
            "provenance": "synthetic_demo",
        },
        {
            "id": "stu-demo-04",
            "user_id": "stu-demo-004",
            "full_name": "Harini Balasubramanian (Demo)",
            "department": "ECE",
            "degree_program": "B.E.",
            "roll_number": "311522106009",
            "year_of_study": "4th Year",
            "enrollment_year": 2022,
            "expected_graduation_year": 2026,
            "skills": ["Embedded C++", "ROS 2", "VLSI", "Python"],
            "career_goal": "Robotics & Autonomous Hardware",
            "provenance": "synthetic_demo",
        },
        {
            "id": "stu-demo-05",
            "user_id": "stu-demo-005",
            "full_name": "Siddharth Natarajan (Demo)",
            "department": "Computer Science",
            "degree_program": "B.E.",
            "roll_number": "311524104031",
            "year_of_study": "2nd Year",
            "enrollment_year": 2024,
            "expected_graduation_year": 2028,
            "skills": ["Java", "Spring Boot", "PostgreSQL", "System Design"],
            "career_goal": "Backend Software Engineer",
            "provenance": "synthetic_demo",
        },
    ]

    ordinal_map = {1: "1st Year", 2: "2nd Year", 3: "3rd Year", 4: "4th Year"}
    dept_codes = {
        "Computer Science": "104",
        "Information Technology": "205",
        "AI & Data Science": "243",
        "ECE": "106",
        "EEE": "105",
        "Mechanical Engineering": "114",
        "Civil Engineering": "103",
    }

    records = list(base_students)
    needed = max(0, target_total - len(records))
    for i in range(needed):
        fn = _FIRST_NAMES[(i * 5 + 2) % len(_FIRST_NAMES)]
        ln = _LAST_NAMES[(i * 9 + 4) % len(_LAST_NAMES)]
        dept = _DEPARTMENTS[i % len(_DEPARTMENTS)]
        year_num = (i % 4) + 1  # 1..4
        enrollment_year = 2027 - year_num  # 2026->1st, 2025->2nd, 2024->3rd, 2023->4th (or 2022..2025)
        grad_year = enrollment_year + 4
        year_label = ordinal_map[year_num]
        degree = "B.E." if dept in ("ECE", "EEE", "Mechanical Engineering", "Civil Engineering") else "B.Tech"
        roll_no = f"3115{str(enrollment_year)[-2:]}{dept_codes[dept]}{100 + (i % 899):03d}"
        skills = _SKILL_PACKS[(i + 2) % len(_SKILL_PACKS)]
        goal = _CAREER_GOALS[i % len(_CAREER_GOALS)]

        records.append(
            {
                "id": f"stu-syn-{i + 1:04d}",
                "user_id": f"user-syn-stu-{i + 1:04d}",
                "full_name": f"{fn} {ln} (Demo)",
                "department": dept,
                "degree_program": degree,
                "roll_number": roll_no,
                "year_of_study": year_label,
                "enrollment_year": enrollment_year,
                "expected_graduation_year": grad_year,
                "skills": list(skills),
                "career_goal": goal,
                "provenance": "synthetic_demo",
            }
        )
    return records
