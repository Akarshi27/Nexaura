"""Admin and Super Admin endpoints for user/ID-number governance, audit inspection, and system status."""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Query

from app.agents.llm import llm_adapter
from app.auth.id_numbers import (
    backfill_missing_id_numbers,
    issue_id_number,
    reissue_user_id_number,
)
from app.auth.security import is_valid_email, require_roles
from app.core.config import get_settings
from app.core.database import check_mongo_health, get_db
from app.core.errors import AppError
from app.models.schemas import (
    AuditEvent,
    IdNumberIssuedResponse,
    IdNumberIssueRequest,
    IdNumberSummary,
    KnowledgeGapEntry,
    Role,
    RoleUpdateRequest,
    UserPublic,
)
from app.services.audit import record_audit_event
from app.services.feedback_and_gaps import compute_admin_analytics, list_grouped_knowledge_gaps

router = APIRouter(prefix="/api/admin", tags=["admin"])

MANAGED_BY_ADMIN_ROLES = {Role.EMPLOYEE, Role.SUPPORT_ENGINEER}


def _require_can_manage_role(actor: UserPublic, target_role: Role, new_role: Role | None = None) -> None:
    """Admins can only manage employees and engineers; super_admin can manage everyone."""
    if actor.role == Role.SUPER_ADMIN:
        return
    if target_role not in MANAGED_BY_ADMIN_ROLES:
        raise AppError(403, "FORBIDDEN", "Admins can only manage employee and support engineer accounts.")
    if new_role is not None and new_role not in MANAGED_BY_ADMIN_ROLES:
        raise AppError(403, "FORBIDDEN", "Only a Super Admin can assign admin or super admin roles.")


