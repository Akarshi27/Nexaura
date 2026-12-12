"""In-app notification persistence and optional non-blocking SMTP email dispatch."""

import smtplib
import uuid
from email.message import EmailMessage
from typing import List, Optional

from pymongo.database import Database

from app.core.config import get_settings
from app.core.database import get_db
from app.core.logging import get_logger, redact_text
from app.models.schemas import NotificationModel, Role, TicketModel, utc_now_iso

logger = get_logger(__name__)


def _send_email_if_configured(to_email: str, subject: str, body: str) -> None:
    """Send optional SMTP email; failures are logged and never block ticket operations."""
    settings = get_settings()
    if not settings.smtp_host or not settings.smtp_from or not to_email:
        return
    try:
        msg = EmailMessage()
        msg["From"] = settings.smtp_from
        msg["To"] = to_email
        msg["Subject"] = redact_text(subject)[:200]
        msg.set_content(redact_text(body))
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=5) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_user and settings.smtp_password:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
    except Exception as exc:
        logger.warning(
            "Optional SMTP email dispatch failed (non-blocking)",
            extra={"extra_data": {"to_email": to_email, "error": redact_text(str(exc))}},
        )


def create_notification(
    *,
    user_id: str,
    title: str,
    message: str,
    ticket_id: Optional[str] = None,
    category: str = "ticket",
    to_email: Optional[str] = None,
    db: Optional[Database] = None,
) -> NotificationModel:
    target_db = db if db is not None else get_db()
    notif = NotificationModel(
        notification_id=f"NTF-{uuid.uuid4().hex[:10].upper()}",
        user_id=user_id,
        title=redact_text(title)[:160],
        message=redact_text(message)[:500],
        ticket_id=ticket_id,
        category=category,
        read=False,
        created_at=utc_now_iso(),
    )
    target_db.notifications.insert_one(notif.model_dump())
    if to_email:
        _send_email_if_configured(to_email, notif.title, notif.message)
    return notif


def notify_ticket_event(
    *,
    ticket: TicketModel,
    event_kind: str,  # created, escalated, updated, resolved, overdue
    actor_user_id: Optional[str] = None,
    includes_only_internal_note: bool = False,
    db: Optional[Database] = None,
) -> None:
    """
    Dispatch notifications according to role rules:
    - Employee (requester): created, escalated, updated, resolved (NEVER internal notes!)
    - Engineers in ticket's queue or assigned_to_id: new or assigned tickets
    - Admins & Super Admins: P1 and overdue tickets
    """
    target_db = db if db is not None else get_db()
    notified_users = set()

    # 1. Notify requester employee (never leak internal notes, skip internal-note-only updates)
    if not includes_only_internal_note and ticket.requester_id and ticket.requester_id != actor_user_id:
        req_doc = target_db.users.find_one({"user_id": ticket.requester_id})
        req_email = req_doc.get("email") if req_doc else ticket.requester_email
        if event_kind == "created":
            msg = f"Your ticket {ticket.ticket_id} ({ticket.priority.value}) has been created in {ticket.assigned_queue}."
        elif event_kind == "escalated":
            msg = f"Your ticket {ticket.ticket_id} has been escalated to {ticket.assigned_queue}."
        elif event_kind == "resolved":
            res_note = redact_text(ticket.resolution_notes or "")
            msg = f"Your ticket {ticket.ticket_id} has been marked Resolved. {res_note}".strip()
        elif event_kind == "overdue":
            msg = f"Your ticket {ticket.ticket_id} exceeded its SLA target and has been escalated for review."
        else:
            msg = f"Your ticket {ticket.ticket_id} was updated (Status: {ticket.status.value})."

        create_notification(
            user_id=ticket.requester_id,
            title=f"Ticket {ticket.ticket_id}: {event_kind.capitalize()}",
            message=msg,
            ticket_id=ticket.ticket_id,
            category="sla" if event_kind == "overdue" else "ticket",
            to_email=req_email,
            db=target_db,
        )
        notified_users.add(ticket.requester_id)

    # 2. Notify engineers in ticket's queue or assignee for new/escalated/assigned events
    if event_kind in {"created", "escalated", "assigned"}:
        eng_query = {
            "is_active": True,
            "role": Role.SUPPORT_ENGINEER.value,
            "$or": [{"assigned_queues": ticket.assigned_queue}],
        }
        if ticket.assigned_to_id:
            eng_query["$or"].append({"user_id": ticket.assigned_to_id})

        for eng in target_db.users.find(eng_query):
            uid = eng["user_id"]
            if uid == actor_user_id or uid in notified_users:
                continue
            action_desc = "assigned to you" if uid == ticket.assigned_to_id else f"in queue {ticket.assigned_queue}"
            create_notification(
                user_id=uid,
                title=f"Queue Alert: {ticket.ticket_id} ({ticket.priority.value})",
                message=f"Ticket {ticket.ticket_id} ({ticket.title[:80]}) is {action_desc}.",
                ticket_id=ticket.ticket_id,
                to_email=eng.get("email"),
                db=target_db,
            )
            notified_users.add(uid)
    elif ticket.assigned_to_id and ticket.assigned_to_id != actor_user_id and ticket.assigned_to_id not in notified_users:
        assignee_doc = target_db.users.find_one({"user_id": ticket.assigned_to_id})
        if assignee_doc:
            create_notification(
                user_id=ticket.assigned_to_id,
                title=f"Ticket {ticket.ticket_id}: {event_kind.capitalize()}",
                message=f"Assigned ticket {ticket.ticket_id} was updated ({ticket.status.value}).",
                ticket_id=ticket.ticket_id,
                to_email=assignee_doc.get("email"),
                db=target_db,
            )
            notified_users.add(ticket.assigned_to_id)

    # 3. Notify admins & super_admins of P1 and overdue tickets
    if ticket.priority.value == "P1" or event_kind == "overdue":
        for adm in target_db.users.find({"is_active": True, "role": {"$in": [Role.ADMIN.value, Role.SUPER_ADMIN.value]}}):
            uid = adm["user_id"]
            if uid == actor_user_id or uid in notified_users:
                continue
            reason_label = "SLA Overdue" if event_kind == "overdue" else "P1 Critical"
            create_notification(
                user_id=uid,
                title=f"{reason_label}: {ticket.ticket_id}",
                message=f"{reason_label} ticket {ticket.ticket_id} ({ticket.assigned_queue}) requires attention.",
                ticket_id=ticket.ticket_id,
                category="sla" if event_kind == "overdue" else "ticket",
                to_email=adm.get("email"),
                db=target_db,
            )
            notified_users.add(uid)


def list_notifications_for_user(user_id: str, limit: int = 50, db: Optional[Database] = None) -> List[NotificationModel]:
    target_db = db if db is not None else get_db()
    docs = target_db.notifications.find({"user_id": user_id}).sort("created_at", -1).limit(limit)
    return [NotificationModel(**{k: v for k, v in d.items() if k != "_id"}) for d in docs]
