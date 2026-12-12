"""MongoDB client management and collection index initialization."""

from typing import Optional

import certifi
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_client: Optional[MongoClient] = None
_client_uri: Optional[str] = None
_override_db_name: Optional[str] = None


def set_database_override(db_name: Optional[str]) -> None:
    """Override database name (used by isolated integration tests)."""
    global _override_db_name
    _override_db_name = db_name


def reset_mongo_client() -> None:
    """Close and clear the cached MongoClient (used on config changes or tests)."""
    global _client, _client_uri
    if _client is not None:
        try:
            _client.close()
        except Exception:
            pass
    _client = None
    _client_uri = None


def get_mongo_client() -> MongoClient:
    """Return singleton MongoClient configured for local MongoDB or MongoDB Atlas."""
    global _client, _client_uri
    settings = get_settings()
    uri = settings.mongodb_uri.strip()
    if _client is None or _client_uri != uri:
        reset_mongo_client()
        kwargs: dict = {
            "serverSelectionTimeoutMS": 5000,
            "connectTimeoutMS": 5000,
            "socketTimeoutMS": 15000,
            "retryWrites": True,
        }
        lowered = uri.lower()
        if lowered.startswith("mongodb+srv://") or "tls=true" in lowered or "ssl=true" in lowered:
            kwargs["tlsCAFile"] = certifi.where()
        _client = MongoClient(uri, **kwargs)
        _client_uri = uri
    return _client


def get_db() -> Database:
    """Return active application Database."""
    settings = get_settings()
    db_name = _override_db_name or settings.mongodb_db_name
    return get_mongo_client()[db_name]


def check_mongo_health() -> bool:
    """Ping MongoDB and return True when reachable."""
    try:
        get_mongo_client().admin.command("ping")
        return True
    except (PyMongoError, ValueError, OSError) as exc:
        logger.warning("MongoDB ping failed", extra={"extra_data": {"error": str(exc)}})
        return False


def ensure_indexes(db: Optional[Database] = None) -> None:
    """Create idempotent indexes required for users, conversations, tickets, approvals, docs, and audits."""
    target = db if db is not None else get_db()
    target.users.create_index([("email", ASCENDING)], unique=True)
    target.users.create_index([("user_id", ASCENDING)], unique=True)
    target.access_codes.create_index([("code_hash", ASCENDING)], unique=True)
    target.access_codes.create_index([("assigned_user_id", ASCENDING)])
    target.conversations.create_index([("conversation_id", ASCENDING)], unique=True)
    target.conversations.create_index([("owner_user_id", ASCENDING), ("updated_at", DESCENDING)])
    target.tickets.create_index([("ticket_id", ASCENDING)], unique=True)
    target.tickets.create_index([("requester_id", ASCENDING), ("updated_at", DESCENDING)])
    target.tickets.create_index([("status", ASCENDING), ("priority", ASCENDING)])
    target.approvals.create_index([("approval_id", ASCENDING)], unique=True)
    target.approvals.create_index([("conversation_id", ASCENDING), ("status", ASCENDING)])
    target.documents.create_index([("document_id", ASCENDING)], unique=True)
    target.documents.create_index([("scope", ASCENDING), ("owner_user_id", ASCENDING), ("conversation_id", ASCENDING)])
    target.deleted_seed_documents.create_index([("filename", ASCENDING)], unique=True)
    target.audit_events.create_index([("timestamp", DESCENDING)])
    target.audit_events.create_index([("actor_user_id", ASCENDING)])
    target.notifications.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    target.answer_feedback.create_index([("created_at", DESCENDING)])
    target.knowledge_gaps.create_index([("group_key", ASCENDING)])
