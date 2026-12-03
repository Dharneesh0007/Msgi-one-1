"""
MSGI One — External Learning Provider Discovery & Resume-Aware Learning Advisor
Uses the 114-course verified catalog across Udemy, Coursera, edX, and NPTEL,
ranks courses from the user's saved resume and career goals, and supports pagination
without scraping or fabricating ratings/prices.
"""

from typing import Any, Dict, List, Optional, Set
from urllib.parse import quote_plus

from src.ai.provider import provider
from src.core.config import settings
from src.core.dependencies import AuthenticatedUser
from src.db.local_kv_store import load_namespace, save_item
from src.services.learning_catalog_data import VERIFIED_COURSE_CATALOG
from src.services.resume_service import _RESUME_VERSIONS_STORE

_BOOKMARKS_STORE: Dict[str, Set[str]] = {
    uid: set(ids) for uid, ids in load_namespace("bookmarks").items()
}


def build_provider_search_links(query: str) -> List[Dict[str, str]]:
    q = quote_plus(query.strip() or "AI Engineering")
    return [
        {"provider": "Coursera", "url": f"https://www.coursera.org/search?query={q}"},
        {"provider": "Udemy", "url": f"https://www.udemy.com/courses/search/?q={q}"},
        {"provider": "edX", "url": f"https://www.edx.org/search?q={q}"},
        {"provider": "NPTEL", "url": "https://nptel.ac.in/courses"},
    ]


def _extract_user_resume_context(user: AuthenticatedUser) -> Dict[str, Any]:
    resumes = _RESUME_VERSIONS_STORE.get(user.id, [])
    existing_skills: List[str] = []
    target_role: Optional[str] = None
    if resumes:
        inp = resumes[0].get("input_profile", {})
        existing_skills = list(
            dict.fromkeys(
                [
                    *inp.get("technical_skills", []),
                    *inp.get("programming_languages", []),
                    *inp.get("tools", []),
                ]
            )
        )
        preferred = inp.get("preferred_roles") or []
        target_role = resumes[0].get("target_role") or inp.get("target_role") or (preferred[0] if preferred else None)
    return {
        "existing_skills": existing_skills,
        "target_role": target_role or "Software & AI Engineering",
        "has_resume": bool(resumes),
    }


def _score_course_for_user(course: Dict[str, Any], ctx: Dict[str, Any]) -> tuple[int, str]:
    existing_lower = {s.lower() for s in ctx["existing_skills"]}
    target_lower = (ctx["target_role"] or "").lower()
    course_skills = course.get("skills", [])

    score = 40
    reasons: List[str] = []

    role_tokens = [w for w in target_lower.split() if len(w) > 2]
    hay = f"{course['title']} {course['subject']} {course['description']} {' '.join(course_skills)}".lower()
    role_hits = sum(1 for tok in role_tokens if tok in hay)
    if role_hits:
        score += min(30, role_hits * 12)
        reasons.append(f"Aligns with {ctx['target_role']}")

    gap_skills = [s for s in course_skills if s.lower() not in existing_lower]
    overlap_skills = [s for s in course_skills if s.lower() in existing_lower]
    if gap_skills and (role_hits or overlap_skills):
        score += min(25, len(gap_skills) * 8)
        reasons.append(f"Builds missing skill(s): {', '.join(gap_skills[:2])}")
    elif overlap_skills:
        score += 10
        reasons.append(f"Deepens {', '.join(overlap_skills[:2])}")

    if not existing_lower and course["difficulty"] == "Beginner":
        score += 10
        reasons.append("Strong starting foundation")
    elif existing_lower and course["difficulty"] in ("Intermediate", "Advanced"):
        score += 8

    why = "; ".join(reasons) if reasons else f"Verified {course['subject']} curriculum from {course['provider']}"
    return min(99, score), why


