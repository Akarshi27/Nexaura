"""Deterministic ticket management service with transition validation and duplicate prevention."""

import re
import uuid
from typing import Dict, List, Optional, Set, Tuple

from pymongo.database import Database

from app.core.database import get_db
from app.core.errors import AppError
from app.core.logging import redact_text
from app.models.schemas import (
    DiagnosticResult,
    IssueCategory,
    Priority,
    Role,
    SourceReference,
    TicketCreateRequest,
    TicketHistoryEntry,
    TicketModel,
    TicketNote,
    TicketStatus,
    TicketUpdateRequest,
    UserPublic,
    utc_now_iso,
)
from app.services.audit import record_audit_event
from app.services.notifications import notify_ticket_event
from app.tickets.sla import check_and_escalate_overdue_tickets, compute_sla_deadlines

ALLOWED_STATUS_TRANSITIONS: Dict[TicketStatus, Set[TicketStatus]] = {
    TicketStatus.OPEN: {
        TicketStatus.IN_PROGRESS,
        TicketStatus.WAITING_FOR_USER,
        TicketStatus.ESCALATED,
        TicketStatus.RESOLVED,
    },
    TicketStatus.IN_PROGRESS: {
        TicketStatus.WAITING_FOR_USER,
        TicketStatus.ESCALATED,
        TicketStatus.RESOLVED,
    },
    TicketStatus.WAITING_FOR_USER: {
        TicketStatus.IN_PROGRESS,
        TicketStatus.ESCALATED,
        TicketStatus.RESOLVED,
    },
    TicketStatus.ESCALATED: {
        TicketStatus.IN_PROGRESS,
        TicketStatus.WAITING_FOR_USER,
        TicketStatus.RESOLVED,
    },
    TicketStatus.RESOLVED: {
        TicketStatus.CLOSED,
        TicketStatus.IN_PROGRESS,
    },
    TicketStatus.CLOSED: set(),
}

ACTIVE_TICKET_STATUSES = {
    TicketStatus.OPEN.value,
    TicketStatus.IN_PROGRESS.value,
    TicketStatus.WAITING_FOR_USER.value,
    TicketStatus.ESCALATED.value,
}

CATEGORY_QUEUE_MAP: Dict[IssueCategory, str] = {
    IssueCategory.NETWORK: "Network Operations",
    IssueCategory.HARDWARE: "End User Computing",
    IssueCategory.SOFTWARE: "Enterprise Applications",
    IssueCategory.IDENTITY_ACCESS: "Identity & Access Management",
    IssueCategory.SECURITY: "Security Operations",
    IssueCategory.KNOWLEDGE_GENERAL: "IT Service Desk",
    IssueCategory.UNKNOWN: "IT Service Desk",
}


_STOP_TOKENS = {"the", "and", "for", "with", "that", "this", "from", "not", "issue", "help", "cannot", "unable"}


def _issue_tokens(text: str) -> Set[str]:
    tokens = set(re.findall(r"[a-z0-9]+", (text or "").lower()))
    return {t for t in tokens if len(t) > 2 and t not in _STOP_TOKENS}


def _is_same_issue(existing_title: str, existing_desc: str, new_title: str, new_desc: str) -> bool:
    existing_toks = _issue_tokens(f"{existing_title} {existing_desc}")
    new_toks = _issue_tokens(f"{new_title} {new_desc}")
    if not existing_toks or not new_toks:
        return True
    overlap = len(existing_toks & new_toks)
    smaller = min(len(existing_toks), len(new_toks))
    return (overlap / smaller) >= 0.25


def find_active_duplicate_ticket(
    requester_id: str,
    category: IssueCategory,
    conversation_id: Optional[str] = None,
    title: str = "",
    description: str = "",
    db: Optional[Database] = None,
) -> Optional[TicketModel]:
    """Find an active ticket only for the same conversation and same issue (never merges security)."""
    if category == IssueCategory.SECURITY or not conversation_id:
        return None
    target_db = db if db is not None else get_db()
    candidates = target_db.tickets.find(
        {
            "requester_id": requester_id,
            "conversation_id": conversation_id,
            "category": category.value,
            "status": {"$in": list(ACTIVE_TICKET_STATUSES)},
        }
    ).sort("updated_at", -1)
    for doc in candidates:
        if _is_same_issue(doc.get("title", ""), doc.get("description", ""), title, description):
            return TicketModel(**{k: v for k, v in doc.items() if k != "_id"})
    return None


