"""Answer feedback, grouped knowledge gaps (with secret redaction), and admin ticket analytics."""

import re
import uuid
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from pymongo.database import Database

from app.core.database import get_db
from app.core.errors import AppError
from app.core.logging import redact_text
from app.models.schemas import FeedbackRequest, KnowledgeGapEntry, UserPublic, utc_now_iso
from app.rag.bm25 import tokenize_keywords
from app.services.audit import record_audit_event


def _compute_group_key(text: str) -> str:
    tokens = sorted(set(tokenize_keywords(redact_text(text))))[:4]
    return "_".join(tokens) if tokens else "general_unmatched"


def record_knowledge_gap(
    *,
    query_text: str,
    reason: str,
    comment: Optional[str] = None,
    db: Optional[Database] = None,
) -> None:
    """Record a knowledge gap with secrets redacted and zero private upload content."""
    target_db = db if db is not None else get_db()
    safe_query = redact_text(query_text or "").strip()[:300]
    if not safe_query:
        return
    safe_comment = redact_text(comment.strip())[:300] if comment and comment.strip() else None
    group_key = _compute_group_key(safe_query)
    doc = {
        "gap_id": f"GAP-{uuid.uuid4().hex[:10].upper()}",
        "group_key": group_key,
        "query": safe_query,
        "reason": reason,
        "comment": safe_comment,
        "created_at": utc_now_iso(),
    }
    target_db.knowledge_gaps.insert_one(doc)


def submit_message_feedback(
    *,
    conversation_id: str,
    message_id: str,
    payload: FeedbackRequest,
    current_user: UserPublic,
    db: Optional[Database] = None,
) -> dict:
    """Persist thumbs up/down feedback on an assistant message and log thumbs-down as a knowledge gap."""
    target_db = db if db is not None else get_db()
    conv = target_db.conversations.find_one({"conversation_id": conversation_id})
    if not conv:
        raise AppError(404, "CONVERSATION_NOT_FOUND", "Conversation not found.")
    if conv["owner_user_id"] != current_user.user_id:
        raise AppError(403, "FORBIDDEN", "You can only rate answers in your own conversations.")

    messages = conv.get("messages", [])
    target_idx = None
    preceding_user_query = ""
    for i, m in enumerate(messages):
        if m.get("role") == "user":
            preceding_user_query = m.get("content", "")
        if m.get("message_id") == message_id:
            if m.get("role") != "assistant":
                raise AppError(400, "INVALID_FEEDBACK_TARGET", "Feedback can only be submitted on assistant answers.")
            target_idx = i
            break

    if target_idx is None:
        raise AppError(404, "MESSAGE_NOT_FOUND", "Assistant message not found.")

    safe_comment = redact_text(payload.comment.strip()) if payload.comment and payload.comment.strip() else None
    now = utc_now_iso()

    target_db.conversations.update_one(
        {"conversation_id": conversation_id},
        {
            "$set": {
                f"messages.{target_idx}.feedback_rating": payload.rating,
                f"messages.{target_idx}.feedback_comment": safe_comment,
                "updated_at": now,
            }
        },
    )
    target_db.answer_feedback.insert_one(
        {
            "feedback_id": f"FDB-{uuid.uuid4().hex[:10].upper()}",
            "conversation_id": conversation_id,
            "message_id": message_id,
            "user_id": current_user.user_id,
            "rating": payload.rating,
            "comment": safe_comment,
            "query": redact_text(preceding_user_query)[:300],
            "created_at": now,
        }
    )

    if payload.rating == "down":
        record_knowledge_gap(
            query_text=preceding_user_query or messages[target_idx].get("content", "")[:200],
            reason="thumbs_down",
            comment=safe_comment,
            db=target_db,
        )

    record_audit_event(
        "feedback.submitted",
        actor_user_id=current_user.user_id,
        actor_role=current_user.role.value,
        resource_type="message",
        resource_id=message_id,
        details={"rating": payload.rating, "has_comment": bool(safe_comment)},
        db=target_db,
    )
    return {"message_id": message_id, "rating": payload.rating, "comment": safe_comment}


