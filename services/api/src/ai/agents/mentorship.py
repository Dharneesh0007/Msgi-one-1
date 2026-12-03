"""
MSGI One — Mentor Matching Agent
Ranks and matches institutional alumni mentors; stages mentorship requests for human approval.
"""

from src.ai.approvals import create_approval_request
from src.ai.provider import provider
from src.ai.state import CommandCentreState
from src.ai.tools import find_recommended_mentors
from src.core.dependencies import AuthenticatedUser


def mentorship_agent_node(state: CommandCentreState) -> CommandCentreState:
    prompt = state.get("prompt", "")
    user_id = state.get("user_id", "user-student-001")
    roles = state.get("user_roles", ["student"])

    user = AuthenticatedUser(
        id=user_id,
        email=state.get("user_email", "student@example.msgi.edu"),
        first_name="Student",
        last_name="User",
        roles=roles,
        is_verified=True,
    )

    from src.ai.hf_llm import extract_agent_entities

    entities = extract_agent_entities(prompt)
    topic = entities.get("topic")
    country = entities.get("country")

    mentors = find_recommended_mentors(
        student_goal=state.get("target_role") or "AI Career Pathways",
        topic=topic,
        country=country,
        authenticated_user=user,
    )
    state["recommended_mentors"] = mentors

    mentor_names = [m.get("full_name") for m in mentors]
    mentor_ids = [m.get("id") or m.get("mentor_id") for m in mentors]
    state.setdefault("evidence", []).append({
        "source": "MentorMatch Advisory Directory",
        "count": len(mentors),
        "mentors": mentor_names,
        "mentor_ids": mentor_ids,
    })
    state.setdefault("action_logs", []).append({
        "agent": "mentorship_agent",
        "action": "find_recommended_mentors",
        "matches": mentor_names,
        "mentor_ids": mentor_ids,
    })

    # Check for consequential mentor request
    analysis = provider.classify_intent_and_entities(prompt)
    if analysis.get("requires_human_approval") and analysis.get("action_type") == "send_mentor_request":
        default_mentor_id = (
            (mentors[0].get("id") or mentors[0].get("mentor_id"))
            if mentors
            else "mentor-kenji-001"
        ) or "mentor-kenji-001"
        default_mentor_name = (
            mentors[0].get("full_name") if mentors else "Kenji Sato"
        ) or "Kenji Sato"
        target_id = analysis.get("target_entity_id") or str(default_mentor_id)
        target_name = analysis.get("target_entity_name") or str(default_mentor_name)
        mentor_user_id = (
            mentors[0].get("user_id")
            if mentors and mentors[0].get("user_id")
            else ("user-kenji-001" if "kenji" in f"{target_id} {target_name}".lower() else "user-ananya-002")
        )

        approval = create_approval_request(
            run_id=state.get("session_id", "session-default"),
            user_id=user_id,
            action_type="send_mentor_request",
            action_payload={
                "mentor_user_id": str(mentor_user_id),
                "topic": "AI Career Pathways",
                "message": "Hello, I am seeking guidance on transitioning into industry as an AI Engineer.",
            },
            target_entity_id=target_id,
            target_entity_name=target_name,
        )
        state["pending_approval"] = approval.model_dump()
        state["status"] = "interrupted"
        state.setdefault("action_logs", []).append({
            "agent": "mentorship_agent",
            "action": "stage_approval_request",
            "action_type": "send_mentor_request",
            "approval_id": approval.id,
        })

    return state