def create_or_update_ticket_for_issue(
    *,
    requester: UserPublic,
    payload: TicketCreateRequest,
    conversation_summary: Optional[str] = None,
    sources: Optional[List[SourceReference]] = None,
    diagnostics: Optional[List[DiagnosticResult]] = None,
    escalated: bool = False,
    escalation_reason: Optional[str] = None,
    db: Optional[Database] = None,
) -> Tuple[TicketModel, bool]:
    """Create a ticket or update an existing active duplicate. Returns (ticket, was_created)."""
    target_db = db if db is not None else get_db()
    safe_title = redact_text(payload.title.strip())
    safe_desc = redact_text(payload.description.strip())
    safe_summary = redact_text(conversation_summary) if conversation_summary else None
    safe_esc_reason = redact_text(escalation_reason) if escalation_reason else None

    if not payload.force_new:
        existing = find_active_duplicate_ticket(
            requester.user_id,
            payload.category,
            payload.conversation_id,
            title=safe_title,
            description=safe_desc,
            db=target_db,
        )
        if existing:
            now = utc_now_iso()
            new_status = TicketStatus.ESCALATED if escalated else existing.status
            # Take the higher priority (lower PRIORITY_ORDER number)
            incoming_rank = PRIORITY_ORDER.get(payload.priority, 99)
            existing_rank = PRIORITY_ORDER.get(existing.priority, 99)
            final_priority = payload.priority if incoming_rank < existing_rank else existing.priority
            priority_note = (
                f" (priority raised from {existing.priority.value} to {final_priority.value})"
                if final_priority != existing.priority
                else ""
            )
            history_entry = TicketHistoryEntry(
                timestamp=now,
                actor_id=requester.user_id,
                actor_role=requester.role.value,
                action="duplicate_ticket_merged",
                from_status=existing.status,
                to_status=new_status,
                note=f"Appended follow-up evidence{priority_note}: {safe_desc[:200]}",
            )
            note = TicketNote(
                note_id=f"NOTE-{uuid.uuid4().hex[:8].upper()}",
                author_id=requester.user_id,
                author_name=requester.full_name,
                author_role=requester.role,
                content=safe_desc,
                internal=False,
                created_at=now,
            )
            merged_sources = existing.source_references + (sources or [])
            merged_diags = existing.diagnostic_evidence + (diagnostics or [])
            update_fields: dict = {
                "status": new_status.value,
                "priority": final_priority.value,
                "updated_at": now,
                "source_references": [s.model_dump() for s in merged_sources[-10:]],
                "diagnostic_evidence": [d.model_dump() for d in merged_diags[-10:]],
            }
            if final_priority != existing.priority:
                resp_due, res_due = compute_sla_deadlines(final_priority, existing.created_at)
                update_fields["first_response_due_at"] = resp_due
                update_fields["resolution_due_at"] = res_due
            if final_priority != existing.priority and payload.priority_reason:
                update_fields["priority_reason"] = redact_text(payload.priority_reason)
            elif payload.priority_reason and not existing.priority_reason:
                update_fields["priority_reason"] = redact_text(payload.priority_reason)
            if safe_summary:
                update_fields["conversation_summary"] = safe_summary
            if safe_esc_reason:
                update_fields["escalation_reason"] = safe_esc_reason

            target_db.tickets.update_one(
                {"ticket_id": existing.ticket_id},
                {
                    "$set": update_fields,
                    "$push": {
                        "notes": note.model_dump(),
                        "history": history_entry.model_dump(),
                    },
                },
            )
            updated_doc = target_db.tickets.find_one({"ticket_id": existing.ticket_id})
            record_audit_event(
                "ticket.updated",
                actor_user_id=requester.user_id,
                actor_role=requester.role.value,
                resource_type="ticket",
                resource_id=existing.ticket_id,
                details={"reason": "duplicate_active_ticket_merged", "status": new_status.value},
                db=target_db,
            )
            merged_model = TicketModel(**{k: v for k, v in updated_doc.items() if k != "_id"})
            notify_ticket_event(
                ticket=merged_model,
                event_kind="escalated" if escalated else "updated",
                actor_user_id=requester.user_id,
                db=target_db,
            )
            return merged_model, False

    now = utc_now_iso()
    resp_due, res_due = compute_sla_deadlines(payload.priority, now)
    ticket_id = f"TKT-{now[:10].replace('-', '')}-{uuid.uuid4().hex[:4].upper()}"
    initial_status = TicketStatus.ESCALATED if escalated else TicketStatus.OPEN
    ticket = TicketModel(
        ticket_id=ticket_id,
        title=safe_title,
        description=safe_desc,
        category=payload.category,
        priority=payload.priority,
        priority_reason=redact_text(payload.priority_reason) if payload.priority_reason else None,
        status=initial_status,
        requester_id=requester.user_id,
        requester_name=requester.full_name,
        requester_email=requester.email,
        assigned_queue=CATEGORY_QUEUE_MAP.get(payload.category, "IT Service Desk"),
        conversation_id=payload.conversation_id,
        conversation_summary=safe_summary,
        source_references=sources or [],
        diagnostic_evidence=diagnostics or [],
        escalation_reason=safe_esc_reason,
        first_response_due_at=resp_due,
        resolution_due_at=res_due,
        history=[
            TicketHistoryEntry(
                timestamp=now,
                actor_id=requester.user_id,
                actor_role=requester.role.value,
                action="ticket_escalated" if escalated else "ticket_created",
                to_status=initial_status,
                note=safe_esc_reason or "Ticket opened.",
            )
        ],
        created_at=now,
        updated_at=now,
    )
    target_db.tickets.insert_one(ticket.model_dump())
    record_audit_event(
        "ticket.escalated" if escalated else "ticket.created",
        actor_user_id=requester.user_id,
        actor_role=requester.role.value,
        resource_type="ticket",
        resource_id=ticket.ticket_id,
        details={"category": ticket.category.value, "priority": ticket.priority.value, "status": ticket.status.value},
        db=target_db,
    )
    notify_ticket_event(
        ticket=ticket,
        event_kind="escalated" if escalated else "created",
        actor_user_id=requester.user_id,
        db=target_db,
    )
    return ticket, True


