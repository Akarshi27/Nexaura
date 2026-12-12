"""Authentication endpoints."""

import re
import uuid
from typing import List

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.auth.access_codes import (
    ROLE_PREFIX_MAP,
    hash_access_code,
    make_code_hint,
    normalize_access_code,
    validate_code_for_login,
)
from app.auth.security import create_access_token, get_current_user, hash_password, verify_password
from app.auth.seed import get_demo_seed_users
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import LoginRequest, Role, SignupRequest, TokenResponse, UserPublic, utc_now_iso
from app.security.guardrails import check_rate_limit
from app.services.audit import record_audit_event

router = APIRouter(prefix="/api/auth", tags=["auth"])

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
SPECIAL_CHAR_REGEX = re.compile(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?~`]")


class DemoAccountHint(BaseModel):
    email: str
    full_name: str
    role: Role
    department: str


class DemoRevealRequest(BaseModel):
    email: str
    pin: str


class DemoRevealResponse(BaseModel):
    email: str
    password: str
    access_code: str


def _validate_signup_constraints(payload: SignupRequest) -> tuple[str, str]:
    name = payload.full_name.strip()
    email = payload.email.strip().lower()
    password = payload.password

    if len(name) < 2:
        raise AppError(400, "INVALID_NAME", "Full name must be at least 2 characters.")
    if not EMAIL_REGEX.match(email):
        raise AppError(400, "INVALID_EMAIL", "Please enter a valid email address (for example, name@company.com).")
    if (
        len(password) < 8
        or not re.search(r"[A-Z]", password)
        or not re.search(r"[a-z]", password)
        or not re.search(r"\d", password)
        or not SPECIAL_CHAR_REGEX.search(password)
    ):
        raise AppError(
            400,
            "WEAK_PASSWORD",
            "Password must be at least 8 characters and include uppercase, lowercase, a number, and a special character.",
        )
    return name, email


@router.post("/signup", response_model=TokenResponse)
async def signup(payload: SignupRequest, request: Request) -> TokenResponse:
    """Register a new account using an unused admin-issued access code that determines the role."""
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    try:
        check_rate_limit("login", f"{client_ip}:signup", settings.login_rate_limit_per_minute)
    except AppError:
        record_audit_event("guardrail.rate_limited", outcome="blocked", details={"limit": "signup", "ip": client_ip})
        raise
    name, email_normalized = _validate_signup_constraints(payload)
    db = get_db()
    if db.users.find_one({"email": email_normalized}):
        raise AppError(409, "EMAIL_EXISTS", "An account with this email address already exists.")

    code_norm = normalize_access_code(payload.access_code)
    code_hash = hash_access_code(code_norm)
    code_doc = db.access_codes.find_one({"code_hash": code_hash})
    if not code_doc or code_doc.get("status") != "unused":
        record_audit_event("auth.signup_denied", outcome="denied", details={"email": email_normalized, "reason": "invalid_or_used_code"})
        raise AppError(403, "INVALID_ACCESS_CODE", "A valid, unused access code issued by an administrator is required to sign up.")

    bound_email = code_doc.get("assigned_email")
    if bound_email and bound_email.lower() != email_normalized:
        record_audit_event("auth.signup_denied", outcome="denied", details={"email": email_normalized, "reason": "code_bound_to_other_user"})
        raise AppError(403, "INVALID_ACCESS_CODE", "This is not your access code.")

    assigned_role = Role(code_doc["role"])
    expected_prefix = f"{ROLE_PREFIX_MAP[assigned_role]}-"
    if not code_norm.startswith(expected_prefix):
        raise AppError(403, "INVALID_ACCESS_CODE", "This is not your access code.")

    now = utc_now_iso()
    user_id = f"usr-{ROLE_PREFIX_MAP[assigned_role].lower()}-{uuid.uuid4().hex[:8]}"
    assigned_queues = list(code_doc.get("assigned_queues") or [])
    code_hint = code_doc.get("code_hint") or make_code_hint(code_norm)
    user_doc = {
        "user_id": user_id,
        "email": email_normalized,
        "full_name": name,
        "department": payload.department.strip() or "General",
        "role": assigned_role.value,
        "assigned_queues": assigned_queues,
        "password_hash": hash_password(payload.password),
        "access_code_hash": code_hash,
        "access_code_hint": code_hint,
        "is_active": True,
        "created_at": now,
    }
    db.users.insert_one(user_doc)
    db.access_codes.update_one(
        {"code_id": code_doc["code_id"]},
        {
            "$set": {
                "status": "active",
                "assigned_user_id": user_id,
                "assigned_email": email_normalized,
                "used_at": now,
            }
        },
    )

    user = UserPublic(
        user_id=user_id,
        email=email_normalized,
        full_name=name,
        department=user_doc["department"],
        role=assigned_role,
        assigned_queues=assigned_queues,
        access_code_hint=code_hint,
        is_active=True,
        created_at=now,
    )
    token = create_access_token(user)
    record_audit_event(
        "auth.signup",
        actor_user_id=user.user_id,
        actor_role=user.role.value,
        resource_type="user",
        resource_id=user.user_id,
        outcome="success",
        details={"code_id": code_doc["code_id"]},
    )
    return TokenResponse(access_token=token, user=user)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, request: Request) -> TokenResponse:
    """Authenticate user by email, password, and personal access code and issue a signed JWT."""
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    email_normalized = payload.email.strip().lower()
    try:
        check_rate_limit("login", f"{client_ip}:{email_normalized}", settings.login_rate_limit_per_minute)
    except AppError:
        record_audit_event(
            "guardrail.rate_limited",
            outcome="blocked",
            details={"limit": "login", "email": email_normalized},
        )
        raise
    db = get_db()
    user_doc = db.users.find_one({"email": email_normalized})
    if not user_doc or not verify_password(payload.password, user_doc.get("password_hash", "")):
        record_audit_event(
            "auth.login_failed",
            outcome="failed",
            details={"email": email_normalized},
        )
        raise AppError(401, "INVALID_CREDENTIALS", "Invalid email or password.")

    code_ok, code_err = validate_code_for_login(user_doc=user_doc, access_code=payload.access_code, db=db)
    if not code_ok:
        record_audit_event(
            "auth.login_denied",
            actor_user_id=user_doc["user_id"],
            actor_role=user_doc["role"],
            outcome="denied",
            details={"reason": "wrong_access_code"},
        )
        raise AppError(403, "INVALID_ACCESS_CODE", code_err or "This is not your access code.")

    if not user_doc.get("is_active", True):
        raise AppError(403, "USER_INACTIVE", "This account has been deactivated.")

    user = UserPublic(
        user_id=user_doc["user_id"],
        email=user_doc["email"],
        full_name=user_doc["full_name"],
        department=user_doc["department"],
        role=Role(user_doc["role"]),
        assigned_queues=user_doc.get("assigned_queues", []),
        access_code_hint=user_doc.get("access_code_hint"),
        is_active=True,
        created_at=user_doc["created_at"],
    )
    token = create_access_token(user)
    record_audit_event(
        "auth.login",
        actor_user_id=user.user_id,
        actor_role=user.role.value,
        resource_type="user",
        resource_id=user.user_id,
        outcome="success",
    )
    return TokenResponse(access_token=token, user=user)


@router.get("/me", response_model=UserPublic)
async def get_me(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    """Return the authenticated user's profile."""
    return current_user


@router.get("/demo-accounts", response_model=List[DemoAccountHint])
async def list_demo_accounts() -> List[DemoAccountHint]:
    """Expose non-secret demo account identifiers only in explicit local development mode."""
    settings = get_settings()
    if not settings.demo_hints_enabled:
        raise AppError(404, "NOT_FOUND", "Demo account hints are disabled.")
    return [
        DemoAccountHint(
            email=u["email"],
            full_name=u["full_name"],
            role=Role(u["role"]),
            department=u["department"],
        )
        for u in get_demo_seed_users()
        if u.get("demo_password") and u.get("demo_access_code")
    ]


@router.post("/demo-accounts/reveal", response_model=DemoRevealResponse)
async def reveal_demo_account_password(payload: DemoRevealRequest) -> DemoRevealResponse:
    """Reveal a specific local dev demo password and access code only after validating the env PIN."""
    settings = get_settings()
    expected_pin = settings.dev_demo_reveal_pin.strip()
    if not settings.demo_hints_enabled or not expected_pin:
        raise AppError(404, "NOT_FOUND", "Demo account hints are disabled.")
    if payload.pin.strip() != expected_pin:
        raise AppError(403, "INVALID_PIN", "Incorrect demo reveal PIN.")

    email_norm = payload.email.strip().lower()
    matched = next((u for u in get_demo_seed_users() if u["email"].lower() == email_norm), None)
    if not matched or not matched.get("demo_password") or not matched.get("demo_access_code"):
        raise AppError(404, "DEMO_ACCOUNT_NOT_FOUND", "Demo account not found.")
    return DemoRevealResponse(
        email=matched["email"],
        password=matched["demo_password"],
        access_code=matched["demo_access_code"],
    )