def search_external_courses(
    viewer: AuthenticatedUser,
    query: Optional[str] = None,
    provider_name: Optional[str] = None,
    subject: Optional[str] = None,
    difficulty: Optional[str] = None,
    category: Optional[str] = None,
    saved_only: bool = False,
    page: int = 1,
    limit: int = 12,
) -> Dict[str, Any]:
    saved_ids = _BOOKMARKS_STORE.get(viewer.id, set())
    ctx = _extract_user_resume_context(viewer)

    scored_items: List[Dict[str, Any]] = []
    for c in VERIFIED_COURSE_CATALOG:
        if provider_name and c["provider"].lower() != provider_name.strip().lower():
            continue
        if subject and subject.strip().lower() not in c["subject"].lower():
            continue
        if difficulty and c["difficulty"].lower() != difficulty.strip().lower():
            continue
        if category and category != "recommended_for_you" and c.get("category") != category:
            continue
        if saved_only and c["id"] not in saved_ids:
            continue
        if query and query.strip():
            q = query.strip().lower()
            hay = f"{c['title']} {c['description']} {c['subject']} {' '.join(c['skills'])}".lower()
            if q not in hay:
                continue

        score, why = _score_course_for_user(c, ctx)
        scored_items.append(
            {
                **c,
                "is_saved": c["id"] in saved_ids,
                "relevance_score": score,
                "why_relevant": why,
            }
        )

    scored_items.sort(key=lambda x: x["relevance_score"], reverse=True)
    total = len(scored_items)
    total_pages = max(1, (total + limit - 1) // limit)
    safe_page = max(1, min(page, total_pages))
    start = (safe_page - 1) * limit
    paged = scored_items[start : start + limit]

    return {
        "courses": paged,
        "total": total,
        "catalog_size": len(VERIFIED_COURSE_CATALOG),
        "page": safe_page,
        "limit": limit,
        "total_pages": total_pages,
        "resume_context": ctx,
        "subjects": sorted({c["subject"] for c in VERIFIED_COURSE_CATALOG}),
        "provider_search_links": build_provider_search_links(query or subject or ctx["target_role"]),
    }


def toggle_course_bookmark(user: AuthenticatedUser, course_id: str) -> Dict[str, Any]:
    saved = _BOOKMARKS_STORE.setdefault(user.id, set())
    if course_id in saved:
        saved.discard(course_id)
        is_saved = False
    else:
        saved.add(course_id)
        is_saved = True
    save_item("bookmarks", user.id, sorted(saved))
    return {"course_id": course_id, "is_saved": is_saved}


def get_ai_learning_advice(user: AuthenticatedUser, goal: str) -> Dict[str, Any]:
    """Recommend structured external learning pathway grounded in user's resume skills and career goal."""
    ctx = _extract_user_resume_context(user)
    user_skills = ctx["existing_skills"]
    goal_lower = goal.lower()
    user_skill_lower = {s.lower() for s in user_skills}

    scored: List[tuple[int, Dict[str, Any]]] = []
    for c in VERIFIED_COURSE_CATALOG:
        relevance = 0
        for sk in c["skills"]:
            if sk.lower() in goal_lower:
                relevance += 4
            if sk.lower() not in user_skill_lower:
                relevance += 2
        if any(w in c["title"].lower() or w in c["subject"].lower() for w in goal_lower.split() if len(w) > 2):
            relevance += 3
        scored.append((relevance, c))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    top_courses = [c for _, c in scored[:6]]

    rationale = (
        f"Based on your goal '{goal}'"
        + (f" and current resume skills ({', '.join(user_skills[:4])})" if user_skills else "")
        + ", this pathway prioritizes closing core skill gaps with verified courses across NPTEL, Coursera, edX, and Udemy."
    )
    ai_mode = "deterministic"

    if provider.provider_mode == "gemini" and settings.GEMINI_API_KEY:
        try:
            client = provider._get_client()
            titles = ", ".join(f"{c['title']} ({c['provider']})" for c in top_courses)
            resp = client.models.generate_content(
                model=provider.model_name,
                contents=(
                    f"User goal: {goal}. Known skills: {user_skills}. "
                    f"Recommended courses: {titles}. "
                    "Write a concise 2-sentence explanation of why this sequence helps achieve the goal without inventing any course ratings or prices."
                ),
            )
            if resp and resp.text:
                rationale = resp.text.strip()
                ai_mode = "gemini"
        except Exception:
            ai_mode = "deterministic"

    return {
        "goal": goal,
        "known_skills": user_skills,
        "rationale": rationale,
        "recommended_pathway": top_courses,
        "ai_mode": ai_mode,
    }
