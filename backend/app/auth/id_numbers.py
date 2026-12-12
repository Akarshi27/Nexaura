"""Personal hashed 6-digit ID number generation, validation, issuance, reissue, and backfill."""

import hashlib
import re
import secrets
import uuid
from typing import List, Optional, Tuple

from pymongo.database import Database

from app.auth.security import hash_password, is_valid_password
from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import (
    IdNumberIssuedResponse,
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

ID_NUMBER_REGEX = re.compile(r"^(SA|ADM|SUP|EMP)-\d{6}$")


def normalize_id_number(value: str) -> str:
    return (value or "").strip().upper()


def is_valid_id_number_format(value: str, expected_role: Optional[Role] = None) -> bool:
    normalized = normalize_id_number(value)
    if not ID_NUMBER_REGEX.match(normalized):
        return False
    if expected_role is not None:
        return normalized.startswith(f"{ROLE_PREFIX_MAP[expected_role]}-")
    return True


def hash_id_number(value: str) -> str:
    normalized = normalize_id_number(value)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def make_id_hint(value: str) -> str:
    normalized = normalize_id_number(value)
    if "-" in normalized:
        prefix, suffix = normalized.split("-", 1)
        tail = suffix[-2:] if len(suffix) >= 2 else suffix
        return f"{prefix}-****{tail}"
    return f"****{normalized[-2:]}"


def generate_temporary_password() -> str:
    """Generate a strong initial temporary password meeting all password complexity rules."""
    upper = secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ")
    lower = "".join(secrets.choice("abcdefghijkmnopqrstuvwxyz") for _ in range(4))
    digits = "".join(secrets.choice("23456789") for _ in range(3))
    special = secrets.choice("!@#$%^&*")
    tail = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789") for _ in range(3))
    return f"Nx{upper}{lower}{special}{digits}{tail}"


def generate_unique_id_number(role: Role, db: Optional[Database] = None) -> str:
    """Generate a unique <ROLE>-<6 digits> ID number that does not exist in id_numbers."""
    target_db = db if db is not None else get_db()
    prefix = ROLE_PREFIX_MAP[role]
    for _ in range(50):
        candidate = f"{prefix}-{secrets.randbelow(1_000_000):06d}"
        if not target_db.id_numbers.find_one({"id_hash": hash_id_number(candidate)}):
            return candidate
    raise AppError(500, "ID_GENERATION_FAILED", "Unable to generate a unique ID number.")


def issue_id_number(
    *,
    role: Role,
    actor: Optional[UserPublic] = None,
    assigned_user_id: Optional[str] = None,
    assigned_email: Optional[str] = None,
    assigned_queues: Optional[List[str]] = None,
    plaintext_override: Optional[str] = None,
    temporary_password: Optional[str] = None,
    status: str = "unused",
    db: Optional[Database] = None,
) -> IdNumberIssuedResponse:
    """Create a new hashed ID number record and return the plaintext ID once."""
    target_db = db if db is not None else get_db()
    plaintext = (
        normalize_id_number(plaintext_override)
        if plaintext_override
        else generate_unique_id_number(role, db=target_db)
    )
    if not is_valid_id_number_format(plaintext, role):
        raise AppError(
            400,
            "INVALID_ID_NUMBER",
            f"ID number must match {ROLE_PREFIX_MAP[role]}- followed by 6 digits.",
        )

    id_hash = hash_id_number(plaintext)
    if target_db.id_numbers.find_one({"id_hash": id_hash}):
        raise AppError(409, "ID_NUMBER_EXISTS", "This ID number is already assigned to another user.")

    hint = make_id_hint(plaintext)
    now = utc_now_iso()
    record_id = f"IDN-{uuid.uuid4().hex[:10].upper()}"
    email_norm = assigned_email.strip().lower() if assigned_email else None

    temp_pw_plain: Optional[str] = None
    temp_pw_hash: Optional[str] = None
    if status == "unused":
        if temporary_password and temporary_password.strip():
            temp_pw_plain = temporary_password.strip()
            if not is_valid_password(temp_pw_plain):
                raise AppError(
                    400,
                    "WEAK_PASSWORD",
                    "Temporary password must be at least 8 characters and include uppercase, lowercase, a number, and a special character.",
                )
        else:
            temp_pw_plain = generate_temporary_password()
        temp_pw_hash = hash_password(temp_pw_plain)

    doc = {
        "record_id": record_id,
        "id_hash": id_hash,
        "id_hint": hint,
        "role": role.value,
        "status": status,
        "assigned_user_id": assigned_user_id,
        "assigned_email": email_norm,
        "assigned_queues": list(assigned_queues or []),
        "issued_by": actor.user_id if actor else "system",
        "created_at": now,
        "used_at": now if status == "active" else None,
    }
    if temp_pw_hash:
        doc["temp_password_hash"] = temp_pw_hash
    target_db.id_numbers.insert_one(doc)

    if actor:
        record_audit_event(
            "admin.id_number_issued",
            actor_user_id=actor.user_id,
            actor_role=actor.role.value,
            resource_type="id_number",
            resource_id=record_id,
            details={"role": role.value, "assigned_user_id": assigned_user_id, "assigned_email": email_norm},
            db=target_db,
        )

    return IdNumberIssuedResponse(
        record_id=record_id,
        role=role,
        id_hint=hint,
        status=status,
        assigned_user_id=assigned_user_id,
        assigned_email=email_norm,
        assigned_queues=list(assigned_queues or []),
        created_at=now,
        used_at=doc["used_at"],
        plaintext_id_number=plaintext,
        temporary_password=temp_pw_plain,
    )


def reissue_user_id_number(
    *,
    target_user_id: str,
    actor: UserPublic,
    db: Optional[Database] = None,
) -> IdNumberIssuedResponse:
    """Revoke any existing active ID numbers for a user and issue a new personal ID matching their role."""
    target_db = db if db is not None else get_db()
    user_doc = target_db.users.find_one({"user_id": target_user_id})
    if not user_doc:
        raise AppError(404, "USER_NOT_FOUND", "User not found.")

    target_role = Role(user_doc["role"])
    target_db.id_numbers.update_many(
        {"assigned_user_id": target_user_id, "status": "active"},
        {"$set": {"status": "revoked", "revoked_at": utc_now_iso(), "revoked_by": actor.user_id}},
    )
    issued = issue_id_number(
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
                "id_number_hash": hash_id_number(issued.plaintext_id_number),
                "id_number_hint": issued.id_hint,
            }
        },
    )
    record_audit_event(
        "admin.id_number_reissued",
        actor_user_id=actor.user_id,
        actor_role=actor.role.value,
        resource_type="user",
        resource_id=target_user_id,
        details={"role": target_role.value, "record_id": issued.record_id},
        db=target_db,
    )
    return issued


