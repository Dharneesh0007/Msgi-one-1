"""
MSGI One — LangGraph Master Orchestrator Graph
Assembles Supervisor, Domain Agents, Synthesizer, and Checkpointer.
Principles: Kleppmann Fault Tolerance & Pressman Process Management.
"""

import atexit
import logging
import os
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

try:
    from langgraph.checkpoint.sqlite import SqliteSaver
except ImportError:
    SqliteSaver = None

from src.ai.agents.alumni import alumni_agent_node
from src.ai.agents.career import career_agent_node
from src.ai.agents.events import events_agent_node
from src.ai.agents.learning import learning_agent_node
from src.ai.agents.mentorship import mentorship_agent_node
from src.ai.agents.supervisor import supervisor_node
from src.ai.provider import AIProviderError, provider
from src.ai.state import CommandCentreState
from src.core.dependencies import AuthenticatedUser

logger = logging.getLogger(__name__)

# In-memory audit store for agent runs (conforming to public.agent_runs)
_AGENT_RUNS_STORE: Dict[str, Dict[str, Any]] = {}


def synthesizer_node(state: CommandCentreState) -> CommandCentreState:
    """
    Synthesizes domain outputs into a structured executive brief grounded in verified evidence.
    """
    if state.get("status") == "interrupted":
        pending = state.get("pending_approval") or {}
        state["final_summary"] = (
            f"Action Pending Human Approval: An action to '{pending.get('action_type')}' for "
            f"'{pending.get('target_entity_name')}' has been prepared. Per MSGI Safety Rule 15, "
            f"please confirm approval before this action is executed."
        )
        return state

    parts: List[str] = []

    # 1. Career & Skill Gap
    gap = state.get("skill_gap")
    if gap:
        parts.append(
            f"Career Analysis for {gap['target_role']}: Current match is {gap['match_percentage']}%. "
            f"Identified {gap['missing_skills_count']} competency gaps to target."
        )

    # 2. Learning Roadmap
    roadmap = state.get("learning_roadmap")
    if roadmap:
        courses_str = "; ".join(f"'{c['course_title']}' ({c['provider']})" for c in roadmap[:3])
        parts.append(f"Learning Path ({len(roadmap)} course(s)): {courses_str}.")

    # 3. Mentors
    mentors = state.get("recommended_mentors")
    if mentors:
        m_names = ", ".join(
            f"{m.get('full_name', '')} ({m.get('current_title', 'Mentor')} @ {m.get('current_company', 'MSGI')})"
            for m in mentors[:3]
        )
        parts.append(f"Recommended Mentor(s): {m_names}.")

    # 4. Jobs
    jobs = state.get("recommended_jobs")
    if jobs:
        j_titles = ", ".join(
            f"{j.get('title', '')} @ {j.get('company', 'Partner')}"
            for j in jobs[:3]
        )
        parts.append(f"Matching Opportunity(s): {j_titles}.")

    # 5. Events
    events = state.get("recommended_events")
    if events:
        e_titles = ", ".join(e.get("title", "") for e in events[:3])
        parts.append(f"Upcoming Event(s): {e_titles}.")

    # 6. Alumni
    alumni = state.get("alumni_matches")
    if alumni:
        a_names = ", ".join(
            f"{a.get('full_name', '')} ({a.get('city', 'Global')})"
            for a in alumni[:3]
        )
        parts.append(f"Alumni Network Match(es): {a_names}.")

    if not parts:
        det_summary = (
            "No matching records were found in the verified MSGI One database for that query. "
            "Try asking about a target role (e.g., AI Engineer), mentors, CareerBridge jobs, Learning Academy courses, or alumni events."
        )
    else:
        det_summary = " ".join(parts)

    tone = state.get("tone") or "professional"
    from src.ai.hf_llm import _conversational_smalltalk, apply_persona_tone

    smalltalk = _conversational_smalltalk(state.get("prompt", ""), tone)
    if smalltalk:
        state["final_summary"] = smalltalk
        state["skill_gap"] = None
        state["learning_roadmap"] = None
        state["recommended_mentors"] = None
        state["recommended_jobs"] = None
        state["alumni_matches"] = None
        state["status"] = "completed"
        return state

    if provider.provider_mode in ("gemini", "huggingface"):
        try:
            state["final_summary"] = provider.synthesize_grounded_response(
                prompt=state.get("prompt", ""),
                verified_evidence=state.get("evidence", []),
                deterministic_summary=det_summary,
                tone=tone,
            )
        except AIProviderError:
            from src.ai.hf_llm import apply_persona_tone

            state["final_summary"] = apply_persona_tone(det_summary, tone)
    else:
        from src.ai.hf_llm import apply_persona_tone

        state["final_summary"] = apply_persona_tone(det_summary, tone)

    state["status"] = "interrupted" if state.get("pending_approval") else "completed"
    return state


