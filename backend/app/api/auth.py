"""Authentication endpoints."""

import uuid
from typing import List

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError

from app.auth.id_numbers import (
    ROLE_PREFIX_MAP,
    hash_id_number,
    is_valid_id_number_format,
    make_id_hint,
    normalize_id_number,
    validate_id_for_login,
)
from app.auth.security import (
    create_access_token,
    get_current_user,
    hash_password,
    is_valid_email,
    is_valid_password,
    verify_password,
)
from app.auth.seed import get_demo_seed_users
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import LoginRequest, Role, SignupRequest, TokenResponse, UserPublic, utc_now_iso
from app.security.guardrails import check_rate_limit
from app.services.audit import record_audit_event

router = APIRouter(prefix="/api/auth", tags=["auth"])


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
    id_number: str


def _validate_signup_constraints(payload: SignupRequest) -> tuple[str, str]:
    name = payload.full_name.strip()
    email = payload.email.strip().lower()
    password = payload.password

    if len(name) < 2:
        raise AppError(400, "INVALID_NAME", "Full name must be at least 2 characters.")
    if not is_valid_email(email):
        raise AppError(400, "INVALID_EMAIL", "Please enter a valid email address (for example, name@company.com).")
    if not is_valid_password(password):
        raise AppError(
            400,
            "WEAK_PASSWORD",
            "Password must be at least 8 characters and include uppercase, lowercase, a number, and a special character.",
        )
    return name, email


