"""
MSGI One — Flagship Goal-to-Outcome Intelligence Orchestrator
Coordinates authorized specialist capabilities across Learning Academy, CareerBridge,
Alumni Network, MentorMatch, Communities, Events, and Collaboration into one
actionable, traceable, HITL-governed plan.
"""

import asyncio
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from src.ai.capabilities import execute_capability
from src.ai.provider import provider
from src.core.config import settings
from src.core.dependencies import AuthenticatedUser
from src.services.external_learning_service import get_ai_learning_advice


async def run_goal_to_outcome(
    goal: str,
    user: AuthenticatedUser,
    db: Optional[AsyncSession] = None,
    target_role: Optional[str] = None,
) -> Dict[str, Any]:
    """Coordinate multi-module capabilities for a user's stated goal."""
    start = time.time()
    trace_id = f"g2o-{uuid.uuid4().hex[:10]}"

    capability_names = [
        "learning_advisor",
        "career_recommendation",
        "alumni_discovery",
        "mentor_matching",
        "community",
        "event_management",
        "collaboration",
    ]

    results = await asyncio.gather(
        *[
            execute_capability(name, prompt=goal, user=user, db=db, target_role=target_role, limit=4)
            for name in capability_names
        ],
        return_exceptions=True,
    )

    modules: Dict[str, Any] = {}
    sources: List[Dict[str, Any]] = []
    traces: List[Dict[str, Any]] = []

    for name, res in zip(capability_names, results):
        if isinstance(res, Exception):
            modules[name] = {"status": "error", "items": [], "error": type(res).__name__}
            traces.append({"capability": name, "status": "error"})
            continue
        modules[name] = {
            "status": res.status,
            "data_source": res.data_source,
            "items": res.items[:4],
            "summary_data": res.summary_data,
        }
        traces.append(
            {
                "capability": name,
                "agent": res.responsible_agent,
                "status": res.status,
                "latency_ms": res.latency_ms,
                "items_count": len(res.items),
            }
        )
        for item in res.items[:2]:
            label = item.get("title") or item.get("full_name") or item.get("name") or name
            sources.append({"module": name, "label": str(label), "source": res.data_source})

    learning_advice = get_ai_learning_advice(user, goal)
    milestones = [
        {
            "step": 1,
            "module": "Learning Academy",
            "title": "Close Skill Gaps & Follow Structured Courses",
            "detail": learning_advice["rationale"],
            "items": [c["title"] for c in learning_advice["recommended_pathway"][:3]],
            "requires_approval": False,
        },
        {
            "step": 2,
            "module": "Collaboration & Communities",
            "title": "Join Technical Guilds & Build Portfolio Projects",
            "detail": "Engage in peer discussions and team up on applied projects.",
            "items": [
                (i.get("name") or i.get("title") or "Community/Project")
                for i in [*modules.get("community", {}).get("items", []), *modules.get("collaboration", {}).get("items", [])][:3]
            ],
            "requires_approval": False,
        },
        {
            "step": 3,
            "module": "Alumni Network & MentorMatch",
            "title": "Connect with Alumni & Request Mentorship",
            "detail": "Request guidance from verified alumni in your target domain (requires your approval before dispatch).",
            "items": [
                (i.get("full_name") or i.get("headline") or "Mentor")
                for i in [*modules.get("mentor_matching", {}).get("items", []), *modules.get("alumni_discovery", {}).get("items", [])][:3]
            ],
            "requires_approval": True,
            "approval_action": "send_mentor_request",
        },
        {
            "step": 4,
            "module": "Events & CareerBridge",
            "title": "Attend Workshops & Target Verified Opportunities",
            "detail": "Register for relevant workshops and apply to matched roles (requires your approval before submission).",
            "items": [
                (i.get("title") or "Opportunity/Event")
                for i in [*modules.get("event_management", {}).get("items", []), *modules.get("career_recommendation", {}).get("items", [])][:3]
            ],
            "requires_approval": True,
            "approval_action": "apply_job",
        },
    ]

    executive_plan = (
        f"Coordinated 4-stage Goal-to-Outcome plan for '{goal}' across 7 MSGI One modules "
        f"(Learning Academy, CareerBridge, Alumni Network, MentorMatch, Communities, Events, and Collaboration)."
    )
    ai_mode = "deterministic"

    if provider.provider_mode == "gemini" and settings.GEMINI_API_KEY:
        try:
            client = provider._get_client()
            resp = client.models.generate_content(
                model=provider.model_name,
                contents=(
                    f"Goal: {goal}\n"
                    f"Sources found: {[s['label'] for s in sources[:8]]}\n"
                    "Summarize a concise, actionable 3-sentence Goal-to-Outcome roadmap referencing only the provided modules and sources."
                ),
            )
            if resp and resp.text:
                executive_plan = resp.text.strip()
                ai_mode = "gemini"
        except Exception:
            ai_mode = "deterministic"

    latency_ms = int((time.time() - start) * 1000)
    return {
        "trace_id": trace_id,
        "goal": goal,
        "ai_mode": ai_mode,
        "executive_plan": executive_plan,
        "milestones": milestones,
        "modules": modules,
        "learning_pathway": learning_advice["recommended_pathway"],
        "sources": sources,
        "traces": traces,
        "latency_ms": latency_ms,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
