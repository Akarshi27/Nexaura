"""Audit event recording with mandatory secret/credential redaction."""

import uuid
from typing import Any, Dict, Optional

from pymongo.database import Database

from app.core.database import get_db
from app.core.logging import get_logger, redact_dict
from app.models.schemas import AuditEvent, utc_now_iso

logger = get_logger(__name__)


def record_audit_event(
    event_type: str,
    *,
    actor_user_id: Optional[str] = None,
    actor_role: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    outcome: str = "success",
    details: Optional[Dict[str, Any]] = None,
    db: Optional[Database] = None,
) -> AuditEvent:
    """Persist a redacted audit event to MongoDB and emit a structured log entry."""
    safe_details = redact_dict(details or {})
    event = AuditEvent(
        event_id=f"AUD-{uuid.uuid4().hex[:12].upper()}",
        event_type=event_type,
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        details=safe_details,
        timestamp=utc_now_iso(),
    )
    target_db = db if db is not None else get_db()
    target_db.audit_events.insert_one(event.model_dump())
    logger.info("Audit event recorded", extra={"extra_data": event.model_dump()})
    return event