PRIORITY_ORDER: Dict[Priority, int] = {
    Priority.P1: 1,
    Priority.P2: 2,
    Priority.P3: 3,
    Priority.P4: 4,
}


def _engineer_can_work_ticket(user: UserPublic, doc: dict) -> bool:
    if doc.get("assigned_to_id") == user.user_id:
        return True
    return doc.get("assigned_queue") in (user.assigned_queues or [])


def list_tickets_for_user(
    current_user: UserPublic,
    *,
    status: Optional[TicketStatus] = None,
    category: Optional[IssueCategory] = None,
    priority: Optional[Priority] = None,
    db: Optional[Database] = None,
) -> List[TicketModel]:
    """List tickets enforcing role/queue RBAC, checking overdue SLA tickets, and sorting by active -> priority -> age."""
    target_db = db if db is not None else get_db()
    check_and_escalate_overdue_tickets(target_db)
    query: dict = {}
    if current_user.role == Role.EMPLOYEE:
        query["requester_id"] = current_user.user_id
    elif current_user.role == Role.SUPPORT_ENGINEER:
        query["$or"] = [
            {"requester_id": current_user.user_id},
            {"assigned_to_id": current_user.user_id},
            {"assigned_queue": {"$in": current_user.assigned_queues or []}},
        ]
    if status:
        query["status"] = status.value
    if category:
        query["category"] = category.value
    if priority:
        query["priority"] = priority.value

    docs = target_db.tickets.find(query).sort("created_at", 1)
    tickets: List[TicketModel] = []
    for doc in docs:
        model = TicketModel(**{k: v for k, v in doc.items() if k != "_id"})
        if current_user.role == Role.EMPLOYEE or (
            current_user.role == Role.SUPPORT_ENGINEER and not _engineer_can_work_ticket(current_user, doc)
        ):
            model.notes = [n for n in model.notes if not n.internal]
        tickets.append(model)

    tickets.sort(
        key=lambda t: (
            0 if t.status.value in ACTIVE_TICKET_STATUSES else 1,
            PRIORITY_ORDER.get(t.priority, 99),
            t.created_at,
        )
    )
    return tickets