@router.post("/signup", response_model=TokenResponse)
async def signup(payload: SignupRequest, request: Request) -> TokenResponse:
    """Register a new account using an unused admin-issued ID number for that user's email."""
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

    id_norm = normalize_id_number(payload.id_number)
    if not is_valid_id_number_format(id_norm):
        record_audit_event("auth.signup_denied", outcome="denied", details={"email": email_normalized, "reason": "invalid_id_format"})
        raise AppError(
            403,
            "INVALID_ID_NUMBER",
            "Enter a valid ID number (EMP-, SUP-, ADM-, or SA- followed by 6 digits).",
        )

    id_hash = hash_id_number(id_norm)
    id_doc = db.id_numbers.find_one({"id_hash": id_hash})
    now = utc_now_iso()

    if id_doc is not None:
        if id_doc.get("status") != "unused":
            record_audit_event("auth.signup_denied", outcome="denied", details={"email": email_normalized, "reason": "id_already_used_or_revoked"})
            raise AppError(
                403,
                "INVALID_ID_NUMBER",
                "This ID number has already been registered or revoked.",
            )

        bound_email = (id_doc.get("assigned_email") or "").strip().lower()
        if bound_email and bound_email != email_normalized:
            record_audit_event("auth.signup_denied", outcome="denied", details={"email": email_normalized, "reason": "id_bound_to_other_user"})
            raise AppError(403, "INVALID_ID_NUMBER", "This is not your ID number.")

        assigned_role = Role(id_doc["role"])
        if not is_valid_id_number_format(id_norm, assigned_role):
            raise AppError(403, "INVALID_ID_NUMBER", "This is not your ID number.")

        user_id = f"usr-{ROLE_PREFIX_MAP[assigned_role].lower()}-{uuid.uuid4().hex[:8]}"
        claim_res = db.id_numbers.update_one(
            {"record_id": id_doc["record_id"], "status": "unused"},
            {
                "$set": {
                    "status": "active",
                    "assigned_user_id": user_id,
                    "assigned_email": email_normalized,
                    "used_at": now,
                }
            },
        )
        if claim_res.modified_count != 1:
            raise AppError(403, "INVALID_ID_NUMBER", "This ID number has already been registered.")
        assigned_queues = list(id_doc.get("assigned_queues") or [])
        id_hint = id_doc.get("id_hint") or make_id_hint(id_norm)
        record_id = id_doc["record_id"]
    else:
        # Employees may sign up directly with their pre-existing unused EMP-###### company ID
        if not is_valid_id_number_format(id_norm, Role.EMPLOYEE):
            record_audit_event("auth.signup_denied", outcome="denied", details={"email": email_normalized, "reason": "unissued_privileged_id"})
            raise AppError(
                403,
                "INVALID_ID_NUMBER",
                "An unused ID number issued by an administrator is required for support engineer or admin registration.",
            )

        assigned_role = Role.EMPLOYEE
        assigned_queues = []
        id_hint = make_id_hint(id_norm)
        user_id = f"usr-emp-{uuid.uuid4().hex[:8]}"
        record_id = f"IDN-SELF-{uuid.uuid4().hex[:8].upper()}"
        try:
            db.id_numbers.insert_one(
                {
                    "record_id": record_id,
                    "id_hash": id_hash,
                    "id_hint": id_hint,
                    "role": assigned_role.value,
                    "status": "active",
                    "assigned_user_id": user_id,
                    "assigned_email": email_normalized,
                    "assigned_queues": [],
                    "issued_by": "self_signup",
                    "created_at": now,
                    "used_at": now,
                }
            )
        except DuplicateKeyError as exc:
            raise AppError(403, "INVALID_ID_NUMBER", "This ID number has already been registered.") from exc
    user_doc = {
        "user_id": user_id,
        "email": email_normalized,
        "full_name": name,
        "department": payload.department.strip() or "General",
        "role": assigned_role.value,
        "assigned_queues": assigned_queues,
        "password_hash": hash_password(payload.password),
        "id_number_hash": id_hash,
        "id_number_hint": id_hint,
        "is_active": True,
        "created_at": now,
    }
    db.users.insert_one(user_doc)

    user = UserPublic(
        user_id=user_id,
        email=email_normalized,
        full_name=name,
        department=user_doc["department"],
        role=assigned_role,
        assigned_queues=assigned_queues,
        id_number_hint=id_hint,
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
        details={"record_id": record_id},
    )
    return TokenResponse(access_token=token, user=user)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, request: Request) -> TokenResponse:
    """Authenticate user by email, password, and personal ID number and issue a signed JWT."""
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

    id_ok, id_err = validate_id_for_login(user_doc=user_doc, id_number=payload.id_number, db=db)
    if not id_ok:
        record_audit_event(
            "auth.login_denied",
            actor_user_id=user_doc["user_id"],
            actor_role=user_doc["role"],
            outcome="denied",
            details={"reason": "wrong_id_number"},
        )
        raise AppError(403, "INVALID_ID_NUMBER", id_err or "This is not your ID number.")

    if not user_doc.get("is_active", True):
        raise AppError(403, "USER_INACTIVE", "This account has been deactivated.")

    user = UserPublic(
        user_id=user_doc["user_id"],
        email=user_doc["email"],
        full_name=user_doc["full_name"],
        department=user_doc["department"],
        role=Role(user_doc["role"]),
        assigned_queues=user_doc.get("assigned_queues", []),
        id_number_hint=user_doc.get("id_number_hint"),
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
        if u.get("demo_password") and u.get("demo_id_number")
    ]


@router.post("/demo-accounts/reveal", response_model=DemoRevealResponse)
async def reveal_demo_account_password(payload: DemoRevealRequest, request: Request) -> DemoRevealResponse:
    """Reveal a specific demo password and ID number only after validating the configured PIN."""
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    try:
        check_rate_limit("demo_reveal", client_ip, settings.login_rate_limit_per_minute)
    except AppError:
        record_audit_event("guardrail.rate_limited", outcome="blocked", details={"limit": "demo_reveal", "ip": client_ip})
        raise
    expected_pin = settings.dev_demo_reveal_pin.strip()
    if not settings.demo_hints_enabled or not expected_pin:
        raise AppError(404, "NOT_FOUND", "Demo account hints are disabled.")
    if payload.pin.strip() != expected_pin:
        raise AppError(403, "INVALID_PIN", "Incorrect demo reveal PIN.")

    email_norm = payload.email.strip().lower()
    matched = next((u for u in get_demo_seed_users() if u["email"].lower() == email_norm), None)
    if not matched or not matched.get("demo_password") or not matched.get("demo_id_number"):
        raise AppError(404, "DEMO_ACCOUNT_NOT_FOUND", "Demo account not found.")
    return DemoRevealResponse(
        email=matched["email"],
        password=matched["demo_password"],
        id_number=matched["demo_id_number"],
    )