def route_supervisor(state: CommandCentreState) -> str:
    intent = state.get("intent", "orchestrator")
    if intent == "rejected":
        return END
    if intent == "alumni":
        return "alumni_agent"
    if intent == "career":
        return "career_agent"
    if intent == "mentorship":
        return "mentorship_agent"
    if intent == "events":
        return "events_agent"
    # Default: multi-agent orchestrator
    return "career_agent"


# Module-level PostgreSQL checkpoint pool for multi-worker/multi-replica persistence
_PG_CHECKPOINT_POOL: Any = None


def _normalize_postgres_checkpoint_url(db_url: str) -> str:
    """Convert SQLAlchemy/Heroku PostgreSQL URLs to standard psycopg libpq scheme."""
    if db_url.startswith("postgresql+asyncpg://"):
        return "postgresql://" + db_url[len("postgresql+asyncpg://"):]
    if db_url.startswith("postgresql+psycopg://"):
        return "postgresql://" + db_url[len("postgresql+psycopg://"):]
    if db_url.startswith("postgres://"):
        return "postgresql://" + db_url[len("postgres://"):]
    return db_url


def close_checkpointer_pool() -> None:
    """Close the shared PostgreSQL checkpoint connection pool on shutdown."""
    global _PG_CHECKPOINT_POOL
    if _PG_CHECKPOINT_POOL is not None:
        try:
            _PG_CHECKPOINT_POOL.close()
        except Exception as exc:
            logger.debug("Ignoring checkpoint pool close error: %s", type(exc).__name__)
        _PG_CHECKPOINT_POOL = None


atexit.register(close_checkpointer_pool)


def get_default_checkpointer() -> BaseCheckpointSaver:
    """
    Returns appropriate durable checkpointer:
    - PostgresSaver (backed by psycopg_pool.ConnectionPool) when LANGGRAPH_CHECKPOINT_MODE=postgres
    - SqliteSaver when LANGGRAPH_CHECKPOINT_MODE=sqlite (durable, survives single-process restarts)
    - MemorySaver when LANGGRAPH_CHECKPOINT_MODE=memory (for fast ephemeral unit testing)
    """
    global _PG_CHECKPOINT_POOL
    mode = os.getenv("LANGGRAPH_CHECKPOINT_MODE", "sqlite").lower()
    if mode == "memory":
        return MemorySaver()
    if mode not in ("postgres", "sqlite"):
        raise ValueError(f"Unsupported LANGGRAPH_CHECKPOINT_MODE: {mode}")

    if mode == "postgres":
        db_url = os.getenv("LANGGRAPH_CHECKPOINT_DB_URL") or os.getenv("DATABASE_URL")
        if db_url:
            try:
                from langgraph.checkpoint.postgres import PostgresSaver
                from psycopg.rows import dict_row
                from psycopg_pool import ConnectionPool

                norm_url = _normalize_postgres_checkpoint_url(db_url)
                max_size = int(os.getenv("LANGGRAPH_CHECKPOINT_POOL_MAX", "10"))
                close_checkpointer_pool()
                pool = ConnectionPool(
                    conninfo=norm_url,
                    min_size=1,
                    max_size=max_size,
                    kwargs={
                        "autocommit": True,
                        "prepare_threshold": 0,
                        "row_factory": dict_row,
                    },
                    open=True,
                )
                _PG_CHECKPOINT_POOL = pool
                saver = PostgresSaver(pool)
                saver.setup()
                return saver
            except Exception as exc:
                logger.warning(
                    "PostgreSQL LangGraph checkpoint setup failed; falling back to SQLite "
                    "(error type: %s)",
                    type(exc).__name__,
                )
        else:
            logger.warning("PostgreSQL LangGraph checkpoint mode has no database URL; falling back to SQLite.")
    
    # Durable SQLite checkpointer (persists across API process restarts)
    if SqliteSaver is None:
        raise RuntimeError("SQLite LangGraph checkpoint support is unavailable.")
    try:
        db_path = Path(__file__).resolve().parent.parent.parent / "checkpoints.sqlite"
        conn = sqlite3.connect(str(db_path), check_same_thread=False)
        saver = SqliteSaver(conn)
        saver.setup()
        return saver
    except Exception as exc:
        raise RuntimeError("SQLite LangGraph checkpoint initialization failed.") from exc