def get_ticket_by_id(
    ticket_id: str,
    current_user: UserPublic,
    db: Optional[Database] = None,
) -> TicketModel:
    """Retrieve a single ticket enforcing ownership for employees and queue scope for engineers."""
    target_db = db if db is not None else get_db()
    doc = target_db.tickets.find_one({"ticket_id": ticket_id})
    if not doc:
        raise AppError(404, "TICKET_NOT_FOUND", f"Ticket '{ticket_id}' not found.")

    if current_user.role == Role.EMPLOYEE and doc["requester_id"] != current_user.user_id:
        record_audit_event(
            "ticket.access_denied",
            actor_user_id=current_user.user_id,
            actor_role=current_user.role.value,
            resource_type="ticket",
            resource_id=ticket_id,
            outcome="denied",
            db=target_db,
        )
        raise AppError(403, "FORBIDDEN", "You are not permitted to view another employee's ticket.")

    if current_user.role == Role.SUPPORT_ENGINEER:
        is_owner = doc["requester_id"] == current_user.user_id
        if not is_owner and not _engineer_can_work_ticket(current_user, doc):
            record_audit_event(
                "ticket.access_denied",
                actor_user_id=current_user.user_id,
                actor_role=current_user.role.value,
                resource_type="ticket",
                resource_id=ticket_id,
                outcome="denied",
                db=target_db,
            )
            raise AppError(403, "FORBIDDEN", "You are not permitted to access tickets outside your assigned queues.")

    model = TicketModel(**{k: v for k, v in doc.items() if k != "_id"})
    if current_user.role == Role.EMPLOYEE or (
        current_user.role == Role.SUPPORT_ENGINEER and not _engineer_can_work_ticket(current_user, doc)
    ):
        model.notes = [n for n in model.notes if not n.internal]
    return model