def list_grouped_knowledge_gaps(db: Optional[Database] = None) -> List[KnowledgeGapEntry]:
    """Group similar thumbs-down answers and no-guidance queries for admins."""
    target_db = db if db is not None else get_db()
    grouped: Dict[str, Dict[str, Any]] = {}
    for doc in target_db.knowledge_gaps.find({}).sort("created_at", -1):
        key = doc.get("group_key", "general_unmatched")
        entry = grouped.get(key)
        if not entry:
            entry = {
                "gap_id": doc["gap_id"],
                "group_key": key,
                "topic": doc.get("query", "")[:100],
                "reason": doc.get("reason", "no_approved_guidance"),
                "count": 0,
                "sample_queries": [],
                "comments": [],
                "latest_at": doc.get("created_at", utc_now_iso()),
            }
            grouped[key] = entry
        entry["count"] += 1
        q = doc.get("query", "")
        if q and q not in entry["sample_queries"] and len(entry["sample_queries"]) < 5:
            entry["sample_queries"].append(q)
        c = doc.get("comment")
        if c and c not in entry["comments"] and len(entry["comments"]) < 5:
            entry["comments"].append(c)

    results = [KnowledgeGapEntry(**v) for v in grouped.values()]
    results.sort(key=lambda r: (r.count, r.latest_at), reverse=True)
    return results


def compute_admin_analytics(
    *,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Optional[Database] = None,
) -> Dict[str, Any]:
    """Compute real ticket volume, priority/category/status counts, avg resolution time, and SLA breaches."""
    target_db = db if db is not None else get_db()
    query: Dict[str, Any] = {}
    date_filter: Dict[str, str] = {}
    if start_date and re.match(r"^\d{4}-\d{2}-\d{2}", start_date.strip()):
        date_filter["$gte"] = f"{start_date.strip()[:10]}T00:00:00"
    if end_date and re.match(r"^\d{4}-\d{2}-\d{2}", end_date.strip()):
        date_filter["$lte"] = f"{end_date.strip()[:10]}T23:59:59.999999+99:99"
    if date_filter:
        query["created_at"] = date_filter

    tickets = list(target_db.tickets.find(query).sort("created_at", 1))
    volume_by_day: Dict[str, int] = defaultdict(int)
    by_priority: Dict[str, int] = {"P1": 0, "P2": 0, "P3": 0, "P4": 0}
    by_category: Dict[str, int] = defaultdict(int)
    by_status: Dict[str, int] = defaultdict(int)
    resolution_hours: List[float] = []
    sla_breaches = 0

    for t in tickets:
        created = str(t.get("created_at", ""))
        day = created[:10] if len(created) >= 10 else "unknown"
        volume_by_day[day] += 1

        pri = t.get("priority", "P3")
        by_priority[pri] = by_priority.get(pri, 0) + 1
        by_category[t.get("category", "unknown")] += 1
        by_status[t.get("status", "Open")] += 1

        if t.get("is_overdue"):
            sla_breaches += 1

        if t.get("status") in {"Resolved", "Closed"}:
            res_ts = t.get("resolved_at") or t.get("updated_at")
            if res_ts and created:
                try:
                    c_dt = datetime.fromisoformat(created)
                    r_dt = datetime.fromisoformat(str(res_ts))
                    diff_h = max(0.0, (r_dt - c_dt).total_seconds() / 3600.0)
                    resolution_hours.append(diff_h)
                except ValueError:
                    pass

    avg_res = round(sum(resolution_hours) / len(resolution_hours), 2) if resolution_hours else None

    return {
        "total_tickets": len(tickets),
        "volume_over_time": [{"date": d, "count": volume_by_day[d]} for d in sorted(volume_by_day.keys())],
        "by_priority": by_priority,
        "by_category": dict(sorted(by_category.items())),
        "by_status": dict(sorted(by_status.items())),
        "avg_resolution_hours": avg_res,
        "sla_breaches": sla_breaches,
    }
