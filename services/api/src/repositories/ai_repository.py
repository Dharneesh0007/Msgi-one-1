"""
MSGI One — AI Command Centre Asynchronous Repository
Persists AgentRuns, ApprovalRequests, and executes approved consequential mutations
against the canonical PostgreSQL domain repositories (Mentor, Jobs, Events).
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.ai.provider import provider
from src.core.dependencies import AuthenticatedUser
from src.db.models.ai import AgentAction, AgentRun, ApprovalRequest
from src.repositories.base import BaseRepository
from src.repositories.events_repository import EventsRepository
from src.repositories.jobs_repository import JobsRepository
from src.repositories.mentor_repository import MentorRepository


class AIRepository(BaseRepository[AgentRun]):
    """Asynchronous PostgreSQL repository for LangGraph runs and HITL approvals."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AgentRun, session)

    async def record_run(self, user_id: str, prompt: str, state: Dict[str, Any]) -> AgentRun:
        """Persist an AI orchestrator execution run and optional pending approval."""
        raw_status = state.get("status", "completed")
        db_status = "interrupted" if raw_status in ("awaiting_approval", "pending_approval") else raw_status
        if db_status not in ("running", "interrupted", "completed", "failed", "rejected"):
            db_status = "completed"
        telemetry = provider.last_telemetry or {}
        run = AgentRun(
            user_id=user_id,
            session_id=state.get("session_id", "session-unknown"),
            intent=state.get("intent", "orchestrator"),
            prompt_summary=prompt[:500],
            status=db_status,
            total_tokens=int(state.get("total_tokens", 0) or 0),
            latency_ms=int(state.get("latency_ms", 0) or 0),
            routing_decision={
                "target_role": state.get("target_role"),
                "active_agents": state.get("active_agents", []),
                "provider_mode": provider.provider_mode,
                "model_name": provider.model_name if provider.provider_mode == "gemini" else "deterministic-rules-v1",
                "estimated_cost_usd": telemetry.get("estimated_cost_usd", 0.0),
            },
            final_response={
                "final_summary": state.get("final_summary", ""),
                "evidence_count": len(state.get("evidence", [])),
                "safety_refusal": state.get("safety_refusal"),
                "error": state.get("error"),
            },
        )
        self.session.add(run)
        await self.session.flush()

        for entry in state.get("action_logs", []):
            agent_name = str(entry.get("agent", "orchestrator"))[:64]
            tool_name = str(entry.get("action", "agent_step"))[:64]
            action_output = {k: v for k, v in entry.items() if k not in ("agent", "action", "error")}
            self.session.add(
                AgentAction(
                    run_id=run.id,
                    agent_name=agent_name,
                    tool_name=tool_name,
                    action_input={"session_id": state.get("session_id")},
                    action_output=action_output,
                    status="failed" if entry.get("error") else "success",
                    latency_ms=int(entry.get("latency_ms", 0) or 0),
                    error_message=str(entry["error"]) if entry.get("error") else None,
                )
            )
        await self.session.flush()

        pending = state.get("pending_approval")
        if pending:
            idem_key = pending.get("idempotency_key") or f"idem-{run.id}"
            existing = (
                await self.session.execute(
                    select(ApprovalRequest).where(ApprovalRequest.idempotency_key == idem_key)
                )
            ).scalars().first()
            if existing is None:
                req = ApprovalRequest(
                    id=pending.get("id"),
                    run_id=run.id,
                    user_id=user_id,
                    action_type=pending.get("action_type", "unknown"),
                    action_payload=pending.get("action_payload", {}),
                    target_entity_id=str(pending.get("target_entity_id", "")),
                    target_entity_name=pending.get("target_entity_name", ""),
                    status=pending.get("status", "pending"),
                    idempotency_key=idem_key,
                )
                self.session.add(req)
                await self.session.flush()
        return run

    async def get_run_by_session(
        self, session_id: str, user: AuthenticatedUser
    ) -> Optional[AgentRun]:
        """Retrieve an agent run by session_id with strict owner/admin check."""
        stmt = (
            select(AgentRun)
            .where(AgentRun.session_id == session_id)
            .order_by(AgentRun.created_at.desc())
        )
        run = (await self.session.execute(stmt)).scalars().first()
        if not run:
            return None
        if str(run.user_id) != user.id and "admin" not in user.roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "Access denied to this workflow session."},
            )
        return run

    async def list_pending_approvals(self, user_id: str) -> List[ApprovalRequest]:
        """List pending HITL approval requests owned by the user."""
        stmt = (
            select(ApprovalRequest)
            .where(ApprovalRequest.user_id == user_id, ApprovalRequest.status == "pending")
            .order_by(ApprovalRequest.created_at.desc())
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def decide_approval(
        self,
        approval_id: str,
        decision: str,
        user: AuthenticatedUser,
        decision_note: Optional[str] = None,
    ) -> ApprovalRequest:
        """Approve or reject a pending action and execute approved mutations in PostgreSQL."""
        stmt = select(ApprovalRequest).where(ApprovalRequest.id == approval_id).with_for_update()
        record = (await self.session.execute(stmt)).scalars().first()
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "APPROVAL_NOT_FOUND", "message": f"Approval {approval_id} not found."},
            )
        if str(record.user_id) != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "Access denied to another user's approval request."},
            )
        if record.status == "expired":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "APPROVAL_EXPIRED", "message": "Approval request has expired and cannot be executed."},
            )
        if record.status in ("approved", "rejected"):
            return record
        if decision not in ("approved", "rejected"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_DECISION", "message": "Decision must be 'approved' or 'rejected'."},
            )

        record.status = decision
        record.decision_note = decision_note
        record.decided_at = datetime.now(timezone.utc)

        if decision == "approved":
            payload = record.action_payload or {}
            if record.action_type == "send_mentor_request":
                m_repo = MentorRepository(self.session)
                mentor_id = str(payload.get("mentor_user_id", record.target_entity_id))
                if not await m_repo.get_active_request(mentor_id, user.id):
                    topic = payload.get("topic", "Career Advisory")
                    await m_repo.create_request(
                        mentor_id=mentor_id,
                        student_id=user.id,
                        topic=topic,
                        career_goal=payload.get("career_goal") or f"Mentorship on {topic}",
                        message=payload.get("message"),
                    )
            elif record.action_type == "apply_job":
                j_repo = JobsRepository(self.session)
                job_id = str(record.target_entity_id)
                if not await j_repo.get_application(job_id, user.id):
                    await j_repo.create_application(
                        job_id=job_id,
                        applicant_id=user.id,
                        cover_note=payload.get("cover_note", "Application submitted via MSGI AI Command Centre."),
                    )
            elif record.action_type == "register_event":
                e_repo = EventsRepository(self.session)
                event_id = str(record.target_entity_id)
                if not await e_repo.get_registration(event_id, user.id):
                    await e_repo.register_user(event_id=event_id, user_id=user.id)

        await self.session.flush()
        return record