def build_command_centre_graph(checkpointer: Optional[BaseCheckpointSaver] = None):
    builder = StateGraph(CommandCentreState)

    # Add Nodes
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("alumni_agent", alumni_agent_node)
    builder.add_node("career_agent", career_agent_node)
    builder.add_node("learning_agent", learning_agent_node)
    builder.add_node("mentorship_agent", mentorship_agent_node)
    builder.add_node("events_agent", events_agent_node)
    builder.add_node("synthesizer", synthesizer_node)

    # Define Workflow Edges
    builder.add_edge(START, "supervisor")

    builder.add_conditional_edges(
        "supervisor",
        route_supervisor,
        {
            END: END,
            "alumni_agent": "alumni_agent",
            "career_agent": "career_agent",
            "mentorship_agent": "mentorship_agent",
            "events_agent": "events_agent",
        },
    )

    # Alumni Branch
    builder.add_edge("alumni_agent", "synthesizer")

    # Career Branch (Career -> Learning -> Synthesizer or Orchestrator cascade)
    def route_after_career(state: CommandCentreState) -> str:
        if state.get("status") == "interrupted":
            return "synthesizer"
        return "learning_agent"

    builder.add_conditional_edges("career_agent", route_after_career, {"synthesizer": "synthesizer", "learning_agent": "learning_agent"})

    def route_after_learning(state: CommandCentreState) -> str:
        intent = state.get("intent")
        if intent == "orchestrator":
            return "mentorship_agent"
        return "synthesizer"

    builder.add_conditional_edges("learning_agent", route_after_learning, {"mentorship_agent": "mentorship_agent", "synthesizer": "synthesizer"})

    # Mentorship Branch
    def route_after_mentorship(state: CommandCentreState) -> str:
        if state.get("status") == "interrupted":
            return "synthesizer"
        if state.get("intent") == "orchestrator":
            return "alumni_agent"
        return "synthesizer"

    builder.add_conditional_edges("mentorship_agent", route_after_mentorship, {"synthesizer": "synthesizer", "alumni_agent": "alumni_agent"})

    # Events Branch
    builder.add_edge("events_agent", "synthesizer")

    # Synthesis to End
    builder.add_edge("synthesizer", END)

    if checkpointer is None:
        checkpointer = get_default_checkpointer()
    return builder.compile(checkpointer=checkpointer)


# Global compiled graph
command_centre_graph = build_command_centre_graph()


def run_command_centre(
    prompt: str,
    user: AuthenticatedUser,
    session_id: Optional[str] = None,
    tone: str = "professional",
) -> CommandCentreState:
    start_time = time.time()
    sid = session_id or f"sess-{uuid.uuid4().hex[:12]}"

    initial_state: CommandCentreState = {
        "session_id": sid,
        "user_id": user.id,
        "user_roles": user.roles,
        "user_email": user.email,
        "prompt": prompt,
        "tone": tone,
        "status": "running",
        "action_logs": [],
        "completed_actions": [],
        "evidence": [],
        "total_tokens": max(len(prompt.split()) * 4, 12),
        "latency_ms": 0,
    }

    config = {"configurable": {"thread_id": sid}}
    try:
        result_state = command_centre_graph.invoke(initial_state, config=config)
    except AIProviderError as exc:
        elapsed_ms = int((time.time() - start_time) * 1000)
        err_msg = str(exc)
        result_state = {
            **initial_state,
            "status": "failed",
            "error": err_msg,
            "final_summary": f"Live AI provider unavailable: {err_msg}",
            "latency_ms": elapsed_ms,
            "action_logs": [
                {
                    "agent": "supervisor",
                    "action": "provider_error",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "details": err_msg,
                }
            ],
        }
        _AGENT_RUNS_STORE[sid] = {
            "id": sid,
            "user_id": user.id,
            "prompt_summary": prompt[:100],
            "status": "failed",
            "latency_ms": elapsed_ms,
            "tokens": 0,
            "final_summary": result_state["final_summary"],
        }
        return result_state
    except Exception as exc:
        elapsed_ms = int((time.time() - start_time) * 1000)
        logger.error(
            "AI orchestration failed for session %s (error type: %s)",
            sid,
            type(exc).__name__,
        )
        error_message = "AI orchestration failed unexpectedly."
        fallback_summary = "The AI command centre could not complete this request. Please try again."
        result_state = {
            **initial_state,
            "status": "failed",
            "error": error_message,
            "final_summary": fallback_summary,
            "latency_ms": elapsed_ms,
            "action_logs": [
                {
                    "agent": "supervisor",
                    "action": "orchestration_error",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "details": error_message,
                }
            ],
        }
        _AGENT_RUNS_STORE[sid] = {
            "id": sid,
            "user_id": user.id,
            "prompt_summary": prompt[:100],
            "status": "failed",
            "latency_ms": elapsed_ms,
            "tokens": 0,
            "final_summary": fallback_summary,
        }
        return result_state

    elapsed_ms = int((time.time() - start_time) * 1000)
    result_state["latency_ms"] = elapsed_ms
    telemetry = getattr(provider, "last_telemetry", {}) or {}
    if telemetry.get("total_tokens"):
        result_state["total_tokens"] = int(telemetry["total_tokens"])

    _AGENT_RUNS_STORE[sid] = {
        "id": sid,
        "user_id": user.id,
        "prompt_summary": prompt[:100],
        "status": result_state.get("status", "completed"),
        "latency_ms": elapsed_ms,
        "tokens": result_state.get("total_tokens", 0),
        "final_summary": result_state.get("final_summary", ""),
    }

    return result_state