def backfill_missing_id_numbers(
    *,
    actor: UserPublic,
    allowed_roles: Optional[List[Role]] = None,
    db: Optional[Database] = None,
) -> List[IdNumberIssuedResponse]:
    """One-time issuance for existing DB users who do not yet have a hashed personal ID number."""
    target_db = db if db is not None else get_db()
    query: dict = {"$or": [{"id_number_hash": {"$exists": False}}, {"id_number_hash": ""}]}
    if allowed_roles is not None:
        query["role"] = {"$in": [r.value for r in allowed_roles]}

    issued_list: List[IdNumberIssuedResponse] = []
    for user_doc in target_db.users.find(query):
        role = Role(user_doc["role"])
        issued = issue_id_number(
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
                    "id_number_hash": hash_id_number(issued.plaintext_id_number),
                    "id_number_hint": issued.id_hint,
                }
            },
        )
        issued_list.append(issued)
    return issued_list


def validate_id_for_login(
    *,
    user_doc: dict,
    id_number: str,
    db: Optional[Database] = None,
) -> Tuple[bool, Optional[str]]:
    """
    Validate that the provided ID number belongs to this user and matches <ROLE>-<6 digits>.
    Returns (is_valid, error_message).
    """
    target_db = db if db is not None else get_db()
    normalized = normalize_id_number(id_number)
    role = Role(user_doc["role"])
    if not is_valid_id_number_format(normalized, role):
        return False, "This is not your ID number."

    provided_hash = hash_id_number(normalized)
    stored_hash = user_doc.get("id_number_hash")
    if stored_hash and secrets.compare_digest(stored_hash, provided_hash):
        id_rec = target_db.id_numbers.find_one({"id_hash": provided_hash})
        if id_rec and id_rec.get("status") == "revoked":
            return False, "This is not your ID number."
        return True, None

    return False, "This is not your ID number."
