"""Idempotent local demo seed users for Northstar Example Services."""

from typing import List, Dict

from pymongo.database import Database

from app.auth.security import hash_password
from app.core.database import get_db
from app.models.schemas import Role, utc_now_iso


DEMO_SEED_USERS: List[Dict[str, str]] = [
    {
        "user_id": "usr-emp-alex",
        "email": "alex.rivera@northstar.example",
        "full_name": "Alex Rivera",
        "department": "Product Operations",
        "role": Role.EMPLOYEE.value,
        "demo_password": "DemoEmployee!2026",
    },
    {
        "user_id": "usr-emp-maya",
        "email": "maya.patel@northstar.example",
        "full_name": "Maya Patel",
        "department": "Finance Systems",
        "role": Role.EMPLOYEE.value,
        "demo_password": "DemoEmployee!2026",
    },
    {
        "user_id": "usr-eng-jordan",
        "email": "jordan.chen@northstar.example",
        "full_name": "Jordan Chen",
        "department": "Enterprise IT Support",
        "role": Role.SUPPORT_ENGINEER.value,
        "demo_password": "DemoEngineer!2026",
    },
    {
        "user_id": "usr-adm-sam",
        "email": "sam.admin@northstar.example",
        "full_name": "Samira Al-Mansoor",
        "department": "IT Governance",
        "role": Role.ADMIN.value,
        "demo_password": "DemoAdmin!2026",
    },
]


def seed_demo_users(db: Database | None = None) -> int:
    """Insert demo users if they do not already exist. Returns count inserted."""
    target = db if db is not None else get_db()
    inserted = 0
    for item in DEMO_SEED_USERS:
        existing = target.users.find_one({"email": item["email"]})
        if existing:
            continue
        target.users.insert_one(
            {
                "user_id": item["user_id"],
                "email": item["email"],
                "full_name": item["full_name"],
                "department": item["department"],
                "role": item["role"],
                "password_hash": hash_password(item["demo_password"]),
                "is_active": True,
                "created_at": utc_now_iso(),
            }
        )
        inserted += 1
    return inserted
