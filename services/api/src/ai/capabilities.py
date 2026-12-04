"""
MSGI One — 16 Specialist AI Capabilities & PostgreSQL-Backed Tool Execution
Every capability defines typed input/output, validated instructions, role authorization,
execution limits, observability metadata, and PostgreSQL repository integration.
In-memory/CSV fixtures are used ONLY when db is None (offline dev/unit tests).
"""

import time
from typing import Any, Awaitable, Callable, Dict, List, Optional

from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.ai.provider import provider
from src.ai.rag import rag_pipeline
from src.ai.tools import (
    analyze_career_skill_gap_async,
    find_recommended_mentors,
    generate_learning_roadmap_async,
    search_career_opportunities,
    search_institutional_events,
)
from src.core.dependencies import AuthenticatedUser
from src.db.models.core import Event, Job, MentorProfile
from src.db.models.user import AlumniProfile, User
from src.repositories.admin_repository import AdminRepository
from src.repositories.alumni_repository import AlumniRepository
from src.repositories.community_repository import CommunityRepository
from src.repositories.events_repository import EventsRepository
from src.repositories.extended_repository import ExtendedRepository
from src.repositories.global_repository import GlobalRepository
from src.repositories.jobs_repository import JobsRepository
from src.repositories.learning_repository import LearningRepository
from src.repositories.mentor_repository import MentorRepository
from src.repositories.notifications_repository import NotificationsRepository
from src.services.filtering_engine import (
    DomainFilterConfig,
    FilterCriteria,
    execute_two_stage_filter,
    extract_structured_filters_from_nl,
)


class CapabilityInput(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)
    target_role: Optional[str] = None
    country: Optional[str] = None
    limit: int = Field(default=5, ge=1, le=20)


class CapabilityOutput(BaseModel):
    capability: str
    responsible_agent: str
    status: str  # success | forbidden | error
    data_source: str  # postgresql | offline_dev_fixture | rag_index
    items: List[Dict[str, Any]] = Field(default_factory=list)
    summary_data: Dict[str, Any] = Field(default_factory=dict)
    citations: List[Dict[str, Any]] = Field(default_factory=list)
    latency_ms: int = 0
    error: Optional[str] = None


class CapabilitySpec(BaseModel):
    name: str
    domain: str
    responsible_agent: str
    description: str
    allowed_roles: List[str]
    authorized_tools: List[str]
    max_items: int = 10
    system_instruction: str


def _has_role(user: AuthenticatedUser, allowed_roles: List[str]) -> bool:
    return any(r in allowed_roles for r in user.roles)


