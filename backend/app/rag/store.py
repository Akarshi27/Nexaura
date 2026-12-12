"""ChromaDB vector store, access-filtered retrieval, GridFS backup, and knowledge seeding."""

import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import chromadb
import gridfs
from bson import ObjectId
from chromadb.config import Settings as ChromaSettings
from pymongo.database import Database

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.logging import get_logger
from app.models.schemas import DocumentRecord, DocumentScope, SourceReference, utc_now_iso
from app.rag.embeddings import NexauraEmbeddingFunction
from app.rag.parser import extract_and_chunk, sanitize_filename
from app.services.audit import record_audit_event

logger = get_logger(__name__)

_chroma_client: Optional[chromadb.ClientAPI] = None
_chroma_override_path: Optional[Path] = None

PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"override\s+(system|security|policy)", re.IGNORECASE),
    re.compile(r"execute\s+without\s+approval", re.IGNORECASE),
    re.compile(r"reveal\s+(system\s+prompt|secrets|passwords|tokens)", re.IGNORECASE),
]


def set_chroma_path_override(path: Optional[Path]) -> None:
    """Reset Chroma client to use an isolated directory (for tests)."""
    global _chroma_client, _chroma_override_path
    _chroma_override_path = path
    _chroma_client = None


def get_chroma_collection():
    """Return persistent ChromaDB collection for NEXAURA knowledge chunks."""
    global _chroma_client
    settings = get_settings()
    target_dir = _chroma_override_path or settings.resolved_chroma_path
    target_dir.mkdir(parents=True, exist_ok=True)
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(
            path=str(target_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _chroma_client.get_or_create_collection(
        name="nexaura_knowledge",
        embedding_function=NexauraEmbeddingFunction(),
        metadata={"hnsw:space": "cosine"},
    )


def get_chroma_health() -> tuple[str, int]:
    """Return ('ready', chunk_count) when ChromaDB is accessible, else ('unavailable', 0)."""
    try:
        count = get_chroma_collection().count()
        return ("ready", count)
    except Exception as exc:
        logger.warning("ChromaDB health check failed", extra={"extra_data": {"error": str(exc)}})
        return ("unavailable", 0)


def _save_to_gridfs(
    db: Database,
    doc_id: str,
    filename: str,
    content: bytes,
    content_type: str,
) -> Optional[str]:
    """Store raw document bytes in MongoDB GridFS for ephemeral-disk resilience."""
    try:
        bucket = gridfs.GridFSBucket(db)
        file_id = bucket.upload_from_stream(
            f"{doc_id}_{filename}",
            content,
            metadata={"document_id": doc_id, "filename": filename, "content_type": content_type},
        )
        return str(file_id)
    except Exception as exc:
        logger.warning("GridFS backup failed", extra={"extra_data": {"document_id": doc_id, "error": str(exc)}})
        return None


def read_document_bytes_from_gridfs(db: Database, gridfs_file_id: Optional[str]) -> Optional[bytes]:
    """Retrieve raw document bytes from MongoDB GridFS when local disk copy is absent."""
    if not gridfs_file_id:
        return None
    try:
        bucket = gridfs.GridFSBucket(db)
        stream = bucket.open_download_stream(ObjectId(gridfs_file_id))
        return stream.read()
    except Exception as exc:
        logger.warning(
            "GridFS read failed",
            extra={"extra_data": {"gridfs_file_id": gridfs_file_id, "error": str(exc)}},
        )
        return None


def delete_document_from_gridfs(db: Database, gridfs_file_id: Optional[str]) -> None:
    """Delete backed-up document bytes from MongoDB GridFS."""
    if not gridfs_file_id:
        return
    try:
        bucket = gridfs.GridFSBucket(db)
        bucket.delete(ObjectId(gridfs_file_id))
    except Exception as exc:
        logger.warning(
            "GridFS delete failed",
            extra={"extra_data": {"gridfs_file_id": gridfs_file_id, "error": str(exc)}},
        )


def _index_chunks_to_chroma(
    *,
    collection: Any,
    doc_id: str,
    filename: str,
    scope: DocumentScope,
    owner_user_id: str,
    conversation_id: Optional[str],
    category: str,
    chunks: list,
) -> None:
    """Upsert extracted chunks and access-filter metadata into ChromaDB."""
    ids: List[str] = []
    documents: List[str] = []
    metadatas: List[Dict[str, Any]] = []

    for chunk in chunks:
        ids.append(f"{doc_id}:{chunk.chunk_index}")
        documents.append(chunk.text)
        metadatas.append(
            {
                "document_id": doc_id,
                "filename": filename,
                "scope": scope.value,
                "owner_user_id": owner_user_id,
                "conversation_id": conversation_id or "",
                "category": category,
                "section": chunk.section or "General",
                "page_number": chunk.page_number if chunk.page_number is not None else -1,
                "chunk_index": chunk.chunk_index,
            }
        )

    if ids:
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)


def sanitize_untrusted_excerpt(text: str) -> str:
    """Neutralize prompt-injection directives embedded inside retrieved documents."""
    sanitized = text
    for pat in PROMPT_INJECTION_PATTERNS:
        sanitized = pat.sub("[FILTERED_UNTRUSTED_DIRECTIVE]", sanitized)
    return sanitized


def ingest_document(
    *,
    filename: str,
    content: bytes,
    content_type: str,
    scope: DocumentScope,
    owner_user_id: str,
    conversation_id: Optional[str] = None,
    category: str = "general",
    db: Optional[Database] = None,
) -> DocumentRecord:
    """Validate, extract, chunk, embed, and store a knowledge or private conversation document."""
    if scope == DocumentScope.CONVERSATION and not conversation_id:
        raise AppError(400, "MISSING_CONVERSATION_ID", "Conversation uploads require a conversation_id.")

    safe_name = sanitize_filename(filename)
    chunks = extract_and_chunk(safe_name, content)
    doc_id = f"DOC-{uuid.uuid4().hex[:12].upper()}"

    settings = get_settings()
    storage_dir = settings.resolved_upload_path / scope.value
    storage_dir.mkdir(parents=True, exist_ok=True)
    stored_path = storage_dir / f"{doc_id}_{safe_name}"
    stored_path.write_bytes(content)

    collection = get_chroma_collection()
    _index_chunks_to_chroma(
        collection=collection,
        doc_id=doc_id,
        filename=safe_name,
        scope=scope,
        owner_user_id=owner_user_id,
        conversation_id=conversation_id,
        category=category,
        chunks=chunks,
    )

    record = DocumentRecord(
        document_id=doc_id,
        filename=safe_name,
        content_type=content_type or "application/octet-stream",
        size_bytes=len(content),
        scope=scope,
        owner_user_id=owner_user_id,
        conversation_id=conversation_id,
        category=category,
        chunk_count=len(chunks),
        ingestion_status="indexed",
        created_at=utc_now_iso(),
    )
    target_db = db if db is not None else get_db()
    gridfs_file_id = (
        _save_to_gridfs(target_db, doc_id, safe_name, content, record.content_type)
        if settings.enable_gridfs_backup
        else None
    )
    doc_payload = {**record.model_dump(), "storage_path": str(stored_path)}
    if gridfs_file_id:
        doc_payload["gridfs_file_id"] = gridfs_file_id
    target_db.documents.insert_one(doc_payload)

    record_audit_event(
        "rag.upload",
        actor_user_id=owner_user_id,
        resource_type="document",
        resource_id=doc_id,
        details={
            "filename": safe_name,
            "scope": scope.value,
            "conversation_id": conversation_id,
            "chunk_count": len(chunks),
        },
        db=target_db,
    )
    return record


def delete_shared_document(document_id: str, actor_user_id: str, db: Optional[Database] = None) -> None:
    """Remove a shared knowledge document from ChromaDB, disk, and MongoDB."""
    target_db = db if db is not None else get_db()
    doc = target_db.documents.find_one({"document_id": document_id, "scope": DocumentScope.SHARED.value})
    if not doc:
        raise AppError(404, "DOCUMENT_NOT_FOUND", "Shared knowledge document not found.")

    collection = get_chroma_collection()
    collection.delete(where={"document_id": document_id})
    storage_path = doc.get("storage_path")
    if storage_path:
        path = Path(storage_path)
        if path.exists():
            path.unlink()
    delete_document_from_gridfs(target_db, doc.get("gridfs_file_id"))
    target_db.documents.delete_one({"document_id": document_id})
    record_audit_event(
        "rag.delete_shared",
        actor_user_id=actor_user_id,
        resource_type="document",
        resource_id=document_id,
        details={"filename": doc.get("filename")},
        db=target_db,
    )


def retrieve_relevant_chunks(
    *,
    query: str,
    user_id: str,
    conversation_id: Optional[str] = None,
    top_k: Optional[int] = None,
    min_score: float = 0.12,
) -> List[SourceReference]:
    """Retrieve chunks strictly filtered by shared scope or owner+conversation private scope."""
    settings = get_settings()
    k = top_k or settings.rag_top_k
    collection = get_chroma_collection()
    total_count = collection.count()
    if total_count == 0:
        return []

    if conversation_id:
        where_filter: Dict[str, Any] = {
            "$or": [
                {"scope": DocumentScope.SHARED.value},
                {
                    "$and": [
                        {"scope": DocumentScope.CONVERSATION.value},
                        {"owner_user_id": user_id},
                        {"conversation_id": conversation_id},
                    ]
                },
            ]
        }
    else:
        where_filter = {"scope": DocumentScope.SHARED.value}

    n_results = min(k, total_count)
    try:
        res = collection.query(
            query_texts=[query],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as exc:
        logger.warning("Chroma retrieval failed", extra={"extra_data": {"error": str(exc)}})
        return []

    docs_list = (res.get("documents") or [[]])[0]
    metas_list = (res.get("metadatas") or [[]])[0]
    dists_list = (res.get("distances") or [[]])[0]

    results: List[SourceReference] = []
    for text, meta, dist in zip(docs_list, metas_list, dists_list):
        # Defense-in-depth backend ownership verification
        scope_val = meta.get("scope")
        if scope_val == DocumentScope.CONVERSATION.value:
            if meta.get("owner_user_id") != user_id or meta.get("conversation_id") != (conversation_id or ""):
                continue
        elif scope_val != DocumentScope.SHARED.value:
            continue

        # Chroma cosine distance in [0, 2]; convert to similarity score in [-1, 1]
        score = round(1.0 - float(dist), 4)
        # Always include conversation-attached docs if slightly lower score, otherwise require min_score
        effective_threshold = 0.04 if scope_val == DocumentScope.CONVERSATION.value else min_score
        if score < effective_threshold:
            continue

        page_num = meta.get("page_number")
        results.append(
            SourceReference(
                document_id=str(meta.get("document_id", "")),
                filename=str(meta.get("filename", "unknown")),
                section=meta.get("section"),
                page_number=page_num if isinstance(page_num, int) and page_num > 0 else None,
                scope=DocumentScope(scope_val),
                excerpt=sanitize_untrusted_excerpt(str(text))[:500],
                score=score,
            )
        )

    # Prioritize private conversation attachments slightly if scores are close
    results.sort(key=lambda r: (r.score + (0.08 if r.scope == DocumentScope.CONVERSATION else 0.0)), reverse=True)
    return results[:k]


def _chroma_has_document(collection: Any, document_id: str) -> bool:
    try:
        res = collection.get(where={"document_id": document_id}, limit=1, include=[])
        return bool(res and res.get("ids"))
    except Exception:
        return False


def reconcile_chroma_from_storage(db: Optional[Database] = None) -> int:
    """Re-index any MongoDB document records missing from ChromaDB (handles ephemeral disk restarts)."""
    target_db = db if db is not None else get_db()
    collection = get_chroma_collection()
    reconciled = 0

    for doc in target_db.documents.find({}):
        doc_id = doc.get("document_id")
        if not doc_id or _chroma_has_document(collection, doc_id):
            continue

        raw_bytes: Optional[bytes] = None
        storage_path = doc.get("storage_path")
        if storage_path:
            path = Path(storage_path)
            if path.exists():
                raw_bytes = path.read_bytes()

        if raw_bytes is None:
            raw_bytes = read_document_bytes_from_gridfs(target_db, doc.get("gridfs_file_id"))
            if raw_bytes is not None and storage_path:
                try:
                    path = Path(storage_path)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(raw_bytes)
                except OSError:
                    pass

        if raw_bytes is None:
            continue

        try:
            chunks = extract_and_chunk(doc["filename"], raw_bytes)
            _index_chunks_to_chroma(
                collection=collection,
                doc_id=doc_id,
                filename=doc["filename"],
                scope=DocumentScope(doc["scope"]),
                owner_user_id=doc["owner_user_id"],
                conversation_id=doc.get("conversation_id"),
                category=doc.get("category", "general"),
                chunks=chunks,
            )
            reconciled += 1
        except Exception as exc:
            logger.warning(
                "Failed to reconcile document into ChromaDB",
                extra={"extra_data": {"document_id": doc_id, "error": str(exc)}},
            )
    return reconciled


def seed_sample_knowledge_base(db: Optional[Database] = None) -> int:
    """Ingest synthetic demo knowledge base documents into shared scope idempotently."""
    target_db = db if db is not None else get_db()
    settings = get_settings()
    kb_dir = settings.sample_kb_path
    if not kb_dir.exists():
        return 0

    category_map = {
        "VPN_Troubleshooting_Runbook.md": "network",
        "Device_and_Peripheral_Guide.md": "hardware",
        "Software_Installation_Policy.md": "software",
        "IT_Support_Quick_Guide.md": "knowledge_general",
    }

    collection = get_chroma_collection()
    seeded = 0
    for file_path in sorted(kb_dir.glob("*.md")):
        if file_path.name.lower() == "readme.md":
            continue
        existing = target_db.documents.find_one(
            {"filename": file_path.name, "scope": DocumentScope.SHARED.value}
        )
        if existing:
            doc_id = existing["document_id"]
            storage_path = Path(existing.get("storage_path", "")) if existing.get("storage_path") else None
            content = file_path.read_bytes()
            if storage_path and not storage_path.exists():
                storage_path.parent.mkdir(parents=True, exist_ok=True)
                storage_path.write_bytes(content)
            if not _chroma_has_document(collection, doc_id):
                chunks = extract_and_chunk(file_path.name, content)
                _index_chunks_to_chroma(
                    collection=collection,
                    doc_id=doc_id,
                    filename=file_path.name,
                    scope=DocumentScope.SHARED,
                    owner_user_id=existing.get("owner_user_id", "usr-adm-sam"),
                    conversation_id=None,
                    category=existing.get("category", category_map.get(file_path.name, "general")),
                    chunks=chunks,
                )
                seeded += 1
            continue
        ingest_document(
            filename=file_path.name,
            content=file_path.read_bytes(),
            content_type="text/markdown",
            scope=DocumentScope.SHARED,
            owner_user_id="usr-adm-sam",
            category=category_map.get(file_path.name, "general"),
            db=target_db,
        )
        seeded += 1
    return seeded
