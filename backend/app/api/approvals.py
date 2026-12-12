"""Approval decision endpoints for simulated state-changing actions."""

from fastapi import APIRouter, Depends

from app.auth.security import get_current_user
from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import ApprovalDecisionRequest, ApprovalRequestModel, Role, UserPublic
from app.security.approvals import decide_and_execute_approval

router = APIRouter(prefix="/api/approvals", tags=["approvals"])


@router.get("/{approval_id}", response_model=ApprovalRequestModel)
async def get_approval(
    approval_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> ApprovalRequestModel:
    """Fetch an approval request enforcing owner or support/admin authorization."""
    db = get_db()
    doc = db.approvals.find_one({"approval_id": approval_id})
    if not doc:
        raise AppError(404, "APPROVAL_NOT_FOUND", "Approval request not found.")
    if doc["user_id"] != current_user.user_id and current_user.role not in {Role.SUPPORT_ENGINEER, Role.ADMIN, Role.SUPER_ADMIN}:
        raise AppError(403, "FORBIDDEN", "You are not authorized to view this approval request.")
    return ApprovalRequestModel(**{k: v for k, v in doc.items() if k != "_id"})


@router.post("/{approval_id}/decide", response_model=ApprovalRequestModel)
async def decide_approval(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> ApprovalRequestModel:
    """Explicitly approve or reject a pending simulated action, triggering verification on execution."""
    return decide_and_execute_approval(
        approval_id=approval_id,
        decision_payload=payload,
        current_user=current_user,
    )
