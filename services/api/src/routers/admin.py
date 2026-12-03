"""
MSGI One — Institutional Administration API Router (Module 12)
Endpoints:
  GET  /api/v1/admin/verifications
  POST /api/v1/admin/verifications/{id}/decision
  GET  /api/v1/admin/summary
  GET  /api/v1/admin/audit-logs
"""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import AuthenticatedUser, get_current_user, require_role
from src.db.session import get_optional_db
from src.repositories.admin_repository import AdminRepository
from src.schemas.extended import VerificationDecisionRequest
from src.schemas.user import StandardEnvelope
from src.services.admin_service import (
    AdminAuditLogItem,
    AdminSummaryResponse,
    AdminUserItem,
    RoleAssignmentRequest,
    VerificationRequestItem,
    assign_user_role,
    decide_verification,
    get_admin_audit_logs,
    get_admin_summary,
    list_managed_users,
    list_pending_verifications,
)

router = APIRouter(prefix="/admin", tags=["Institutional Administration"])


@router.get(
    "/verifications",
    response_model=StandardEnvelope[List[VerificationRequestItem]],
    summary="List Pending Institutional Verifications",
)
async def get_pending_verifications(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Optional[AsyncSession] = Depends(get_optional_db),
) -> StandardEnvelope[List[VerificationRequestItem]]:
    if db is not None:
        if "admin" not in current_user.roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "PERMISSION_DENIED", "message": "Administrator role required."},
            )
        repo = AdminRepository(db)
        rows = await repo.list_pending_verifications()
        items = [
            VerificationRequestItem(
                id=r.id,
                user_id=r.user_id,
                requested_role=r.requested_role,
                status=r.status,
                evidence_payload=dict(r.evidence_payload or {}),
                created_at=r.created_at.isoformat(),
            )
            for r in rows
        ]
        return StandardEnvelope[List[VerificationRequestItem]](
            status="success",
            data=items,
            timestamp=datetime.now(timezone.utc),
            meta={"pending_count": len(items), "persistence": "database"},
        )

    items = list_pending_verifications(admin=current_user)
    return StandardEnvelope[List[VerificationRequestItem]](
        status="success",
        data=items,
        timestamp=datetime.now(timezone.utc),
        meta={"pending_count": len(items)},
    )


@router.post(
    "/verifications/{request_id}/decision",
    response_model=StandardEnvelope[VerificationRequestItem],
    summary="Decide Institutional Verification",
)
def review_verification(
    request_id: str = Path(..., description="Verification request ID"),
    request: VerificationDecisionRequest = ...,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[VerificationRequestItem]:
    record = decide_verification(
        request_id=request_id,
        decision=request.decision,
        admin=current_user,
        review_notes=request.review_notes,
    )
    return StandardEnvelope[VerificationRequestItem](
        status="success",
        data=record,
        timestamp=datetime.now(timezone.utc),
        meta={"decision": request.decision},
    )


@router.get(
    "/summary",
    response_model=StandardEnvelope[AdminSummaryResponse],
    summary="Get Institutional Ecosystem Summary",
)
def get_summary(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> StandardEnvelope[AdminSummaryResponse]:
    data = get_admin_summary(admin=current_user)
    return StandardEnvelope[AdminSummaryResponse](
        status="success",
        data=data,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/audit-logs",
    response_model=StandardEnvelope[List[AdminAuditLogItem]],
    summary="Get Immutable Administrative Audit Logs",
)
def get_audit_logs(
    current_user: AuthenticatedUser = Depends(require_role(["admin"])),
) -> StandardEnvelope[List[AdminAuditLogItem]]:
    logs = get_admin_audit_logs(admin=current_user)
    return StandardEnvelope[List[AdminAuditLogItem]](
        status="success",
        data=logs,
        timestamp=datetime.now(timezone.utc),
        meta={"total_entries": len(logs)},
    )


@router.get(
    "/users",
    response_model=StandardEnvelope[List[AdminUserItem]],
    summary="List Platform Users for Role Governance",
)
def get_admin_users(
    current_user: AuthenticatedUser = Depends(require_role(["admin"])),
) -> StandardEnvelope[List[AdminUserItem]]:
    users = list_managed_users(admin=current_user)
    return StandardEnvelope[List[AdminUserItem]](
        status="success",
        data=users,
        timestamp=datetime.now(timezone.utc),
        meta={"total_users": len(users)},
    )


@router.post(
    "/users/{user_id}/role",
    response_model=StandardEnvelope[AdminUserItem],
    summary="Assign Approved Role (Admin Only)",
)
def post_assign_user_role(
    user_id: str = Path(..., description="Target user ID"),
    body: RoleAssignmentRequest = ...,
    current_user: AuthenticatedUser = Depends(require_role(["admin"])),
) -> StandardEnvelope[AdminUserItem]:
    updated = assign_user_role(admin=current_user, target_user_id=user_id, new_role=body.role)
    return StandardEnvelope[AdminUserItem](
        status="success",
        data=updated,
        timestamp=datetime.now(timezone.utc),
        meta={"assigned_role": body.role},
    )
