"""JWT authentication, bcrypt password hashing, and backend-enforced RBAC dependencies."""

from datetime import datetime, timedelta, timezone
import re
from typing import Callable

import bcrypt
import jwt
from fastapi import Depends, Header
from jwt import InvalidTokenError

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import Role, UserPublic
from app.services.audit import record_audit_event


EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
SPECIAL_CHAR_REGEX = re.compile(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?~`]")


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_REGEX.match((email or "").strip().lower()))


def is_valid_password(password: str) -> bool:
    return bool(
        password
        and len(password) >= 8
        and re.search(r"[A-Z]", password)
        and re.search(r"[a-z]", password)
        and re.search(r"\d", password)
        and SPECIAL_CHAR_REGEX.search(password)
    )


def hash_password(plain_password: str) -> str:
    """Hash a password with bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user: UserPublic) -> str:
    """Create a signed JWT token containing user_id and role."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=settings.jwt_access_token_expire_minutes)
    payload = {
        "sub": user.user_id,
        "email": user.email,
        "role": user.role.value,
        "iat": int(now.timestamp()),
        "exp": int(expires.timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except InvalidTokenError as exc:
        raise AppError(401, "INVALID_TOKEN", "Authentication token is invalid or expired.") from exc


def extract_bearer_token(authorization: str | None = Header(default=None)) -> str:
    """Extract Bearer token from Authorization header."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppError(401, "AUTH_REQUIRED", "Authentication credentials are required.")
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise AppError(401, "AUTH_REQUIRED", "Authentication token is missing.")
    return token


def get_current_user(token: str = Depends(extract_bearer_token)) -> UserPublic:
    """Resolve authenticated active user from database."""
    payload = decode_access_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise AppError(401, "INVALID_TOKEN", "Token subject is missing.")

    db = get_db()
    user_doc = db.users.find_one({"user_id": user_id})
    if not user_doc or not user_doc.get("is_active", True):
        raise AppError(401, "USER_INACTIVE", "User account does not exist or is inactive.")

    return UserPublic(
        user_id=user_doc["user_id"],
        email=user_doc["email"],
        full_name=user_doc["full_name"],
        department=user_doc["department"],
        role=Role(user_doc["role"]),
        assigned_queues=user_doc.get("assigned_queues", []),
        id_number_hint=user_doc.get("id_number_hint"),
        is_active=user_doc.get("is_active", True),
        created_at=user_doc["created_at"],
    )


def require_roles(*allowed_roles: Role) -> Callable[[UserPublic], UserPublic]:
    """Return a FastAPI dependency enforcing role-based access control."""

    def dependency(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
        if current_user.role not in allowed_roles:
            record_audit_event(
                "auth.denied",
                actor_user_id=current_user.user_id,
                actor_role=current_user.role.value,
                outcome="denied",
                details={"required_roles": [r.value for r in allowed_roles]},
            )
            raise AppError(
                403,
                "FORBIDDEN",
                "You do not have permission to perform this action.",
            )
        return current_user

    return dependency
