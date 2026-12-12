"""Idempotent startup super admin provisioning and demo user seeding from env vars."""

import secrets
import uuid
from typing import Any, Dict, List

from pymongo.database import Database

from app.auth.id_numbers import (
    hash_id_number,
    is_valid_id_number_format,
    make_id_hint,
    normalize_id_number,
)
from app.auth.security import (
    hash_password,
    is_valid_email,
    is_valid_password,
    verify_password,
)
from app.core.config import get_settings
from app.core.database import get_db
from app.core.logging import get_logger
from app.models.schemas import Role, utc_now_iso
from app.services.audit import record_audit_event

logger = get_logger(__name__)

DEMO_USER_IDS = {
    "usr-emp-alex",
    "usr-emp-maya",
    "usr-eng-jordan",
    "usr-adm-sam",
    "usr-sa-root",
}


def ensure_startup_super_admin(db: Database | None = None) -> bool:
    """
    Create the initial Super Admin account from SUPER_ADMIN_EMAIL / SUPER_ADMIN_PASSWORD / SUPER_ADMIN_ID
    only if no super admin currently exists and all three values are valid.
    Never promotes existing non-super-admin accounts, never overwrites an existing super admin,
    and never logs the password or ID number.
    """
    target = db if db is not None else get_db()
    if target.users.find_one({"role": Role.SUPER_ADMIN.value}):
        return False

    settings = get_settings()
    email = (settings.super_admin_email or "").strip().lower()
    password = settings.super_admin_password or ""
    id_number = normalize_id_number(settings.super_admin_id or "")

    if not email and not password and not id_number:
        return False

    if not is_valid_email(email) or not is_valid_password(password) or not is_valid_id_number_format(id_number, Role.SUPER_ADMIN):
        logger.warning(
            "Startup super admin creation skipped: invalid SUPER_ADMIN_EMAIL, password strength, or SA-6-digit ID format.",
            extra={"extra_data": {"email_configured": bool(email)}},
        )
        return False

    if target.users.find_one({"email": email}):
        logger.warning(
            "Startup super admin creation skipped: email already has an existing account and will not be promoted.",
            extra={"extra_data": {"email": email}},
        )
        return False

    id_hash = hash_id_number(id_number)
    if target.id_numbers.find_one({"id_hash": id_hash}):
        logger.warning("Startup super admin creation skipped: configured ID number is already in use.")
        return False

    now = utc_now_iso()
    user_id = f"usr-sa-{uuid.uuid4().hex[:8]}"
    id_hint = make_id_hint(id_number)
    target.users.insert_one(
        {
            "user_id": user_id,
            "email": email,
            "full_name": "Platform Super Admin",
            "department": "Platform Security & Governance",
            "role": Role.SUPER_ADMIN.value,
            "assigned_queues": [],
            "password_hash": hash_password(password),
            "id_number_hash": id_hash,
            "id_number_hint": id_hint,
            "is_active": True,
            "created_at": now,
        }
    )
    target.id_numbers.insert_one(
        {
            "record_id": f"IDN-STARTUP-{uuid.uuid4().hex[:8].upper()}",
            "id_hash": id_hash,
            "id_hint": id_hint,
            "role": Role.SUPER_ADMIN.value,
            "status": "active",
            "assigned_user_id": user_id,
            "assigned_email": email,
            "assigned_queues": [],
            "issued_by": "startup",
            "created_at": now,
            "used_at": now,
        }
    )
    record_audit_event(
        "startup.super_admin_created",
        actor_user_id=user_id,
        actor_role=Role.SUPER_ADMIN.value,
        resource_type="user",
        resource_id=user_id,
        details={"email": email, "id_hint": id_hint},
        db=target,
    )
    logger.info("Startup super admin account provisioned", extra={"extra_data": {"email": email}})
    return True


def get_demo_seed_users() -> List[Dict[str, Any]]:
    settings = get_settings()
    return [
        {
            "user_id": "usr-emp-alex",
            "email": "alex.rivera@northstar.example",
            "full_name": "Alex Rivera",
            "department": "Product Operations",
            "role": Role.EMPLOYEE.value,
            "assigned_queues": [],
            "demo_password": settings.demo_emp_alex_password,
            "demo_id_number": settings.demo_emp_alex_id,
        },
        {
            "user_id": "usr-emp-maya",
            "email": "maya.patel@northstar.example",
            "full_name": "Maya Patel",
            "department": "Finance Systems",
            "role": Role.EMPLOYEE.value,
            "assigned_queues": [],
            "demo_password": settings.demo_emp_maya_password,
            "demo_id_number": settings.demo_emp_maya_id,
        },
        {
            "user_id": "usr-eng-jordan",
            "email": "jordan.chen@northstar.example",
            "full_name": "Jordan Chen",
            "department": "Enterprise IT Support",
            "role": Role.SUPPORT_ENGINEER.value,
            "assigned_queues": [
                "Network Operations",
                "End User Computing",
                "Enterprise Applications",
                "Identity & Access Management",
                "IT Service Desk",
            ],
            "demo_password": settings.demo_eng_jordan_password,
            "demo_id_number": settings.demo_eng_jordan_id,
        },
        {
            "user_id": "usr-adm-sam",
            "email": "sam.admin@northstar.example",
            "full_name": "Samira Al-Mansoor",
            "department": "IT Governance",
            "role": Role.ADMIN.value,
            "assigned_queues": [],
            "demo_password": settings.demo_adm_sam_password,
            "demo_id_number": settings.demo_adm_sam_id,
        },
        {
            "user_id": "usr-sa-root",
            "email": "super.admin@northstar.example",
            "full_name": "Morgan Vance",
            "department": "Platform Security & Governance",
            "role": Role.SUPER_ADMIN.value,
            "assigned_queues": [],
            "demo_password": settings.demo_sa_password,
            "demo_id_number": settings.demo_sa_id,
        },
    ]