@router.get("/users", response_model=List[UserPublic])
async def list_users(
    _: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> List[UserPublic]:
    """List users (admin and super admin)."""
    db = get_db()
    docs = db.users.find().sort("created_at", 1)
    return [
        UserPublic(
            user_id=d["user_id"],
            email=d["email"],
            full_name=d["full_name"],
            department=d["department"],
            role=Role(d["role"]),
            assigned_queues=d.get("assigned_queues", []),
            id_number_hint=d.get("id_number_hint"),
            is_active=d.get("is_active", True),
            created_at=d["created_at"],
        )
        for d in docs
    ]


@router.patch("/users/{user_id}/role", response_model=UserPublic)
async def update_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    current_admin: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> UserPublic:
    """Update a user's RBAC role and optional engineer queues within caller's authority."""
    db = get_db()
    target = db.users.find_one({"user_id": user_id})
    if not target:
        raise AppError(404, "USER_NOT_FOUND", "User not found.")

    previous_role = Role(target["role"])
    _require_can_manage_role(current_admin, previous_role, payload.role)

    update_fields: Dict[str, Any] = {"role": payload.role.value}
    if payload.assigned_queues is not None:
        update_fields["assigned_queues"] = payload.assigned_queues
    db.users.update_one({"user_id": user_id}, {"$set": update_fields})
    updated = db.users.find_one({"user_id": user_id})

    record_audit_event(
        "admin.role_updated",
        actor_user_id=current_admin.user_id,
        actor_role=current_admin.role.value,
        resource_type="user",
        resource_id=user_id,
        details={"previous_role": previous_role.value, "new_role": payload.role.value},
    )
    return UserPublic(
        user_id=updated["user_id"],
        email=updated["email"],
        full_name=updated["full_name"],
        department=updated["department"],
        role=Role(updated["role"]),
        assigned_queues=updated.get("assigned_queues", []),
        id_number_hint=updated.get("id_number_hint"),
        is_active=updated.get("is_active", True),
        created_at=updated["created_at"],
    )


@router.get("/id-numbers", response_model=List[IdNumberSummary])
async def list_id_numbers(
    current_admin: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> List[IdNumberSummary]:
    """List issued ID numbers (hashes never exposed; admins see employee/engineer IDs only)."""
    db = get_db()
    query: Dict[str, Any] = {}
    if current_admin.role == Role.ADMIN:
        query["role"] = {"$in": [Role.EMPLOYEE.value, Role.SUPPORT_ENGINEER.value]}
    docs = db.id_numbers.find(query).sort("created_at", -1)
    return [
        IdNumberSummary(
            record_id=d["record_id"],
            role=Role(d["role"]),
            id_hint=d["id_hint"],
            status=d["status"],
            assigned_user_id=d.get("assigned_user_id"),
            assigned_email=d.get("assigned_email"),
            assigned_queues=d.get("assigned_queues", []),
            created_at=d["created_at"],
            used_at=d.get("used_at"),
        )
        for d in docs
    ]


@router.post("/id-numbers", response_model=IdNumberIssuedResponse)
async def create_id_number(
    payload: IdNumberIssueRequest,
    current_admin: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> IdNumberIssuedResponse:
    """Issue a single-use <ROLE>-<6 digits> ID number for a new user's email (plaintext returned once)."""
    _require_can_manage_role(current_admin, payload.role, payload.role)
    email_norm = payload.assigned_email.strip().lower()
    if not is_valid_email(email_norm):
        raise AppError(400, "INVALID_EMAIL", "Please provide a valid email address for the new user.")
    db = get_db()
    if db.users.find_one({"email": email_norm}):
        raise AppError(
            409,
            "EMAIL_EXISTS",
            "An account with this email already exists. Use Reissue ID or Backfill for existing users.",
        )
    return issue_id_number(
        role=payload.role,
        actor=current_admin,
        assigned_email=email_norm,
        assigned_queues=payload.assigned_queues,
        temporary_password=payload.temporary_password,
        status="unused",
        db=db,
    )


@router.post("/users/{user_id}/reissue-id", response_model=IdNumberIssuedResponse)
async def reissue_id_for_user(
    user_id: str,
    current_admin: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> IdNumberIssuedResponse:
    """Issue a personal ID number (or revoke existing active ID and issue a new one) for an existing user."""
    db = get_db()
    target = db.users.find_one({"user_id": user_id})
    if not target:
        raise AppError(404, "USER_NOT_FOUND", "User not found.")
    _require_can_manage_role(current_admin, Role(target["role"]))
    return reissue_user_id_number(target_user_id=user_id, actor=current_admin, db=db)


@router.post("/id-numbers/backfill", response_model=List[IdNumberIssuedResponse])
async def backfill_ids(
    current_admin: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> List[IdNumberIssuedResponse]:
    """One-time issuance of personal ID numbers for existing DB users missing one."""
    allowed = [Role.EMPLOYEE, Role.SUPPORT_ENGINEER] if current_admin.role == Role.ADMIN else None
    return backfill_missing_id_numbers(actor=current_admin, allowed_roles=allowed)


@router.get("/audit-events", response_model=List[AuditEvent])
async def list_audit_events(
    limit: int = Query(default=100, ge=1, le=500),
    event_type: str | None = Query(default=None),
    _: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> List[AuditEvent]:
    """List recent audit events (admin and super admin)."""
    db = get_db()
    query: Dict[str, Any] = {}
    if event_type:
        query["event_type"] = event_type
    docs = db.audit_events.find(query).sort("timestamp", -1).limit(limit)
    return [AuditEvent(**{k: v for k, v in doc.items() if k != "_id"}) for doc in docs]


@router.get("/system-status", response_model=Dict[str, Any])
async def get_system_status(
    _: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> Dict[str, Any]:
    """Return operational summary for administrators."""
    db = get_db()
    settings = get_settings()
    provider, api_key, model, _ = settings.resolve_llm_config()
    return {
        "mongodb_connected": check_mongo_health(),
        "llm_provider": provider,
        "llm_model": model,
        "llm_active_model": llm_adapter.last_model_used or model,
        "llm_configured": bool(api_key) and provider != "deterministic",
        "llm_last_error": llm_adapter.last_error,
        "llm_last_error_at": llm_adapter.last_error_at,
        "llm_last_success_at": llm_adapter.last_success_at,
        "counts": {
            "users": db.users.count_documents({}),
            "conversations": db.conversations.count_documents({}),
            "tickets": db.tickets.count_documents({}),
            "documents_shared": db.documents.count_documents({"scope": "shared"}),
            "documents_private": db.documents.count_documents({"scope": "conversation"}),
            "approvals_pending": db.approvals.count_documents({"status": "pending"}),
            "audit_events": db.audit_events.count_documents({}),
        },
    }


@router.get("/knowledge-gaps", response_model=List[KnowledgeGapEntry])
async def get_knowledge_gaps(
    _: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> List[KnowledgeGapEntry]:
    """List grouped thumbs-down answers and unanswered IT topics (admin/super_admin only)."""
    return list_grouped_knowledge_gaps()


@router.get("/analytics", response_model=Dict[str, Any])
async def get_admin_analytics(
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    _: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> Dict[str, Any]:
    """Return real database ticket metrics and chart series (admin/super_admin only)."""
    return compute_admin_analytics(start_date=start_date, end_date=end_date)
