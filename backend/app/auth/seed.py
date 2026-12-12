"""Idempotent local demo seed users (including super_admin) and personal access codes."""

from typing import Any, Dict, List

from pymongo.database import Database

from app.auth.access_codes import hash_access_code, make_code_hint
from app.auth.security import hash_password
from app.core.config import get_settings
from app.core.database import get_db
from app.models.schemas import Role, utc_now_iso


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
            "demo_access_code": settings.demo_emp_alex_code,
        },
        {
            "user_id": "usr-emp-maya",
            "email": "maya.patel@northstar.example",
            "full_name": "Maya Patel",
            "department": "Finance Systems",
            "role": Role.EMPLOYEE.value,
            "assigned_queues": [],
            "demo_password": settings.demo_emp_maya_password,
            "demo_access_code": settings.demo_emp_maya_code,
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
            "demo_access_code": settings.demo_eng_jordan_code,
        },
        {
            "user_id": "usr-adm-sam",
            "email": "sam.admin@northstar.example",
            "full_name": "Samira Al-Mansoor",
            "department": "IT Governance",
            "role": Role.ADMIN.value,
            "assigned_queues": [],
            "demo_password": settings.demo_adm_sam_password,
            "demo_access_code": settings.demo_adm_sam_code,
        },
        {
            "user_id": "usr-sa-root",
            "email": "super.admin@northstar.example",
            "full_name": "Morgan Vance",
            "department": "Platform Security & Governance",
            "role": Role.SUPER_ADMIN.value,
            "assigned_queues": [],
            "demo_password": settings.demo_sa_password,
            "demo_access_code": settings.demo_sa_code,
        },
    ]


DEMO_SEED_USERS = get_demo_seed_users()


def seed_demo_users(db: Database | None = None) -> int:
    """Insert or backfill demo users with hashed passwords and personal access codes."""
    target = db if db is not None else get_db()
    inserted = 0
    for item in get_demo_seed_users():
        code = (item.get("demo_access_code") or "").strip().upper()
        pwd = item.get("demo_password") or ""
        if not code or not pwd:
            continue

        code_hash = hash_access_code(code)
        code_hint = make_code_hint(code)
        now = utc_now_iso()
        existing = target.users.find_one({"email": item["email"]})
        if existing:
            # Ensure demo users already in DB have access codes & queues if missing
            updates: Dict[str, Any] = {}
            if not existing.get("access_code_hash"):
                updates["access_code_hash"] = code_hash
                updates["access_code_hint"] = code_hint
            if item["role"] == Role.SUPPORT_ENGINEER.value and not existing.get("assigned_queues"):
                updates["assigned_queues"] = item["assigned_queues"]
            if updates:
                target.users.update_one({"user_id": existing["user_id"]}, {"$set": updates})
            if not target.access_codes.find_one({"code_hash": code_hash}):
                target.access_codes.insert_one(
                    {
                        "code_id": f"CODE-DEMO-{item['user_id']}",
                        "code_hash": code_hash,
                        "code_hint": code_hint,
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

        target.users.insert_one(
            {
                "user_id": item["user_id"],
                "email": item["email"],
                "full_name": item["full_name"],
                "department": item["department"],
                "role": item["role"],
                "assigned_queues": item["assigned_queues"],
                "password_hash": hash_password(pwd),
                "access_code_hash": code_hash,
                "access_code_hint": code_hint,
                "is_active": True,
                "created_at": now,
            }
        )
        if not target.access_codes.find_one({"code_hash": code_hash}):
            target.access_codes.insert_one(
                {
                    "code_id": f"CODE-DEMO-{item['user_id']}",
                    "code_hash": code_hash,
                    "code_hint": code_hint,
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
