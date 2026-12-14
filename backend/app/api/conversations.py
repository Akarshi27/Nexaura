"""Support conversation API endpoints including private document uploads and LangGraph turns."""

import re
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile
from pydantic import BaseModel

from app.auth.security import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import (
    ChatTurnRequest,
    ConversationCreateRequest,
    ConversationDetail,
    ConversationMessage,
    ConversationSummary,
    DocumentRecord,
    DocumentScope,
    FeedbackRequest,
    IssueCategory,
    Priority,
    UserPublic,
    utc_now_iso,
)
from app.orchestration.graph import run_copilot_turn
from app.rag.store import (
    delete_document_from_gridfs,
    get_chroma_collection,
    ingest_document,
    ingest_screenshot_document,
)
from app.security.guardrails import check_rate_limit, sanitize_and_detect_secrets
from app.services.audit import record_audit_event
from app.services.feedback_and_gaps import submit_message_feedback

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


def _derive_conversation_title(message: str) -> str:
    """Generate a concise issue-based conversation title instead of generic 'New Chat'."""
    cleaned = re.sub(r"\s+", " ", message).strip()
    if len(cleaned) <= 56:
        return cleaned
    return cleaned[:53].rstrip() + "..."


def _require_owned_conversation(conversation_id: str, current_user: UserPublic) -> dict:
    db = get_db()
    conv = db.conversations.find_one({"conversation_id": conversation_id})
    if not conv:
        raise AppError(404, "CONVERSATION_NOT_FOUND", "Conversation not found.")
    if conv["owner_user_id"] != current_user.user_id:
        record_audit_event(
            "conversation.access_denied",
            actor_user_id=current_user.user_id,
            actor_role=current_user.role.value,
            resource_type="conversation",
            resource_id=conversation_id,
            outcome="denied",
        )
        raise AppError(403, "FORBIDDEN", "You cannot access another user's conversation.")
    return conv


@router.get("", response_model=List[ConversationSummary])
async def list_conversations(
    q: Optional[str] = Query(default=None),
    current_user: UserPublic = Depends(get_current_user),
) -> List[ConversationSummary]:
    """List authenticated user's conversations ordered by most recently updated."""
    db = get_db()
    query: dict = {"owner_user_id": current_user.user_id}
    if q and q.strip():
        query["title"] = {"$regex": re.escape(q.strip()), "$options": "i"}
    docs = db.conversations.find(query).sort("updated_at", -1)
    return [
        ConversationSummary(
            conversation_id=d["conversation_id"],
            owner_user_id=d["owner_user_id"],
            title=d["title"],
            category=IssueCategory(d.get("category", IssueCategory.UNKNOWN.value)),
            urgency=Priority(d["urgency"]) if d.get("urgency") else None,
            workflow_status=d.get("workflow_status", "new"),
            selected_specialist=d.get("selected_specialist"),
            ticket_id=d.get("ticket_id"),
            detected_language=d.get("detected_language"),
            detected_language_name=d.get("detected_language_name"),
            language_status=d.get("language_status"),
            language_fallback=bool(d.get("language_fallback", False)),
            created_at=d["created_at"],
            updated_at=d["updated_at"],
        )
        for d in docs
    ]


