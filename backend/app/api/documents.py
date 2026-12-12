"""Knowledge management (admin/super_admin) and authorized document download endpoints."""

from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from app.auth.security import get_current_user, require_roles
from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import DocumentRecord, DocumentScope, Role, SourceReference, UserPublic
from app.rag.store import (
    delete_shared_document,
    get_shared_document_content,
    ingest_document,
    read_document_bytes_from_gridfs,
    retrieve_relevant_chunks,
    update_shared_document,
)
from app.services.audit import record_audit_event

router = APIRouter(prefix="/api", tags=["knowledge"])


class SharedKnowledgeContentUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    content: Optional[str] = None


@router.get("/knowledge/shared", response_model=List[DocumentRecord])
async def list_shared_knowledge(
    _: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> List[DocumentRecord]:
    """List administrator-managed shared knowledge documents (admin/super_admin only)."""
    db = get_db()
    docs = db.documents.find({"scope": DocumentScope.SHARED.value}).sort("created_at", -1)
    return [
        DocumentRecord(**{k: v for k, v in d.items() if k not in {"_id", "storage_path", "content_hash", "gridfs_file_id"}})
        for d in docs
    ]


@router.post("/knowledge/shared", response_model=DocumentRecord)
async def upload_shared_knowledge(
    file: UploadFile = File(...),
    category: str = Form(default="general"),
    current_admin: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> DocumentRecord:
    """Upload and index an approved shared knowledge document (admin/super_admin only)."""
    content = await file.read()
    return ingest_document(
        filename=file.filename or "knowledge.txt",
        content=content,
        content_type=file.content_type or "text/plain",
        scope=DocumentScope.SHARED,
        owner_user_id=current_admin.user_id,
        category=category,
    )


@router.get("/knowledge/shared/{document_id}/content")
async def read_shared_knowledge_content(
    document_id: str,
    _: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> dict:
    """Read editable content of a shared knowledge document (admin/super_admin only)."""
    return get_shared_document_content(document_id)


@router.put("/knowledge/shared/{document_id}", response_model=DocumentRecord)
async def edit_shared_knowledge(
    document_id: str,
    file: UploadFile | None = File(default=None),
    content: Optional[str] = Form(default=None),
    category: Optional[str] = Form(default=None),
    title: Optional[str] = Form(default=None),
    current_admin: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> DocumentRecord:
    """Update a shared knowledge document's text/file/metadata and re-index (admin/super_admin only)."""
    new_bytes: Optional[bytes] = None
    new_filename: Optional[str] = None
    new_content_type: Optional[str] = None
    if file is not None:
        new_bytes = await file.read()
        new_filename = file.filename
        new_content_type = file.content_type
    elif content is not None:
        new_bytes = content.encode("utf-8")

    return update_shared_document(
        document_id,
        actor_user_id=current_admin.user_id,
        new_bytes=new_bytes,
        new_filename=new_filename,
        new_content_type=new_content_type,
        category=category,
        title=title,
    )


@router.delete("/knowledge/shared/{document_id}")
async def remove_shared_knowledge(
    document_id: str,
    current_admin: UserPublic = Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN)),
) -> dict:
    """Delete a shared knowledge document (admin/super_admin only)."""
    delete_shared_document(document_id, actor_user_id=current_admin.user_id)
    return {"deleted": True, "document_id": document_id}


@router.get("/knowledge/search", response_model=List[SourceReference])
async def search_knowledge(
    q: str,
    conversation_id: str | None = None,
    current_user: UserPublic = Depends(get_current_user),
) -> List[SourceReference]:
    """Search shared knowledge (admin/super_admin only) or owned private conversation uploads."""
    if current_user.role not in {Role.ADMIN, Role.SUPER_ADMIN} and not conversation_id:
        record_audit_event(
            "rag.search_denied",
            actor_user_id=current_user.user_id,
            actor_role=current_user.role.value,
            resource_type="knowledge_shared",
            outcome="denied",
        )
        raise AppError(403, "FORBIDDEN", "Only administrators can search the shared knowledge base directly.")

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

    hits = retrieve_relevant_chunks(
        query=q,
        user_id=current_user.user_id,
        conversation_id=conversation_id,
    )
    if current_user.role not in {Role.ADMIN, Role.SUPER_ADMIN}:
        hits = [h for h in hits if h.scope == DocumentScope.CONVERSATION]
    return hits


@router.get("/documents/{document_id}/download")
async def download_document(
    document_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> Response:
    """Download a document only if admin/super_admin (shared) or owned by the user (conversation)."""
    db = get_db()
    doc = db.documents.find_one({"document_id": document_id})
    if not doc:
        raise AppError(404, "DOCUMENT_NOT_FOUND", "Document not found.")

    if doc["scope"] == DocumentScope.SHARED.value:
        if current_user.role not in {Role.ADMIN, Role.SUPER_ADMIN}:
            record_audit_event(
                "rag.download_denied",
                actor_user_id=current_user.user_id,
                actor_role=current_user.role.value,
                resource_type="document",
                resource_id=document_id,
                outcome="denied",
            )
            raise AppError(403, "FORBIDDEN", "Only administrators can download shared knowledge documents.")
    elif doc["scope"] == DocumentScope.CONVERSATION.value:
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
