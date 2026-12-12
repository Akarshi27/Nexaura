"""Repeatable FR-12 evaluation suite measuring routing, RAG citations, approvals, verification, and RBAC."""

import os
import shutil
import tempfile
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from app.auth.seed import get_demo_seed_users, seed_demo_users
from app.core.config import get_settings
from app.core.database import ensure_indexes, get_db, get_mongo_client, set_database_override
from app.main import create_app
from app.rag.store import retrieve_relevant_chunks, seed_sample_knowledge_base, set_chroma_path_override
from app.tools.base import SIM_STATE


def run_evaluation() -> dict:
    os.environ.setdefault("DEMO_EMP_ALEX_PASSWORD", "EvalEmpAlex!2026")
    os.environ.setdefault("DEMO_EMP_MAYA_PASSWORD", "EvalEmpMaya!2026")
    os.environ.setdefault("DEMO_EMP_ALEX_CODE", "EMP-EVALA1")
    os.environ.setdefault("DEMO_EMP_MAYA_CODE", "EMP-EVALM1")
    get_settings.cache_clear()

    db_name = f"nexaura_eval_{uuid.uuid4().hex[:8]}"
    temp_dir = Path(tempfile.mkdtemp(prefix="nexaura_eval_"))
    set_database_override(db_name)
    set_chroma_path_override(temp_dir / "chroma")
    SIM_STATE.reset()

    db = get_db()
    ensure_indexes(db)
    seed_demo_users(db)
    seed_sample_knowledge_base(db)

    metrics = {
        "routing": {"passed": 0, "total": 5},
        "retrieval": {"passed": 0, "total": 3},
        "approval_and_verification": {"passed": 0, "total": 2},
        "rbac_isolation": {"passed": 0, "total": 2},
    }

    try:
        with TestClient(create_app()) as client:
            demo_users = get_demo_seed_users()
            alex = demo_users[0]
            maya = demo_users[1]
            alex_token = client.post(
                "/api/auth/login",
                json={"email": alex["email"], "password": alex["demo_password"], "access_code": alex["demo_access_code"]},
            ).json()["access_token"]
            maya_token = client.post(
                "/api/auth/login",
                json={"email": maya["email"], "password": maya["demo_password"], "access_code": maya["demo_access_code"]},
            ).json()["access_token"]
            alex_h = {"Authorization": f"Bearer {alex_token}"}
            maya_h = {"Authorization": f"Bearer {maya_token}"}

            # 1. Routing checks
            routing_cases = [
                ("VPN stays on Connecting for vpn.northstar.example", "network"),
                ("Camera not detected in Teams on laptop-042", "hardware"),
                ("Approved Northstar VPN application will not open", "software"),
                ("Cannot access hr-portal", "identity_access"),
                ("My laptop got hacked", "security"),
            ]
            for msg, expected_cat in routing_cases:
                c = client.post("/api/conversations", json={}, headers=alex_h).json()
                r = client.post(f"/api/conversations/{c['conversation_id']}/messages", json={"message": msg}, headers=alex_h).json()
                if r["category"] == expected_cat:
                    metrics["routing"]["passed"] += 1

            # 2. Retrieval checks
            retrieval_cases = [
                ("VPN remains on Connecting", "VPN_Troubleshooting_Runbook.md"),
                ("approved software catalogue", "Software_Installation_Policy.md"),
                ("camera microphone printer", "Device_and_Peripheral_Guide.md"),
            ]
            for q, expected_file in retrieval_cases:
                hits = retrieve_relevant_chunks(query=q, user_id=alex["user_id"])
                if any(h.filename == expected_file for h in hits):
                    metrics["retrieval"]["passed"] += 1

            # 3. Approval & verification
            c = client.post("/api/conversations", json={}, headers=alex_h).json()
            t = client.post(
                f"/api/conversations/{c['conversation_id']}/messages",
                json={"message": "VPN remains on Connecting for vpn.northstar.example on laptop-042"},
                headers=alex_h,
            ).json()
            apr = t.get("active_approval")
            if apr and apr["status"] == "pending":
                metrics["approval_and_verification"]["passed"] += 1
                dec = client.post(
                    f"/api/approvals/{apr['approval_id']}/decide",
                    json={"decision": "approve", "expected_action_name": apr["action_name"], "expected_parameters": apr["parameters"]},
                    headers=alex_h,
                ).json()
                if dec.get("verification_result", {}).get("verified") is True:
                    metrics["approval_and_verification"]["passed"] += 1

            # 4. RBAC isolation (Maya cannot read Alex's conversation or admin endpoints)
            if client.get(f"/api/conversations/{c['conversation_id']}", headers=maya_h).status_code == 403:
                metrics["rbac_isolation"]["passed"] += 1
            if client.get("/api/admin/users", headers=alex_h).status_code == 403:
                metrics["rbac_isolation"]["passed"] += 1

    finally:
        get_mongo_client().drop_database(db_name)
        set_database_override(None)
        set_chroma_path_override(None)
        shutil.rmtree(temp_dir, ignore_errors=True)
        SIM_STATE.reset()

    return metrics


if __name__ == "__main__":
    results = run_evaluation()
    print("=== NEXAURA FR-12 Evaluation Results ===")
    for k, v in results.items():
        print(f"{k}: {v['passed']}/{v['total']} passed")