@router.post("", response_model=ConversationDetail)
async def create_conversation(
    payload: ConversationCreateRequest | None = None,
    current_user: UserPublic = Depends(get_current_user),
) -> ConversationDetail:
    """Create a new support conversation owned by the current user."""
    db = get_db()
    now = utc_now_iso()
    conv_id = f"CONV-{uuid.uuid4().hex[:12].upper()}"
    title = (payload.title.strip() if payload and payload.title else "") or "New support request"
    doc = {
        "conversation_id": conv_id,
        "owner_user_id": current_user.user_id,
        "title": title,
        "category": IssueCategory.UNKNOWN.value,
        "urgency": None,
        "workflow_status": "new",
        "selected_specialist": None,
        "ticket_id": None,
        "messages": [],
        "attached_documents": [],
        "latest_sources": [],
        "latest_diagnostics": [],
        "active_approval": None,
        "latest_verification": None,
        "created_at": now,
        "updated_at": now,
    }
    db.conversations.insert_one(doc)
    return ConversationDetail(**{k: v for k, v in doc.items() if k != "_id"})


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> ConversationDetail:
    """Fetch conversation detail including messages, sources, diagnostics, and approvals."""
    conv = _require_owned_conversation(conversation_id, current_user)
    return ConversationDetail(**{k: v for k, v in conv.items() if k != "_id"})


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> dict:
    """Delete an owned conversation along with its private attachments and approvals."""
    _require_owned_conversation(conversation_id, current_user)
    db = get_db()

    private_docs = list(
        db.documents.find(
            {
                "scope": DocumentScope.CONVERSATION.value,
                "owner_user_id": current_user.user_id,
                "conversation_id": conversation_id,
            }
        )
    )
    if private_docs:
        try:
            collection = get_chroma_collection()
            collection.delete(where={"conversation_id": conversation_id})
        except Exception:
            pass
        for d in private_docs:
            storage_path = d.get("storage_path")
            if storage_path:
                p = Path(storage_path)
                if p.exists():
                    p.unlink()
            delete_document_from_gridfs(db, d.get("gridfs_file_id"))
        db.documents.delete_many(
            {
                "scope": DocumentScope.CONVERSATION.value,
                "owner_user_id": current_user.user_id,
                "conversation_id": conversation_id,
            }
        )

    db.approvals.delete_many({"conversation_id": conversation_id, "user_id": current_user.user_id})
    db.conversations.delete_one({"conversation_id": conversation_id, "owner_user_id": current_user.user_id})

    record_audit_event(
        "conversation.deleted",
        actor_user_id=current_user.user_id,
        actor_role=current_user.role.value,
        resource_type="conversation",
        resource_id=conversation_id,
        details={"deleted_private_docs": len(private_docs)},
        db=db,
    )
    return {"deleted": True, "conversation_id": conversation_id}