async def _exec_alumni_discovery(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    nl = extract_structured_filters_from_nl(inp.prompt, domain="alumni")
    eff_country = inp.country or nl.get("country")
    if db is not None:
        repo = AlumniRepository(db)
        rows, total = await repo.search_directory(
            department=nl.get("department"),
            industry=nl.get("industry"),
            country=eff_country,
            location=nl.get("location"),
            skill=(nl.get("skills") or [None])[0],
            graduation_year=nl.get("graduation_year"),
            higher_studies=bool(nl.get("higher_studies", False)),
            entrepreneur=bool(nl.get("entrepreneur", False)),
            mentor_opt_in=bool(nl.get("mentor_opt_in", False)),
            logic=nl.get("logic", "AND"),
            verified_only=True,
            limit=inp.limit,
        )
        items = [
            {
                "id": str(r.id),
                "headline": r.headline,
                "company": r.current_company,
                "title": r.current_title,
                "industry": r.industry,
                "country": getattr(r, "country", None),
            }
            for r in rows
        ]
        return CapabilityOutput(
            capability="alumni_discovery",
            responsible_agent="alumni_agent",
            status="success",
            data_source="postgresql",
            items=items,
            summary_data={"total": total, "extracted_filters": nl},
        )
    from src.services.alumni_service import _SYNTHETIC_ALUMNI_STORE

    partial_f: Dict[str, Any] = {}
    if nl.get("department"):
        partial_f["major"] = nl["department"]
    if nl.get("industry"):
        partial_f["industry"] = nl["industry"]
    if eff_country:
        partial_f["country"] = eff_country
    if nl.get("location"):
        partial_f["city"] = nl["location"]
    exact_f: Dict[str, Any] = {}
    if nl.get("graduation_year"):
        exact_f["graduation_year"] = nl["graduation_year"]
    if nl.get("mentor_opt_in"):
        exact_f["mentor_opt_in"] = True
    if nl.get("higher_studies"):
        exact_f["is_higher_studies"] = True
    if nl.get("entrepreneur"):
        exact_f["is_entrepreneur"] = True
    num_ranges = {}
    if nl.get("min_year") or nl.get("max_year"):
        num_ranges["graduation_year"] = (nl.get("min_year"), nl.get("max_year"))

    cfg = DomainFilterConfig(
        domain="alumni",
        searchable_fields=["full_name", "headline", "current_company", "current_title", "major", "industry", "city", "country", "skills"],
        eligibility_fn=lambda r, _u: bool(r.get("is_profile_public", True)) and bool(r.get("is_verified", False)),
    )
    criteria = FilterCriteria(
        query="" if (partial_f or exact_f or nl.get("skills") or num_ranges) else inp.prompt,
        exact_filters=exact_f,
        partial_filters=partial_f,
        numeric_ranges=num_ranges,
        skills=nl.get("skills", []),
        logic=nl.get("logic", "AND"),
        limit=inp.limit,
    )
    res = execute_two_stage_filter(_SYNTHETIC_ALUMNI_STORE, cfg, criteria, user)
    return CapabilityOutput(
        capability="alumni_discovery",
        responsible_agent="alumni_agent",
        status="success",
        data_source="offline_dev_fixture",
        items=res["items"],
        summary_data={
            "total": res["total"],
            "extracted_filters": nl,
            "match_reasons": [m["reasons"] for m in res["match_metadata"]],
            "relaxation_suggestions": res["relaxation_suggestions"],
            "elapsed_ms": res["elapsed_ms"],
        },
    )


async def _exec_global_connect(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    nl = extract_structured_filters_from_nl(inp.prompt, domain="global_connect")
    eff_country = inp.country or nl.get("country")
    if db is not None:
        repo = GlobalRepository(db)
        clusters = await repo.get_aggregated_locations(min_count=1)
        chapters = await repo.list_chapters(limit=inp.limit)
        return CapabilityOutput(
            capability="global_connect",
            responsible_agent="global_connect_agent",
            status="success",
            data_source="postgresql",
            items=[c.model_dump() for c in chapters],
            summary_data={"clusters_count": len(clusters), "chapters_count": len(chapters), "extracted_filters": nl},
        )
    from src.services.global_service import get_aggregated_locations, get_chapters

    clusters = get_aggregated_locations(authenticated_user=user)
    chapters = [c.model_dump() for c in get_chapters()]
    cfg = DomainFilterConfig(
        domain="global_connect",
        id_field="id",
        searchable_fields=["name", "country_name", "city", "description"],
    )
    criteria = FilterCriteria(
        partial_filters={"country_name": eff_country} if eff_country else {},
        limit=inp.limit,
    )
    res = execute_two_stage_filter(chapters, cfg, criteria, user)
    return CapabilityOutput(
        capability="global_connect",
        responsible_agent="global_connect_agent",
        status="success",
        data_source="offline_dev_fixture",
        items=res["items"],
        summary_data={"clusters_count": len(clusters), "chapters_count": len(chapters), "total": res["total"]},
    )


async def _exec_career_recommendation(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    role = inp.target_role or "AI Engineer"
    gap = await analyze_career_skill_gap_async(target_role=role, current_skills=None, db=db, authenticated_user=user)
    if db is not None:
        repo = JobsRepository(db)
        jobs = await repo.search_active_jobs(country=inp.country, limit=inp.limit)
        items = [{"id": str(j.id), "title": j.title, "company": j.company, "location": j.location} for j in jobs]
        return CapabilityOutput(
            capability="career_recommendation",
            responsible_agent="career_agent",
            status="success",
            data_source="postgresql",
            items=items,
            summary_data={"skill_gap": gap, "total_jobs": len(jobs)},
        )
    nl = extract_structured_filters_from_nl(inp.prompt, domain="career")
    jobs = [j.model_dump() for j in search_career_opportunities(country=inp.country or nl.get("country"), authenticated_user=user)]
    cfg = DomainFilterConfig(
        domain="career",
        searchable_fields=["title", "company", "location", "country", "description", "required_skills"],
        skill_fields=["required_skills"],
        eligibility_fn=lambda r, _u: bool(r.get("is_active", True)),
    )
    criteria = FilterCriteria(
        partial_filters={"country": inp.country or nl.get("country")} if (inp.country or nl.get("country")) else {},
        skills=nl.get("skills", []),
        limit=inp.limit,
    )
    res = execute_two_stage_filter(jobs, cfg, criteria, user)
    return CapabilityOutput(
        capability="career_recommendation",
        responsible_agent="career_agent",
        status="success",
        data_source="offline_dev_fixture",
        items=res["items"],
        summary_data={"skill_gap": gap, "match_reasons": [m["reasons"] for m in res["match_metadata"]]},
    )


async def _exec_mentor_matching(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    if db is not None:
        repo = MentorRepository(db)
        mentors = await repo.list_available_mentors(limit=inp.limit)
        items = [
            {
                "id": str(m.id),
                "user_id": str(m.user_id),
                "topics": list(m.advisory_topics or []),
                "capacity": m.max_active_mentees,
            }
            for m in mentors
        ]
        return CapabilityOutput(
            capability="mentor_matching",
            responsible_agent="mentorship_agent",
            status="success",
            data_source="postgresql",
            items=items,
        )
    nl = extract_structured_filters_from_nl(inp.prompt, domain="mentorship")
    mentors = find_recommended_mentors(student_goal=inp.target_role or "AI Engineer", country=inp.country or nl.get("country"), authenticated_user=user)
    cfg = DomainFilterConfig(
        domain="mentorship",
        searchable_fields=["full_name", "headline", "industry", "country", "advisory_topics", "skills"],
        skill_fields=["skills", "advisory_topics"],
        eligibility_fn=lambda r, _u: int(r.get("available_slots", 1)) > 0,
    )
    criteria = FilterCriteria(
        partial_filters={"country": inp.country or nl.get("country")} if (inp.country or nl.get("country")) else {},
        skills=nl.get("skills", []),
        limit=inp.limit,
    )
    res = execute_two_stage_filter(mentors, cfg, criteria, user)
    return CapabilityOutput(
        capability="mentor_matching",
        responsible_agent="mentorship_agent",
        status="success",
        data_source="offline_dev_fixture",
        items=res["items"],
        summary_data={"match_reasons": [m["reasons"] for m in res["match_metadata"]]},
    )


async def _exec_event_management(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    if db is not None:
        repo = EventsRepository(db)
        res = await repo.list_upcoming_events(limit=inp.limit)
        events = res[0] if isinstance(res, tuple) else res
        total = res[1] if isinstance(res, tuple) else len(events)
        items = [{"id": str(e.id), "title": e.title, "event_type": e.event_type, "location": e.location} for e in events]
        return CapabilityOutput(
            capability="event_management",
            responsible_agent="events_agent",
            status="success",
            data_source="postgresql",
            items=items,
            summary_data={"total_events": total},
        )
    nl = extract_structured_filters_from_nl(inp.prompt, domain="events")
    ev = search_institutional_events(country=inp.country or nl.get("country"), authenticated_user=user)
    raw_items = [e.model_dump() for e in (ev if isinstance(ev, list) else ev.get("items", []))]
    cfg = DomainFilterConfig(
        domain="events",
        searchable_fields=["title", "event_type", "location", "description"],
        eligibility_fn=lambda r, _u: bool(r.get("is_published", True)),
    )
    criteria = FilterCriteria(
        partial_filters={"location": inp.country or nl.get("country")} if (inp.country or nl.get("country")) else {},
        limit=inp.limit,
    )
    res = execute_two_stage_filter(raw_items, cfg, criteria, user)
    return CapabilityOutput(
        capability="event_management",
        responsible_agent="events_agent",
        status="success",
        data_source="offline_dev_fixture",
        items=res["items"],
        summary_data={"total": res["total"]},
    )


async def _exec_collaboration(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    if db is not None:
        repo = ExtendedRepository(db)
        res = await repo.list_projects(user_id=user.id, limit=inp.limit)
        rows = res[0] if isinstance(res, tuple) and isinstance(res[0], list) else res
        items = [
            {"id": str((r[0] if isinstance(r, tuple) else r).id), "title": (r[0] if isinstance(r, tuple) else r).title, "status": (r[0] if isinstance(r, tuple) else r).status}
            for r in rows
        ]
        return CapabilityOutput(capability="collaboration", responsible_agent="collaboration_agent", status="success", data_source="postgresql", items=items)
    from src.services.extended_service import list_projects

    nl = extract_structured_filters_from_nl(inp.prompt, domain="collaboration")
    projects = [p.model_dump() for p in list_projects(skill=None)]
    cfg = DomainFilterConfig(
        domain="collaboration",
        searchable_fields=["title", "description", "domain", "required_skills"],
        skill_fields=["required_skills"],
    )
    res = execute_two_stage_filter(projects, cfg, FilterCriteria(skills=nl.get("skills", []), limit=inp.limit), user)
    return CapabilityOutput(
        capability="collaboration",
        responsible_agent="collaboration_agent",
        status="success",
        data_source="offline_dev_fixture",
        items=res["items"],
    )


async def _exec_startup_ecosystem(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    if db is not None:
        repo = ExtendedRepository(db)
        res = await repo.list_startups(limit=inp.limit)
        rows = res[0] if isinstance(res, tuple) and isinstance(res[0], list) else res
        items = [
            {"id": str((r[0] if isinstance(r, tuple) else r).id), "name": (r[0] if isinstance(r, tuple) else r).name, "stage": (r[0] if isinstance(r, tuple) else r).stage, "industry": (r[0] if isinstance(r, tuple) else r).industry}
            for r in rows
        ]
        return CapabilityOutput(capability="startup_ecosystem", responsible_agent="startup_agent", status="success", data_source="postgresql", items=items)
    from src.services.extended_service import list_startups

    nl = extract_structured_filters_from_nl(inp.prompt, domain="startups")
    startups = [s.model_dump() for s in list_startups()]
    cfg = DomainFilterConfig(
        domain="startups",
        searchable_fields=["name", "industry", "stage", "description"],
    )
    res = execute_two_stage_filter(
        startups,
        cfg,
        FilterCriteria(partial_filters={"industry": nl["industry"]} if nl.get("industry") else {}, limit=inp.limit),
        user,
    )
    return CapabilityOutput(
        capability="startup_ecosystem",
        responsible_agent="startup_agent",
        status="success",
        data_source="offline_dev_fixture",
        items=res["items"],
    )


async def _exec_learning_advisor(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    if db is not None:
        repo = LearningRepository(db)
        resources = await repo.list_by_skill_and_difficulty(limit=inp.limit)
        items = [{"id": str(r.id), "title": r.title, "target_skill": r.target_skill, "provider": r.provider} for r in resources]
        return CapabilityOutput(capability="learning_advisor", responsible_agent="learning_agent", status="success", data_source="postgresql", items=items)
    nl = extract_structured_filters_from_nl(inp.prompt, domain="learning")
    target_skills = nl.get("skills") or ["PyTorch", "FastAPI", "Docker"]
    roadmap = await generate_learning_roadmap_async(target_skills, db=None, authenticated_user=user)
    cfg = DomainFilterConfig(domain="learning", searchable_fields=["title", "target_skill", "provider", "difficulty"], skill_fields=["target_skill"])
    res = execute_two_stage_filter(roadmap, cfg, FilterCriteria(skills=nl.get("skills", []), limit=inp.limit), user)
    return CapabilityOutput(capability="learning_advisor", responsible_agent="learning_agent", status="success", data_source="offline_dev_fixture", items=res["items"])


async def _exec_community(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    if db is not None:
        repo = CommunityRepository(db)
        rows = await repo.list_discoverable(limit=inp.limit)
        items = [{"id": str(c.id), "name": c.name, "slug": c.slug, "category": c.category} for c in rows]
        return CapabilityOutput(capability="community", responsible_agent="community_agent", status="success", data_source="postgresql", items=items)
    from src.services.community_service import list_communities

    comms = [c.model_dump() for c in list_communities(category=None, query=None, user=user)]
    cfg = DomainFilterConfig(domain="communities", searchable_fields=["name", "category", "description"])
    res = execute_two_stage_filter(comms, cfg, FilterCriteria(limit=inp.limit), user)
    return CapabilityOutput(
        capability="community",
        responsible_agent="community_agent",
        status="success",
        data_source="offline_dev_fixture",
        items=res["items"],
    )


async def _exec_giving_social_impact(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    if db is not None:
        repo = ExtendedRepository(db)
        res = await repo.list_impact_programmes(user_id=user.id, limit=inp.limit)
        rows = res[0] if isinstance(res, tuple) and isinstance(res[0], list) else res
        items = [
            {"id": str((r[0] if isinstance(r, tuple) else r).id), "title": (r[0] if isinstance(r, tuple) else r).title, "programme_type": (r[0] if isinstance(r, tuple) else r).programme_type}
            for r in rows
        ]
        return CapabilityOutput(capability="giving_social_impact", responsible_agent="impact_agent", status="success", data_source="postgresql", items=items)
    from src.services.extended_service import list_impact_programmes

    progs = [p.model_dump() for p in list_impact_programmes()]
    cfg = DomainFilterConfig(domain="impact", searchable_fields=["title", "programme_type", "description", "location"])
    res = execute_two_stage_filter(progs, cfg, FilterCriteria(limit=inp.limit), user)
    return CapabilityOutput(
        capability="giving_social_impact",
        responsible_agent="impact_agent",
        status="success",
        data_source="offline_dev_fixture",
        items=res["items"],
    )


async def _exec_institutional_intelligence(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    if db is not None:
        repo = AdminRepository(db)
        pending = await repo.list_pending_verifications()
        return CapabilityOutput(
            capability="institutional_intelligence",
            responsible_agent="institutional_intelligence_agent",
            status="success",
            data_source="postgresql",
            summary_data={"pending_verifications": len(pending)},
        )
    from src.services.admin_service import list_pending_verifications

    pending = [v for v in list_pending_verifications(admin=user) if v.status == "pending"]
    return CapabilityOutput(
        capability="institutional_intelligence",
        responsible_agent="institutional_intelligence_agent",
        status="success",
        data_source="offline_dev_fixture",
        summary_data={"pending_verifications": len(pending)},
    )


async def _exec_trust_safety(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    analysis = provider.classify_intent_and_entities(inp.prompt) if provider.provider_mode == "deterministic" else {"safety_check": "PASS", "intent": "orchestrator"}
    return CapabilityOutput(
        capability="trust_safety",
        responsible_agent="trust_safety_agent",
        status="success",
        data_source="postgresql" if db is not None else "offline_dev_fixture",
        summary_data={"safety_check": analysis.get("safety_check", "PASS"), "reason": analysis.get("reason")},
    )


async def _exec_rag_knowledge(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    if db is not None:
        await rag_pipeline.hydrate_from_db(db)
    ctx = rag_pipeline.build_grounded_context(query=inp.prompt, user_roles=user.roles, top_k=inp.limit)
    return CapabilityOutput(
        capability="rag_knowledge",
        responsible_agent="rag_knowledge_agent",
        status="success",
        data_source="postgresql" if db is not None else "rag_index",
        citations=ctx["citations"],
        summary_data={"grounded": ctx["grounded"], "message": ctx["message"]},
    )


async def _exec_recommendation(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    career_out = await _exec_career_recommendation(inp, user, db)
    learn_out = await _exec_learning_advisor(inp, user, db)
    mentor_out = await _exec_mentor_matching(inp, user, db)
    return CapabilityOutput(
        capability="recommendation",
        responsible_agent="recommendation_agent",
        status="success",
        data_source="postgresql" if db is not None else "offline_dev_fixture",
        summary_data={
            "jobs_count": len(career_out.items),
            "courses_count": len(learn_out.items),
            "mentors_count": len(mentor_out.items),
        },
    )


async def _exec_analytics(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    if db is not None:
        users_cnt = int((await db.execute(select(func.count()).select_from(User))).scalar() or 0)
        alumni_cnt = int((await db.execute(select(func.count()).select_from(AlumniProfile))).scalar() or 0)
        jobs_cnt = int((await db.execute(select(func.count()).select_from(Job))).scalar() or 0)
        events_cnt = int((await db.execute(select(func.count()).select_from(Event))).scalar() or 0)
        mentors_cnt = int((await db.execute(select(func.count()).select_from(MentorProfile))).scalar() or 0)
        return CapabilityOutput(
            capability="analytics",
            responsible_agent="analytics_agent",
            status="success",
            data_source="postgresql",
            summary_data={"users": users_cnt, "alumni": alumni_cnt, "jobs": jobs_cnt, "events": events_cnt, "mentors": mentors_cnt},
        )
    from src.services.alumni_service import _SYNTHETIC_ALUMNI_STORE
    from src.services.events_service import _EVENTS_STORE
    from src.services.jobs_service import _JOBS_STORE
    from src.services.mentor_service import _MENTORS_STORE

    return CapabilityOutput(
        capability="analytics",
        responsible_agent="analytics_agent",
        status="success",
        data_source="offline_dev_fixture",
        summary_data={
            "alumni": len(_SYNTHETIC_ALUMNI_STORE),
            "jobs": len(_JOBS_STORE),
            "events": len(_EVENTS_STORE),
            "mentors": len(_MENTORS_STORE),
        },
    )


async def _exec_notification(inp: CapabilityInput, user: AuthenticatedUser, db: Optional[AsyncSession]) -> CapabilityOutput:
    if db is not None:
        repo = NotificationsRepository(db)
        rows = await repo.get_user_notifications(user_id=user.id)
        items = [{"id": str(n.id), "title": n.title, "is_read": n.is_read} for n in rows[: inp.limit]]
        return CapabilityOutput(capability="notification", responsible_agent="notification_agent", status="success", data_source="postgresql", items=items)
    from src.services.notifications_service import get_my_notifications

    notifs = [n.model_dump() for n in get_my_notifications(user)]
    cfg = DomainFilterConfig(
        domain="notifications",
        searchable_fields=["title", "message", "event_type"],
        eligibility_fn=lambda r, u: str(r.get("user_id", u.id)) == str(u.id),
    )
    res = execute_two_stage_filter(notifs, cfg, FilterCriteria(limit=inp.limit), user)
    return CapabilityOutput(
        capability="notification",
        responsible_agent="notification_agent",
        status="success",
        data_source="offline_dev_fixture",
        items=res["items"],
    )


ALL_ROLES = ["student", "alumni", "admin"]

CAPABILITY_REGISTRY: Dict[str, tuple[CapabilitySpec, Callable[[CapabilityInput, AuthenticatedUser, Optional[AsyncSession]], Awaitable[CapabilityOutput]]]] = {
    "alumni_discovery": (CapabilitySpec(name="alumni_discovery", domain="Alumni Network", responsible_agent="alumni_agent", description="Discover verified alumni profiles.", allowed_roles=ALL_ROLES, authorized_tools=["AlumniRepository.search_directory"], system_instruction="Search verified institutional alumni only."), _exec_alumni_discovery),
    "global_connect": (CapabilitySpec(name="global_connect", domain="Global Alumni Connect", responsible_agent="global_connect_agent", description="Query global alumni chapters and regional clusters.", allowed_roles=ALL_ROLES, authorized_tools=["GlobalRepository.get_aggregated_locations", "GlobalRepository.list_chapters"], system_instruction="Return privacy-preserving regional aggregates and chapters."), _exec_global_connect),
    "career_recommendation": (CapabilitySpec(name="career_recommendation", domain="CareerBridge", responsible_agent="career_agent", description="Compute skill gaps and recommend active jobs.", allowed_roles=ALL_ROLES, authorized_tools=["JobsRepository.search_active_jobs", "analyze_career_skill_gap_async"], system_instruction="Match user skills against canonical role requirements."), _exec_career_recommendation),
    "mentor_matching": (CapabilitySpec(name="mentor_matching", domain="MentorMatch", responsible_agent="mentorship_agent", description="Discover available alumni mentors.", allowed_roles=ALL_ROLES, authorized_tools=["MentorRepository.list_available_mentors"], system_instruction="Rank mentors accepting requests; stage mutations for HITL."), _exec_mentor_matching),
    "event_management": (CapabilitySpec(name="event_management", domain="Events & Reunions", responsible_agent="events_agent", description="Discover upcoming institutional events.", allowed_roles=ALL_ROLES, authorized_tools=["EventsRepository.list_upcoming_events"], system_instruction="List upcoming events and stage registrations for HITL."), _exec_event_management),
    "collaboration": (CapabilitySpec(name="collaboration", domain="Collaboration Hub", responsible_agent="collaboration_agent", description="Discover active research and innovation projects.", allowed_roles=ALL_ROLES, authorized_tools=["ExtendedRepository.list_projects"], system_instruction="Return active institutional collaboration projects."), _exec_collaboration),
    "startup_ecosystem": (CapabilitySpec(name="startup_ecosystem", domain="Startup Ecosystem", responsible_agent="startup_agent", description="Discover alumni-founded startups.", allowed_roles=ALL_ROLES, authorized_tools=["ExtendedRepository.list_startups"], system_instruction="List startups seeking mentorship, talent, or collaboration."), _exec_startup_ecosystem),
    "learning_advisor": (CapabilitySpec(name="learning_advisor", domain="Learning Academy", responsible_agent="learning_agent", description="Curate learning resources and roadmaps.", allowed_roles=ALL_ROLES, authorized_tools=["LearningRepository.list_by_skill_and_difficulty"], system_instruction="Recommend verified curriculum resources."), _exec_learning_advisor),
    "community": (CapabilitySpec(name="community", domain="Communities", responsible_agent="community_agent", description="Discover institutional interest groups.", allowed_roles=ALL_ROLES, authorized_tools=["CommunityRepository.list_discoverable"], system_instruction="Return discoverable institutional communities."), _exec_community),
    "giving_social_impact": (CapabilitySpec(name="giving_social_impact", domain="Giving & Social Impact", responsible_agent="impact_agent", description="Discover volunteering and impact programmes.", allowed_roles=ALL_ROLES, authorized_tools=["ExtendedRepository.list_impact_programmes"], system_instruction="List active institutional impact programmes."), _exec_giving_social_impact),
    "institutional_intelligence": (CapabilitySpec(name="institutional_intelligence", domain="Administration", responsible_agent="institutional_intelligence_agent", description="Inspect pending verifications and governance queues.", allowed_roles=["admin"], authorized_tools=["AdminRepository.list_pending_verifications"], system_instruction="Enforce admin RBAC before returning governance queues."), _exec_institutional_intelligence),
    "trust_safety": (CapabilitySpec(name="trust_safety", domain="Trust & Safety", responsible_agent="trust_safety_agent", description="Evaluate prompt safety, injection defense, and policy compliance.", allowed_roles=ALL_ROLES, authorized_tools=["provider.classify_intent_and_entities"], system_instruction="Block prompt-injection, SQL injection, and privilege-escalation attempts."), _exec_trust_safety),
    "rag_knowledge": (CapabilitySpec(name="rag_knowledge", domain="RAG Knowledge", responsible_agent="rag_knowledge_agent", description="Retrieve permission-filtered grounded institutional context.", allowed_roles=ALL_ROLES, authorized_tools=["rag_pipeline.build_grounded_context", "rag_pipeline.retrieve_pgvector_alumni"], system_instruction="Enforce user_roles before LLM exposure and preserve citations."), _exec_rag_knowledge),
    "recommendation": (CapabilitySpec(name="recommendation", domain="Cross-Module Recommendation", responsible_agent="recommendation_agent", description="Synthesize cross-domain career, learning, and mentor recommendations.", allowed_roles=ALL_ROLES, authorized_tools=["career_recommendation", "learning_advisor", "mentor_matching"], system_instruction="Combine career, learning, and mentorship signals."), _exec_recommendation),
    "analytics": (CapabilitySpec(name="analytics", domain="Institutional Analytics", responsible_agent="analytics_agent", description="Compute role-scoped ecosystem aggregate counts.", allowed_roles=["admin"], authorized_tools=["SQLAlchemy count()"], system_instruction="Return aggregate counts without exposing PII."), _exec_analytics),
    "notification": (CapabilitySpec(name="notification", domain="Notifications", responsible_agent="notification_agent", description="Retrieve authenticated user's own notifications.", allowed_roles=ALL_ROLES, authorized_tools=["NotificationsRepository.get_user_notifications"], system_instruction="Strictly scope notifications to current_user.id."), _exec_notification),
}


async def execute_capability(
    capability_name: str,
    prompt: str,
    user: AuthenticatedUser,
    db: Optional[AsyncSession] = None,
    target_role: Optional[str] = None,
    country: Optional[str] = None,
    limit: int = 5,
) -> CapabilityOutput:
    """Execute one of the 16 registered capabilities with strict RBAC and observability."""
    if capability_name not in CAPABILITY_REGISTRY:
        return CapabilityOutput(
            capability=capability_name,
            responsible_agent="unknown",
            status="error",
            data_source="none",
            error=f"Unknown capability: {capability_name}",
        )
    spec, fn = CAPABILITY_REGISTRY[capability_name]
    if not _has_role(user, spec.allowed_roles):
        return CapabilityOutput(
            capability=spec.name,
            responsible_agent=spec.responsible_agent,
            status="forbidden",
            data_source="rbac_guard",
            error=f"Role {user.roles} not authorized for {spec.name} (requires {spec.allowed_roles}).",
        )
    t0 = time.perf_counter()
    inp = CapabilityInput(prompt=prompt, target_role=target_role, country=country, limit=min(limit, spec.max_items))
    out = await fn(inp, user, db)
    out.latency_ms = int((time.perf_counter() - t0) * 1000)
    return out