def update_ticket(
    ticket_id: str,
    payload: TicketUpdateRequest,
    current_user: UserPublic,
    db: Optional[Database] = None,
) -> TicketModel:
    """Update ticket status, assignment, or notes with strict RBAC and transition checks."""
    target_db = db if db is not None else get_db()
    existing = get_ticket_by_id(ticket_id, current_user, db=target_db)
    now = utc_now_iso()
    set_fields: dict = {"updated_at": now}
    history_entries: List[dict] = []
    notes_to_push: List[dict] = []

    is_staff_on_ticket = current_user.role in {Role.ADMIN, Role.SUPER_ADMIN} or (
        current_user.role == Role.SUPPORT_ENGINEER
        and (
            existing.assigned_to_id == current_user.user_id
            or existing.assigned_queue in (current_user.assigned_queues or [])
        )
    )

    if not is_staff_on_ticket:
        # Requester-only permissions: add public comment, or Close / Reopen a Resolved ticket
        if payload.assigned_to_id or payload.assigned_queue or payload.priority or payload.internal_note:
            raise AppError(403, "FORBIDDEN", "You cannot modify assignment, priority, or internal notes on this ticket.")
        if payload.status:
            if existing.status != TicketStatus.RESOLVED or payload.status not in {TicketStatus.CLOSED, TicketStatus.IN_PROGRESS}:
                raise AppError(403, "FORBIDDEN", "You may only close or reopen a resolved ticket.")

    if current_user.role == Role.SUPPORT_ENGINEER and is_staff_on_ticket:
        if payload.assigned_to_id is not None and payload.assigned_to_id != current_user.user_id:
            raise AppError(403, "FORBIDDEN", "Support engineers can only take tickets for themselves.")
        if payload.assigned_queue is not None and payload.assigned_queue not in (current_user.assigned_queues or []):
            raise AppError(403, "FORBIDDEN", "Support engineers cannot move tickets outside their assigned queues.")

    if payload.status and payload.status != existing.status:
        allowed = ALLOWED_STATUS_TRANSITIONS.get(existing.status, set())
        if payload.status not in allowed:
            raise AppError(
                400,
                "INVALID_STATUS_TRANSITION",
                f"Cannot transition ticket from '{existing.status.value}' to '{payload.status.value}'.",
            )
        if payload.status == TicketStatus.RESOLVED:
            res_note = (payload.resolution_notes or "").strip()
            if not res_note:
                raise AppError(
                    400,
                    "RESOLUTION_NOTE_REQUIRED",
                    "A resolution note is required when resolving a ticket.",
                )
            set_fields["resolved_at"] = now
        if is_staff_on_ticket and not existing.first_responded_at:
            set_fields["first_responded_at"] = now
        set_fields["status"] = payload.status.value
        history_entries.append(
            TicketHistoryEntry(
                timestamp=now,
                actor_id=current_user.user_id,
                actor_role=current_user.role.value,
                action="status_changed",
                from_status=existing.status,
                to_status=payload.status,
                note=redact_text(payload.resolution_notes) if payload.resolution_notes else payload.escalation_reason,
            ).model_dump()
        )

    if payload.assigned_to_id is not None:
        assignee = target_db.users.find_one({"user_id": payload.assigned_to_id})
        if not assignee or assignee.get("role") not in {Role.SUPPORT_ENGINEER.value, Role.ADMIN.value, Role.SUPER_ADMIN.value}:
            raise AppError(400, "INVALID_ASSIGNEE", "Assignee must be an active support engineer or admin.")
        set_fields["assigned_to_id"] = assignee["user_id"]
        set_fields["assigned_to_name"] = assignee["full_name"]
        history_entries.append(
            TicketHistoryEntry(
                timestamp=now,
                actor_id=current_user.user_id,
                actor_role=current_user.role.value,
                action="assigned",
                note=f"Assigned to {assignee['full_name']}",
            ).model_dump()
        )

    if payload.assigned_queue is not None:
        set_fields["assigned_queue"] = payload.assigned_queue
    if payload.priority is not None:
        set_fields["priority"] = payload.priority.value
        if payload.priority != existing.priority:
            resp_due, res_due = compute_sla_deadlines(payload.priority, existing.created_at)
            set_fields["first_response_due_at"] = resp_due
            set_fields["resolution_due_at"] = res_due
    if payload.resolution_notes is not None:
        set_fields["resolution_notes"] = redact_text(payload.resolution_notes.strip())
    if payload.escalation_reason is not None:
        set_fields["escalation_reason"] = redact_text(payload.escalation_reason.strip())

    if payload.note and payload.note.strip():
        if is_staff_on_ticket and not payload.internal_note and not existing.first_responded_at:
            set_fields["first_responded_at"] = now
        clean_note = redact_text(payload.note.strip())
        note_obj = TicketNote(
            note_id=f"NOTE-{uuid.uuid4().hex[:8].upper()}",
            author_id=current_user.user_id,
            author_name=current_user.full_name,
            author_role=current_user.role,
            content=clean_note,
            internal=bool(payload.internal_note),
            created_at=now,
        )
        notes_to_push.append(note_obj.model_dump())
        history_entries.append(
            TicketHistoryEntry(
                timestamp=now,
                actor_id=current_user.user_id,
                actor_role=current_user.role.value,
                action="internal_note_added" if payload.internal_note else "note_added",
                note="Internal note added" if payload.internal_note else clean_note[:120],
            ).model_dump()
        )

    update_ops: dict = {"$set": set_fields}
    push_ops: dict = {}
    if notes_to_push:
        push_ops["notes"] = {"$each": notes_to_push}
    if history_entries:
        push_ops["history"] = {"$each": history_entries}
    if push_ops:
        update_ops["$push"] = push_ops

    target_db.tickets.update_one({"ticket_id": ticket_id}, update_ops)
    updated_doc = target_db.tickets.find_one({"ticket_id": ticket_id})

    record_audit_event(
        "ticket.updated",
        actor_user_id=current_user.user_id,
        actor_role=current_user.role.value,
        resource_type="ticket",
        resource_id=ticket_id,
        details={"updated_fields": list(set_fields.keys())},
        db=target_db,
    )
    model = TicketModel(**{k: v for k, v in updated_doc.items() if k != "_id"})
    only_internal_note = (
        bool(payload.note and payload.note.strip())
        and bool(payload.internal_note)
        and not payload.status
        and not payload.assigned_to_id
        and not payload.priority
    )
    event_kind = (
        "resolved"
        if payload.status == TicketStatus.RESOLVED
        else "escalated"
        if payload.status == TicketStatus.ESCALATED
        else "assigned"
        if payload.assigned_to_id
        else "updated"
    )
    notify_ticket_event(
        ticket=model,
        event_kind=event_kind,
        actor_user_id=current_user.user_id,
        includes_only_internal_note=only_internal_note,
        db=target_db,
    )
    if not is_staff_on_ticket:
        model.notes = [n for n in model.notes if not n.internal]
    return model