_INTENT_TO_CAPABILITIES: Dict[str, List[str]] = {
    "alumni": ["alumni_discovery"],
    "global_connect": ["global_connect"],
    "career": ["career_recommendation", "learning_advisor"],
    "mentorship": ["mentor_matching"],
    "events": ["event_management"],
    "learning": ["learning_advisor"],
    "communities": ["community"],
    "collaboration": ["collaboration"],
    "startups": ["startup_ecosystem"],
    "impact": ["giving_social_impact"],
    "admin": ["institutional_intelligence", "analytics"],
    "notifications": ["notification"],
    "orchestrator": ["alumni_discovery", "career_recommendation", "rag_knowledge"],
}


_INTENT_TO_CAPABILITIES: Dict[str, List[str]] = {
    "alumni": ["alumni_discovery"],
    "global_connect": ["global_connect"],
    "career": ["career_recommendation", "learning_advisor"],
    "mentorship": ["mentor_matching"],
    "events": ["event_management"],
    "learning": ["learning_advisor"],
    "communities": ["community"],
    "collaboration": ["collaboration"],
    "startups": ["startup_ecosystem"],
    "impact": ["giving_social_impact"],
    "admin": ["institutional_intelligence", "analytics"],
    "notifications": ["notification"],
    "orchestrator": ["alumni_discovery", "career_recommendation", "rag_knowledge"],
}


async def run_command_centre_async(
    prompt: str,
    user: AuthenticatedUser,
    session_id: Optional[str] = None,
    db: Optional[Any] = None,
    tone: str = "professional",
) -> Dict[str, Any]:
    """
    Async Command Centre entrypoint: executes LangGraph orchestration and, when a PostgreSQL
    AsyncSession is provided, executes authorized PostgreSQL-backed capability tools.
    """
    state = run_command_centre(prompt=prompt, user=user, session_id=session_id, tone=tone)
    if db is None or state.get("status") in ("rejected", "failed"):
        return state

    from src.ai.capabilities import execute_capability

    intent = state.get("intent", "orchestrator")
    cap_names = _INTENT_TO_CAPABILITIES.get(intent, ["alumni_discovery", "rag_knowledge"])
    for cap_name in cap_names:
        cap_out = await execute_capability(
            capability_name=cap_name,
            prompt=prompt,
            user=user,
            db=db,
            target_role=state.get("target_role"),
        )
        state.setdefault("action_logs", []).append(
            {
                "agent": cap_out.responsible_agent,
                "action": f"capability:{cap_out.capability}",
                "data_source": cap_out.data_source,
                "status": cap_out.status,
                "items_count": len(cap_out.items),
                "latency_ms": cap_out.latency_ms,
            }
        )
        if cap_out.status == "success":
            state.setdefault("evidence", []).append(
                {
                    "source": f"PostgreSQL:{cap_out.capability}",
                    "data_source": cap_out.data_source,
                    "count": len(cap_out.items),
                    "summary": cap_out.summary_data,
                }
            )
    return state