@router.post("/{conversation_id}/messages", response_model=ConversationDetail)
async def send_message(
    conversation_id: str,
    payload: ChatTurnRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> ConversationDetail:
    """Submit an employee message to the LangGraph orchestrator and persist the resulting turn."""
    db = get_db()
    conv = _require_owned_conversation(conversation_id, current_user)
    settings = get_settings()
    raw_message = payload.message.strip()
    if len(raw_message) > settings.max_chat_message_chars:
        record_audit_event(
            "guardrail.message_too_long",
            actor_user_id=current_user.user_id,
            actor_role=current_user.role.value,
            resource_type="conversation",
            resource_id=conversation_id,
            outcome="blocked",
            details={"length": len(raw_message), "limit": settings.max_chat_message_chars},
            db=db,
        )
        raise AppError(
            400,
            "MESSAGE_TOO_LONG",
            f"Message exceeds maximum allowed length of {settings.max_chat_message_chars} characters.",
        )

    try:
        check_rate_limit("chat", current_user.user_id, settings.chat_rate_limit_per_minute)
    except AppError:
        record_audit_event(
            "guardrail.rate_limited",
            actor_user_id=current_user.user_id,
            actor_role=current_user.role.value,
            resource_type="conversation",
            resource_id=conversation_id,
            outcome="blocked",
            details={"limit": "chat"},
            db=db,
        )
        raise

    now = utc_now_iso()
    safe_user_content, had_secrets = sanitize_and_detect_secrets(raw_message)
    if had_secrets:
        record_audit_event(
            "guardrail.secret_redacted",
            actor_user_id=current_user.user_id,
            actor_role=current_user.role.value,
            resource_type="conversation",
            resource_id=conversation_id,
            outcome="redacted",
            db=db,
        )
    user_msg = ConversationMessage(
        message_id=f"MSG-{uuid.uuid4().hex[:10].upper()}",
        role="user",
        content=safe_user_content,
        created_at=now,
    )

    has_attachments = len(conv.get("attached_documents", [])) > 0
    prior_user_msgs = [m.get("content", "") for m in conv.get("messages", []) if m.get("role") == "user"]
    context_text = "\n".join(prior_user_msgs[-3:])
    screenshot_context = conv.get("latest_screenshot_text") or ""
    state = run_copilot_turn(
        conversation_id=conversation_id,
        user=current_user,
        message=safe_user_content,
        has_attachments=has_attachments,
        context_text=context_text,
        screenshot_context=screenshot_context,
        prior_urgency=conv.get("urgency"),
        prior_category=conv.get("category"),
        prior_language=conv.get("detected_language"),
        sensitive_detected=had_secrets,
    )

    msg_urgency = Priority(state["urgency"]) if state.get("urgency") else None
    assistant_msg = ConversationMessage(
        message_id=f"MSG-{uuid.uuid4().hex[:10].upper()}",
        role="assistant",
        content=state.get("response_text", "I reviewed your request."),
        created_at=utc_now_iso(),
        category=IssueCategory(state.get("issue_category", IssueCategory.UNKNOWN.value)),
        urgency=msg_urgency,
        selected_specialist=state.get("selected_specialist"),
        activity_trace=state.get("activity_trace", []),
        sources=state.get("retrieved_evidence", []),
        diagnostics=state.get("diagnostics", []),
        approval_request=state.get("approval_request"),
        ticket_id=state.get("ticket_id"),
        resolution_status=state.get("resolution_status"),
        escalation_reason=state.get("escalation_reason"),
        evidence_warning=state.get("evidence_warning"),
        intent=state.get("intent"),
        priority_reason=state.get("priority_reason"),
        offline_mode=bool(state.get("offline_mode", False)),
        detected_language=state.get("detected_language"),
        detected_language_name=state.get("detected_language_name"),
        language_confidence=state.get("language_confidence"),
        language_detection_source=state.get("language_detection_source"),
        language_status=state.get("language_status"),
        language_fallback=bool(state.get("language_fallback", False)),
    )

    new_title = conv["title"]
    if conv.get("title") == "New support request" or not conv.get("messages"):
        new_title = _derive_conversation_title(safe_user_content)

    update_set = {
        "title": new_title,
        "category": state.get("issue_category", conv.get("category")),
        "urgency": state.get("urgency") if state.get("urgency") is not None else conv.get("urgency"),
        "workflow_status": state.get("resolution_status", "active"),
        "selected_specialist": state.get("selected_specialist") or conv.get("selected_specialist"),
        "latest_sources": state.get("retrieved_evidence", []),
        "latest_diagnostics": state.get("diagnostics", []),
        "active_approval": state.get("approval_request"),
        "detected_language": state.get("detected_language") or conv.get("detected_language"),
        "detected_language_name": state.get("detected_language_name") or conv.get("detected_language_name"),
        "language_status": state.get("language_status") or conv.get("language_status"),
        "language_fallback": bool(state.get("language_fallback", False)),
        "updated_at": utc_now_iso(),
    }
    if state.get("ticket_id"):
        update_set["ticket_id"] = state["ticket_id"]

    db.conversations.update_one(
        {"conversation_id": conversation_id},
        {
            "$set": update_set,
            "$push": {"messages": {"$each": [user_msg.model_dump(), assistant_msg.model_dump()]}},
        },
    )
    updated = db.conversations.find_one({"conversation_id": conversation_id})
    return ConversationDetail(**{k: v for k, v in updated.items() if k != "_id"})


@router.post("/{conversation_id}/documents", response_model=DocumentRecord)
async def upload_conversation_document(
    conversation_id: str,
    file: UploadFile = File(...),
    current_user: UserPublic = Depends(get_current_user),
) -> DocumentRecord:
    """Attach a private PDF/DOCX/TXT/MD document or PNG/JPG error screenshot scoped strictly to this owner and conversation."""
    db = get_db()
    _require_owned_conversation(conversation_id, current_user)
    content = await file.read()
    filename = file.filename or "attachment.txt"
    ext = Path(filename).suffix.lower()

    extra_conv_set: dict = {"updated_at": utc_now_iso()}
    if ext in {".png", ".jpg", ".jpeg"}:
        record, safe_text, _ = ingest_screenshot_document(
            filename=filename,
            content=content,
            content_type=file.content_type or "image/png",
            owner_user_id=current_user.user_id,
            conversation_id=conversation_id,
            db=db,
        )
        extra_conv_set["latest_screenshot_text"] = safe_text
    else:
        record = ingest_document(
            filename=filename,
            content=content,
            content_type=file.content_type or "text/plain",
            scope=DocumentScope.CONVERSATION,
            owner_user_id=current_user.user_id,
            conversation_id=conversation_id,
            category="employee_attachment",
            db=db,
        )
    attachment_summary = {
        "document_id": record.document_id,
        "title": record.title,
        "filename": record.filename,
        "size_bytes": record.size_bytes,
        "chunk_count": record.chunk_count,
        "scope": record.scope.value,
        "category": record.category,
        "ingestion_status": record.ingestion_status,
        "created_at": record.created_at,
    }
    db.conversations.update_one(
        {"conversation_id": conversation_id},
        {
            "$push": {"attached_documents": attachment_summary},
            "$set": extra_conv_set,
        },
    )
    return record


@router.post("/{conversation_id}/messages/{message_id}/feedback")
async def rate_assistant_message(
    conversation_id: str,
    message_id: str,
    payload: FeedbackRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> dict:
    """Submit thumbs up/down feedback with optional comment on an assistant message."""
    return submit_message_feedback(
        conversation_id=conversation_id,
        message_id=message_id,
        payload=payload,
        current_user=current_user,
    )


@router.get("/{conversation_id}/documents", response_model=List[DocumentRecord])
async def list_conversation_documents(
    conversation_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> List[DocumentRecord]:
    """List private documents uploaded inside this conversation (owner only)."""
    _require_owned_conversation(conversation_id, current_user)
    db = get_db()
    docs = db.documents.find(
        {
            "scope": DocumentScope.CONVERSATION.value,
            "owner_user_id": current_user.user_id,
            "conversation_id": conversation_id,
        }
    ).sort("created_at", -1)
    return [
        DocumentRecord(**{k: v for k, v in d.items() if k not in {"_id", "storage_path"}})
        for d in docs
    ]


class ConfirmResolvedRequest(BaseModel):
    resolved: bool
    note: Optional[str] = None


@router.post("/{conversation_id}/confirm-resolved", response_model=ConversationDetail)
async def confirm_conversation_resolved(
    conversation_id: str,
    payload: ConfirmResolvedRequest,
    current_user: UserPublic = Depends(get_current_user),
) -> ConversationDetail:
    """Allow the employee to confirm resolution or request escalation if still broken."""
    db = get_db()
    _require_owned_conversation(conversation_id, current_user)
    status_val = "resolved" if payload.resolved else "escalated"
    msg_text = (
        "Thank you for confirming. This support session is marked resolved."
        if payload.resolved
        else "Understood. Let me know what is still failing or ask for human support to open/update a ticket."
    )
    msg = ConversationMessage(
        message_id=f"MSG-{uuid.uuid4().hex[:10].upper()}",
        role="assistant",
        content=msg_text,
        resolution_status=status_val,
    )
    db.conversations.update_one(
        {"conversation_id": conversation_id},
        {
            "$set": {"workflow_status": status_val, "updated_at": utc_now_iso()},
            "$push": {"messages": msg.model_dump()},
        },
    )
    updated = db.conversations.find_one({"conversation_id": conversation_id})
    return ConversationDetail(**{k: v for k, v in updated.items() if k != "_id"})
