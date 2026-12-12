"""Ticket management API endpoints with backend-enforced RBAC."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.auth.security import get_current_user, require_roles
from app.core.database import get_db
from app.models.schemas import (
    IssueCategory,
    Priority,
    Role,
    TicketAIAssistResponse,
    TicketCreateRequest,
    TicketModel,
    TicketStatus,
    TicketUpdateRequest,
    UserPublic,
)
from app.tickets.ai_assist import generate_ticket_ai_assist
from app.tickets.service import (
    create_or_update_ticket_for_issue,
    get_ticket_by_id,
    list_tickets_for_user,
    update_ticket,
)

router = APIRouter(prefix="/api/tickets", tags=["tickets"])


class TicketCreateResponse(BaseModel):
    ticket: TicketModel
    created_new: bool


class AssigneeOption(BaseModel):
    user_id: str
    full_name: str
    email: str
    role: Role


@router.get("", response_model=List[TicketModel])
async def list_tickets(
    status: Optional[TicketStatus] = Query(default=None),
    category: Optional[IssueCategory] = Query(default=None),
    priority: Optional[Priority] = Query(default=None),
    current_user: UserPublic = Depends(get_current_user),
) -> List[TicketModel]:
    """List tickets: employees see only their own; support engineers and admins see queue."""
    return list_tickets_for_user(
        current_user,
        status=status,
        category=category,
        priority=priority,
    )


@router.post("", response_model=TicketCreateResponse)
async def create_ticket(
    payload: TicketCreateRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> TicketCreateResponse:
    """Create a support ticket or merge into an active duplicate unless force_new=True."""
    ticket, created_new = create_or_update_ticket_for_issue(
        requester=current_user,
        payload=payload,
    )
    return TicketCreateResponse(ticket=ticket, created_new=created_new)


@router.get("/assignees/list", response_model=List[AssigneeOption])
async def list_ticket_assignees(
    _: UserPublic = Depends(require_roles(Role.SUPPORT_ENGINEER, Role.ADMIN, Role.SUPER_ADMIN)),
) -> List[AssigneeOption]:
    """List support engineers and admins eligible for ticket assignment."""
    db = get_db()
    docs = db.users.find(
        {"role": {"$in": [Role.SUPPORT_ENGINEER.value, Role.ADMIN.value, Role.SUPER_ADMIN.value]}, "is_active": True}
    )
    return [
        AssigneeOption(
            user_id=d["user_id"],
            full_name=d["full_name"],
            email=d["email"],
            role=Role(d["role"]),
        )
        for d in docs
    ]


@router.get("/{ticket_id}", response_model=TicketModel)
async def get_ticket(
    ticket_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> TicketModel:
    """Get ticket details enforcing ownership for employees."""
    return get_ticket_by_id(ticket_id, current_user)


@router.patch("/{ticket_id}", response_model=TicketModel)
async def patch_ticket(
    ticket_id: str,
    payload: TicketUpdateRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> TicketModel:
    """Update ticket status, assignment, or notes with backend transition and RBAC checks."""
    return update_ticket(ticket_id, payload, current_user)


@router.post("/{ticket_id}/ai-assist", response_model=TicketAIAssistResponse)
async def ticket_ai_assist(
    ticket_id: str,
    current_user: UserPublic = Depends(require_roles(Role.SUPPORT_ENGINEER, Role.ADMIN, Role.SUPER_ADMIN)),
) -> TicketAIAssistResponse:
    """Generate a grounded AI summary and editable reply draft for staff (never auto-sent)."""
    ticket = get_ticket_by_id(ticket_id, current_user)
    if current_user.role == Role.SUPPORT_ENGINEER:
        in_queue = ticket.assigned_to_id == current_user.user_id or ticket.assigned_queue in (current_user.assigned_queues or [])
        if not in_queue:
            from app.core.errors import AppError

            raise AppError(403, "FORBIDDEN", "You can only request AI assist for tickets in your assigned queues.")
    return generate_ticket_ai_assist(ticket=ticket, current_staff=current_user)
