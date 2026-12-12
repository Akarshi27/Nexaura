"""Personal hashed access code generation, verification, issuance, reissue, and backfill."""

import hashlib
import secrets
import uuid
from typing import List, Optional, Tuple

from pymongo.database import Database

from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import (
    AccessCodeIssuedResponse,
    Role,
    UserPublic,
    utc_now_iso,
)
from app.services.audit import record_audit_event

ROLE_PREFIX_MAP = {
    Role.EMPLOYEE: "EMP",
    Role.SUPPORT_ENGINEER: "SUP",
    Role.ADMIN: "ADM",
    Role.SUPER_ADMIN: "SA",
}

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def normalize_access_code(code: str) -> str:
    return (code or "").strip().upper()


def hash_access_code(code: str) -> str:
    normalized = normalize_access_code(code)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def make_code_hint(code: str) -> str:
    normalized = normalize_access_code(code)
    if "-" in normalized:
        prefix, suffix = normalized.split("-", 1)
        tail = suffix[-2:] if len(suffix) >= 2 else suffix
        return f"{prefix}-****{tail}"
    return f"****{normalized[-2:]}"


def generate_access_code(role: Role) -> str:
    prefix = ROLE_PREFIX_MAP[role]
    suffix = "".join(secrets.choice(ALPHABET) for _ in range(6))
    return f"{prefix}-{suffix}"


def issue_access_code(
    *,
    role: Role,
    actor: Optional[UserPublic] = None,
    assigned_user_id: Optional[str] = None,
    assigned_email: Optional[str] = None,
    assigned_queues: Optional[List[str]] = None,
    plaintext_override: Optional[str] = None,
    status: str = "unused",
    db: Optional[Database] = None,
) -> AccessCodeIssuedResponse:
    """Create a new hashed access code record and return the plaintext code once."""
    target_db = db if db is not None else get_db()
    plaintext = normalize_access_code(plaintext_override) if plaintext_override else generate_access_code(role)
    code_hash = hash_access_code(plaintext)
    hint = make_code_hint(plaintext)
    now = utc_now_iso()
    code_id = f"CODE-{uuid.uuid4().hex[:10].upper()}"
    email_norm = assigned_email.strip().lower() if assigned_email else None

    doc = {
        "code_id": code_id,
        "code_hash": code_hash,
        "code_hint": hint,
        "role": role.value,
        "status": status,
        "assigned_user_id": assigned_user_id,
        "assigned_email": email_norm,
        "assigned_queues": list(assigned_queues or []),
        "issued_by": actor.user_id if actor else "system",
        "created_at": now,
        "used_at": now if status == "active" else None,
    }
    target_db.access_codes.insert_one(doc)

    if actor:
        record_audit_event(
            "admin.access_code_issued",
            actor_user_id=actor.user_id,
            actor_role=actor.role.value,
            resource_type="access_code",
            resource_id=code_id,
            details={"role": role.value, "assigned_user_id": assigned_user_id, "assigned_email": email_norm},
            db=target_db,
        )

    return AccessCodeIssuedResponse(
        code_id=code_id,
        role=role,
        code_hint=hint,
        status=status,
        assigned_user_id=assigned_user_id,
        assigned_email=email_norm,
        assigned_queues=list(assigned_queues or []),
        created_at=now,
        used_at=doc["used_at"],
        plaintext_code=plaintext,
    )


def reissue_user_access_code(
    *,
    target_user_id: str,
    actor: UserPublic,
    db: Optional[Database] = None,
) -> AccessCodeIssuedResponse:
    """Revoke existing codes for a user and issue a new one matching their role."""
    target_db = db if db is not None else get_db()
    user_doc = target_db.users.find_one({"user_id": target_user_id})
    if not user_doc:
        raise AppError(404, "USER_NOT_FOUND", "User not found.")

    target_role = Role(user_doc["role"])
    target_db.access_codes.update_many(
        {"assigned_user_id": target_user_id, "status": "active"},
        {"$set": {"status": "revoked", "revoked_at": utc_now_iso(), "revoked_by": actor.user_id}},
    )
    issued = issue_access_code(
        role=target_role,
        actor=actor,
        assigned_user_id=target_user_id,
        assigned_email=user_doc["email"],
        assigned_queues=user_doc.get("assigned_queues", []),
        status="active",
        db=target_db,
    )
    target_db.users.update_one(
        {"user_id": target_user_id},
        {
            "$set": {
                "access_code_hash": hash_access_code(issued.plaintext_code),
                "access_code_hint": issued.code_hint,
            }
        },
    )
    record_audit_event(
        "admin.access_code_reissued",
        actor_user_id=actor.user_id,
        actor_role=actor.role.value,
        resource_type="user",
        resource_id=target_user_id,
        details={"role": target_role.value, "code_id": issued.code_id},
        db=target_db,
    )
    return issued


def backfill_missing_access_codes(
    *,
    actor: UserPublic,
    db: Optional[Database] = None,
) -> List[AccessCodeIssuedResponse]:
    """One-time issuance for existing DB users who do not yet have a hashed access code."""
    target_db = db if db is not None else get_db()
    issued_list: List[AccessCodeIssuedResponse] = []
    for user_doc in target_db.users.find({"$or": [{"access_code_hash": {"$exists": False}}, {"access_code_hash": ""}]}):
        role = Role(user_doc["role"])
        issued = issue_access_code(
            role=role,
            actor=actor,
            assigned_user_id=user_doc["user_id"],
            assigned_email=user_doc["email"],
            assigned_queues=user_doc.get("assigned_queues", []),
            status="active",
            db=target_db,
        )
        target_db.users.update_one(
            {"user_id": user_doc["user_id"]},
            {
                "$set": {
                    "access_code_hash": hash_access_code(issued.plaintext_code),
                    "access_code_hint": issued.code_hint,
                }
            },
        )
        issued_list.append(issued)
    return issued_list


def validate_code_for_login(
    *,
    user_doc: dict,
    access_code: str,
    db: Optional[Database] = None,
) -> Tuple[bool, Optional[str]]:
    """
    Validate that the provided access code belongs to this user and matches their role prefix.
    Returns (is_valid, error_message).
    """
    target_db = db if db is not None else get_db()
    normalized = normalize_access_code(access_code)
    role = Role(user_doc["role"])
    expected_prefix = f"{ROLE_PREFIX_MAP[role]}-"
    if not normalized.startswith(expected_prefix):
        return False, "This is not your access code."

    provided_hash = hash_access_code(normalized)
    stored_hash = user_doc.get("access_code_hash")
    if stored_hash and secrets.compare_digest(stored_hash, provided_hash):
        code_rec = target_db.access_codes.find_one({"code_hash": provided_hash})
        if code_rec and code_rec.get("status") == "revoked":
            return False, "This is not your access code."
        return True, None

    return False, "This is not your access code."
