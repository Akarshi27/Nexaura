"""Admin endpoints for user role governance, audit inspection, and system status."""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Query

from app.agents.llm import llm_adapter
from app.auth.security import require_roles
from app.core.config import get_settings
from app.core.database import check_mongo_health, get_db
from app.core.errors import AppError
from app.models.schemas import AuditEvent, Role, RoleUpdateRequest, UserPublic
from app.services.audit import record_audit_event

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/users", response_model=List[UserPublic])
async def list_users(
    _: UserPublic = Depends(require_roles(Role.ADMIN)),
) -> List[UserPublic]:
    """List all users (admin only)."""
    db = get_db()
    docs = db.users.find().sort("created_at", 1)
    return [
        UserPublic(
            user_id=d["user_id"],
            email=d["email"],
            full_name=d["full_name"],
            department=d["department"],
            role=Role(d["role"]),
            is_active=d.get("is_active", True),
            created_at=d["created_at"],
        )
        for d in docs
    ]


@router.patch("/users/{user_id}/role", response_model=UserPublic)
async def update_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    current_admin: UserPublic = Depends(require_roles(Role.ADMIN)),
) -> UserPublic:
    """Update a user's RBAC role (admin only)."""
    db = get_db()
    target = db.users.find_one({"user_id": user_id})
    if not target:
        raise AppError(404, "USER_NOT_FOUND", "User not found.")

    previous_role = target["role"]
    db.users.update_one({"user_id": user_id}, {"$set": {"role": payload.role.value}})
    updated = db.users.find_one({"user_id": user_id})

    record_audit_event(
        "admin.role_updated",
        actor_user_id=current_admin.user_id,
        actor_role=current_admin.role.value,
        resource_type="user",
        resource_id=user_id,
        details={"previous_role": previous_role, "new_role": payload.role.value},
    )
    return UserPublic(
        user_id=updated["user_id"],
        email=updated["email"],
        full_name=updated["full_name"],
        department=updated["department"],
        role=Role(updated["role"]),
        is_active=updated.get("is_active", True),
        created_at=updated["created_at"],
    )


@router.get("/audit-events", response_model=List[AuditEvent])
async def list_audit_events(
    limit: int = Query(default=100, ge=1, le=500),
    event_type: str | None = Query(default=None),
    _: UserPublic = Depends(require_roles(Role.ADMIN)),
) -> List[AuditEvent]:
    """List recent audit events (admin only)."""
    db = get_db()
    query: Dict[str, Any] = {}
    if event_type:
        query["event_type"] = event_type
    docs = db.audit_events.find(query).sort("timestamp", -1).limit(limit)
    return [AuditEvent(**{k: v for k, v in doc.items() if k != "_id"}) for doc in docs]


@router.get("/system-status", response_model=Dict[str, Any])
async def get_system_status(
    _: UserPublic = Depends(require_roles(Role.ADMIN)),
) -> Dict[str, Any]:
    """Return operational summary for administrators."""
    db = get_db()
    settings = get_settings()
    provider, api_key, model, _ = settings.resolve_llm_config()
    return {
        "mongodb_connected": check_mongo_health(),
        "llm_provider": provider,
        "llm_model": model,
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