def rotate_unconfigured_demo_accounts_in_production(db: Database | None = None) -> int:
    """In production, lock/rotate any legacy demo accounts that do not have explicit env passwords."""
    settings = get_settings()
    if not settings.is_production:
        return 0
    target = db if db is not None else get_db()
    rotated = 0
    for item in get_demo_seed_users():
        if item.get("demo_password"):
            continue
        existing = target.users.find_one({"user_id": item["user_id"], "demo_rotated_prod": {"$ne": True}})
        if existing:
            target.users.update_one(
                {"user_id": item["user_id"]},
                {
                    "$set": {
                        "password_hash": hash_password(secrets.token_urlsafe(32)),
                        "demo_rotated_prod": True,
                    }
                },
            )
            rotated += 1
    return rotated


def seed_demo_users(db: Database | None = None) -> int:
    """Insert or sync demo users from env vars without overwriting an existing startup super admin."""
    target = db if db is not None else get_db()
    inserted = 0
    for item in get_demo_seed_users():
        id_num = normalize_id_number(item.get("demo_id_number") or "")
        pwd = (item.get("demo_password") or "").strip()
        if not id_num or not pwd or not is_valid_id_number_format(id_num, Role(item["role"])):
            continue

        id_hash = hash_id_number(id_num)
        id_hint = make_id_hint(id_num)
        now = utc_now_iso()
        existing = target.users.find_one({"email": item["email"]})
        if existing:
            updates: Dict[str, Any] = {}
            if not verify_password(pwd, existing.get("password_hash", "")):
                updates["password_hash"] = hash_password(pwd)
                updates["demo_rotated_prod"] = False
            if existing.get("id_number_hash") != id_hash:
                updates["id_number_hash"] = id_hash
                updates["id_number_hint"] = id_hint
            if item["role"] == Role.SUPPORT_ENGINEER.value and not existing.get("assigned_queues"):
                updates["assigned_queues"] = item["assigned_queues"]
            if updates:
                target.users.update_one({"user_id": existing["user_id"]}, {"$set": updates})
            if not target.id_numbers.find_one({"id_hash": id_hash}):
                target.id_numbers.update_many(
                    {"assigned_user_id": existing["user_id"], "status": "active"},
                    {"$set": {"status": "revoked", "revoked_at": now}},
                )
                target.id_numbers.insert_one(
                    {
                        "record_id": f"IDN-DEMO-{item['user_id']}-{now[:10]}",
                        "id_hash": id_hash,
                        "id_hint": id_hint,
                        "role": item["role"],
                        "status": "active",
                        "assigned_user_id": existing["user_id"],
                        "assigned_email": item["email"],
                        "assigned_queues": item["assigned_queues"],
                        "issued_by": "seed",
                        "created_at": now,
                        "used_at": now,
                    }
                )
            continue

        # Never create a duplicate/competing super admin if one was already provisioned at startup
        if item["role"] == Role.SUPER_ADMIN.value and target.users.find_one({"role": Role.SUPER_ADMIN.value}):
            continue

        target.users.insert_one(
            {
                "user_id": item["user_id"],
                "email": item["email"],
                "full_name": item["full_name"],
                "department": item["department"],
                "role": item["role"],
                "assigned_queues": item["assigned_queues"],
                "password_hash": hash_password(pwd),
                "id_number_hash": id_hash,
                "id_number_hint": id_hint,
                "is_active": True,
                "created_at": now,
            }
        )
        if not target.id_numbers.find_one({"id_hash": id_hash}):
            target.id_numbers.insert_one(
                {
                    "record_id": f"IDN-DEMO-{item['user_id']}",
                    "id_hash": id_hash,
                    "id_hint": id_hint,
                    "role": item["role"],
                    "status": "active",
                    "assigned_user_id": item["user_id"],
                    "assigned_email": item["email"],
                    "assigned_queues": item["assigned_queues"],
                    "issued_by": "seed",
                    "created_at": now,
                    "used_at": now,
                }
            )
        inserted += 1
    return inserted
