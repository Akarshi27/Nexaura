"""Configurable SLA deadline calculation and idempotent single-escalation overdue checking."""

from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from pymongo.database import Database

from app.core.config import get_settings
from app.core.database import get_db
from app.models.schemas import Priority, TicketHistoryEntry, TicketModel, TicketStatus
from app.services.audit import record_audit_event
from app.services.notifications import notify_ticket_event


def get_sla_minutes(priority: Priority) -> Tuple[int, int]:
    """Return (first_response_minutes, resolution_minutes) from configurable settings."""
    s = get_settings()
    mapping = {
        Priority.P1: (s.sla_p1_response_minutes, s.sla_p1_resolution_minutes),
        Priority.P2: (s.sla_p2_response_minutes, s.sla_p2_resolution_minutes),
        Priority.P3: (s.sla_p3_response_minutes, s.sla_p3_resolution_minutes),
        Priority.P4: (s.sla_p4_response_minutes, s.sla_p4_resolution_minutes),
    }
    return mapping.get(priority, (s.sla_p3_response_minutes, s.sla_p3_resolution_minutes))


def compute_sla_deadlines(priority: Priority, created_at_iso: Optional[str] = None) -> Tuple[str, str]:
    """Compute ISO timestamps for (first_response_due_at, resolution_due_at)."""
    base = datetime.fromisoformat(created_at_iso) if created_at_iso else datetime.now(timezone.utc)
    if base.tzinfo is None:
        base = base.replace(tzinfo=timezone.utc)
    resp_mins, res_mins = get_sla_minutes(priority)
    return (base + timedelta(minutes=resp_mins)).isoformat(), (base + timedelta(minutes=res_mins)).isoformat()


def check_and_escalate_overdue_tickets(db: Optional[Database] = None) -> int:
    """
    Find active tickets that breached first-response or resolution SLA deadlines.
    Atomically flag, escalate to admins, record history, and notify ONCE per ticket.
    """
    target_db = db if db is not None else get_db()
    now_dt = datetime.now(timezone.utc)
    now_iso = now_dt.isoformat()
    active_statuses = [
        TicketStatus.OPEN.value,
        TicketStatus.IN_PROGRESS.value,
        TicketStatus.WAITING_FOR_USER.value,
        TicketStatus.ESCALATED.value,
    ]

    escalated_count = 0
    candidates = target_db.tickets.find(
        {
            "status": {"$in": active_statuses},
            "overdue_escalated": {"$ne": True},
        }
    )
    for doc in candidates:
        resp_due = doc.get("first_response_due_at")
        res_due = doc.get("resolution_due_at")
        first_resp_at = doc.get("first_responded_at")

        breached_response = False
        breached_resolution = False
        if resp_due and not first_resp_at:
            try:
                if now_dt > datetime.fromisoformat(resp_due):
                    breached_response = True
            except ValueError:
                pass
        if res_due:
            try:
                if now_dt > datetime.fromisoformat(res_due):
                    breached_resolution = True
            except ValueError:
                pass

        if not breached_response and not breached_resolution:
            continue

        breach_reason = (
            "Resolution SLA deadline exceeded."
            if breached_resolution
            else "First-response SLA deadline exceeded."
        )
        old_status = TicketStatus(doc["status"])
        history_entry = TicketHistoryEntry(
            timestamp=now_iso,
            actor_id="system-sla",
            actor_role="system",
            action="sla_overdue_escalated",
            from_status=old_status,
            to_status=TicketStatus.ESCALATED,
            note=breach_reason,
        ).model_dump()

        # Atomic guard so concurrent wakes or list fetches never escalate twice
        res = target_db.tickets.update_one(
            {"ticket_id": doc["ticket_id"], "overdue_escalated": {"$ne": True}},
            {
                "$set": {
                    "is_overdue": True,
                    "overdue_escalated": True,
                    "status": TicketStatus.ESCALATED.value,
                    "updated_at": now_iso,
                },
                "$push": {"history": history_entry},
            },
        )
        if res.modified_count == 1:
            updated_doc = target_db.tickets.find_one({"ticket_id": doc["ticket_id"]})
            ticket_model = TicketModel(**{k: v for k, v in updated_doc.items() if k != "_id"})
            record_audit_event(
                "ticket.sla_overdue",
                actor_user_id="system-sla",
                actor_role="system",
                resource_type="ticket",
                resource_id=ticket_model.ticket_id,
                details={"reason": breach_reason, "priority": ticket_model.priority.value},
                db=target_db,
            )
            notify_ticket_event(
                ticket=ticket_model,
                event_kind="overdue",
                actor_user_id="system-sla",
                db=target_db,
            )
            escalated_count += 1

    return escalated_count
