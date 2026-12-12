"""Authentication endpoints."""

import re
import uuid
from typing import List

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.auth.security import create_access_token, get_current_user, hash_password, verify_password
from app.auth.seed import DEMO_SEED_USERS
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import LoginRequest, Role, SignupRequest, TokenResponse, UserPublic, utc_now_iso
from app.security.guardrails import check_rate_limit
from app.services.audit import record_audit_event

router = APIRouter(prefix="/api/auth", tags=["auth"])

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
SPECIAL_CHAR_REGEX = re.compile(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?~`]")
DEV_DEMO_REVEAL_PIN = "1554"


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
    """Register a new employee account with validated email and password constraints."""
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

    now = utc_now_iso()
    user_id = f"usr-emp-{uuid.uuid4().hex[:8]}"
    user_doc = {
        "user_id": user_id,
        "email": email_normalized,
        "full_name": name,
        "department": payload.department.strip() or "General",
        "role": Role.EMPLOYEE.value,
        "password_hash": hash_password(payload.password),
        "is_active": True,
        "created_at": now,
    }
    db.users.insert_one(user_doc)

    user = UserPublic(
        user_id=user_id,
        email=email_normalized,
        full_name=name,
        department=user_doc["department"],
        role=Role.EMPLOYEE,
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
    )
    return TokenResponse(access_token=token, user=user)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, request: Request) -> TokenResponse:
    """Authenticate user by email and password and issue a signed JWT."""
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

    if not user_doc.get("is_active", True):
        raise AppError(403, "USER_INACTIVE", "This account has been deactivated.")

    user = UserPublic(
        user_id=user_doc["user_id"],
        email=user_doc["email"],
        full_name=user_doc["full_name"],
        department=user_doc["department"],
        role=Role(user_doc["role"]),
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
        for u in DEMO_SEED_USERS
    ]


@router.post("/demo-accounts/reveal", response_model=DemoRevealResponse)
async def reveal_demo_account_password(payload: DemoRevealRequest) -> DemoRevealResponse:
    """Reveal a specific local dev demo password only after validating the dev PIN."""
    settings = get_settings()
    if not settings.demo_hints_enabled:
        raise AppError(404, "NOT_FOUND", "Demo account hints are disabled.")
    if payload.pin.strip() != DEV_DEMO_REVEAL_PIN:
        raise AppError(403, "INVALID_PIN", "Incorrect demo reveal PIN.")

    email_norm = payload.email.strip().lower()
    matched = next((u for u in DEMO_SEED_USERS if u["email"].lower() == email_norm), None)
    if not matched:
        raise AppError(404, "DEMO_ACCOUNT_NOT_FOUND", "Demo account not found.")
    return DemoRevealResponse(email=matched["email"], password=matched["demo_password"])
