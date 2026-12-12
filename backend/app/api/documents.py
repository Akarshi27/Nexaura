"""Knowledge management (admin) and authorized document download endpoints."""

from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse, Response

from app.auth.security import get_current_user, require_roles
from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import DocumentRecord, DocumentScope, Role, SourceReference, UserPublic
from app.rag.store import (
    delete_shared_document,
    ingest_document,
    read_document_bytes_from_gridfs,
    retrieve_relevant_chunks,
)
from app.services.audit import record_audit_event

router = APIRouter(prefix="/api", tags=["knowledge"])


@router.get("/knowledge/shared", response_model=List[DocumentRecord])
async def list_shared_knowledge(
    _: UserPublic = Depends(get_current_user),
) -> List[DocumentRecord]:
    """List administrator-managed shared knowledge documents."""
    db = get_db()
    docs = db.documents.find({"scope": DocumentScope.SHARED.value}).sort("created_at", -1)
    return [
        DocumentRecord(**{k: v for k, v in d.items() if k not in {"_id", "storage_path"}})
        for d in docs
    ]


@router.post("/knowledge/shared", response_model=DocumentRecord)
async def upload_shared_knowledge(
    file: UploadFile = File(...),
    category: str = Form(default="general"),
    current_admin: UserPublic = Depends(require_roles(Role.ADMIN)),
) -> DocumentRecord:
    """Upload and index an approved shared knowledge document (admin only)."""
    content = await file.read()
    return ingest_document(
        filename=file.filename or "knowledge.txt",
        content=content,
        content_type=file.content_type or "text/plain",
        scope=DocumentScope.SHARED,
        owner_user_id=current_admin.user_id,
        category=category,
    )


@router.delete("/knowledge/shared/{document_id}")
async def remove_shared_knowledge(
    document_id: str,
    current_admin: UserPublic = Depends(require_roles(Role.ADMIN)),
) -> dict:
    """Delete a shared knowledge document (admin only)."""
    delete_shared_document(document_id, actor_user_id=current_admin.user_id)
    return {"deleted": True, "document_id": document_id}


@router.get("/knowledge/search", response_model=List[SourceReference])
async def search_knowledge(
    q: str,
    conversation_id: str | None = None,
    current_user: UserPublic = Depends(get_current_user),
) -> List[SourceReference]:
    """Retrieve relevant knowledge chunks authorized for the current user and optional conversation."""
    if conversation_id:
        db = get_db()
        conv = db.conversations.find_one({"conversation_id": conversation_id})
        if not conv or conv["owner_user_id"] != current_user.user_id:
            record_audit_event(
                "rag.search_denied",
                actor_user_id=current_user.user_id,
                actor_role=current_user.role.value,
                resource_type="conversation",
                resource_id=conversation_id,
                outcome="denied",
            )
            raise AppError(403, "FORBIDDEN", "You cannot search documents in another user's conversation.")

    return retrieve_relevant_chunks(
        query=q,
        user_id=current_user.user_id,
        conversation_id=conversation_id,
    )


@router.get("/documents/{document_id}/download")
async def download_document(
    document_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> Response:
    """Download a document only if shared or owned by the authenticated employee."""
    db = get_db()
    doc = db.documents.find_one({"document_id": document_id})
    if not doc:
        raise AppError(404, "DOCUMENT_NOT_FOUND", "Document not found.")

    if doc["scope"] == DocumentScope.CONVERSATION.value:
        if doc["owner_user_id"] != current_user.user_id:
            record_audit_event(
                "rag.download_denied",
                actor_user_id=current_user.user_id,
                actor_role=current_user.role.value,
                resource_type="document",
                resource_id=document_id,
                outcome="denied",
            )
            raise AppError(403, "FORBIDDEN", "You are not authorized to access this private document.")

    storage_path = Path(doc.get("storage_path", ""))
    media_type = doc.get("content_type", "application/octet-stream")
    if storage_path.exists():
        return FileResponse(
            path=str(storage_path),
            filename=doc["filename"],
            media_type=media_type,
        )

    raw_bytes = read_document_bytes_from_gridfs(db, doc.get("gridfs_file_id"))
    if raw_bytes is None:
        raise AppError(404, "FILE_MISSING", "Stored document file is no longer available.")

    try:
        if str(storage_path):
            storage_path.parent.mkdir(parents=True, exist_ok=True)
            storage_path.write_bytes(raw_bytes)
    except OSError:
        pass

    return Response(
        content=raw_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{doc["filename"]}"'},
    )
