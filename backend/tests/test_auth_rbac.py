"""Phase 5 tests for 4-role RBAC matrix, personal access codes, reissue, and ticket permissions."""

from fastapi.testclient import TestClient

from app.auth.seed import get_demo_seed_users
from app.core.config import get_settings
from app.core.database import get_db


def test_unauthenticated_requests_rejected(client: TestClient) -> None:
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/conversations").status_code == 401
    assert client.get("/api/tickets").status_code == 401
    assert client.get("/api/admin/users").status_code == 401


def test_invalid_login_and_wrong_access_code_rejected(client: TestClient) -> None:
    demo = {u["user_id"]: u for u in get_demo_seed_users()}
    alex_pw = demo["usr-emp-alex"]["demo_password"]

    # Wrong password -> generic error
    resp = client.post(
        "/api/auth/login",
        json={"email": "alex.rivera@northstar.example", "password": "wrong-password", "access_code": "EMP-ALEX26"},
    )
    assert resp.status_code == 401
    assert resp.json()["code"] == "INVALID_CREDENTIALS"

    # Right password, someone else's access code -> specific error
    other_code = client.post(
        "/api/auth/login",
        json={
            "email": "alex.rivera@northstar.example",
            "password": alex_pw,
            "access_code": demo["usr-emp-maya"]["demo_access_code"],
        },
    )
    assert other_code.status_code == 403
    assert other_code.json()["message"] == "This is not your access code."

    # Right password, wrong role prefix code -> specific error
    role_mismatch = client.post(
        "/api/auth/login",
        json={
            "email": "alex.rivera@northstar.example",
            "password": alex_pw,
            "access_code": demo["usr-adm-sam"]["demo_access_code"],
        },
    )
    assert role_mismatch.status_code == 403
    assert role_mismatch.json()["message"] == "This is not your access code."


def test_rbac_four_roles_matrix_and_queue_isolation(
    client: TestClient,
    employee_alex_headers: dict,
    engineer_headers: dict,
    admin_headers: dict,
    super_admin_headers: dict,
) -> None:
    # 1. Employee cannot access admin endpoints, engineer assignee list, or shared KB management
    assert client.get("/api/admin/users", headers=employee_alex_headers).status_code == 403
    assert client.get("/api/admin/audit-events", headers=employee_alex_headers).status_code == 403
    assert client.get("/api/tickets/assignees/list", headers=employee_alex_headers).status_code == 403
    assert client.get("/api/knowledge/shared", headers=employee_alex_headers).status_code == 403

    # 2. Support engineer can list assignees, cannot access KB management or admin governance
    assert client.get("/api/tickets/assignees/list", headers=engineer_headers).status_code == 200
    assert client.get("/api/admin/users", headers=engineer_headers).status_code == 403
    assert client.get("/api/admin/audit-events", headers=engineer_headers).status_code == 403
    assert client.get("/api/knowledge/shared", headers=engineer_headers).status_code == 403

    # 3. Admin can manage employees & engineers, CANNOT modify admin/super_admin or issue admin/SA codes
    users_resp = client.get("/api/admin/users", headers=admin_headers)
    assert users_resp.status_code == 200
    assert len(users_resp.json()) >= 5
    assert client.get("/api/admin/system-status", headers=admin_headers).status_code == 200

    promote_to_admin = client.patch(
        "/api/admin/users/usr-emp-alex/role",
        json={"role": "admin"},
        headers=admin_headers,
    )
    assert promote_to_admin.status_code == 403

    issue_admin_code = client.post(
        "/api/admin/access-codes",
        json={"role": "admin"},
        headers=admin_headers,
    )
    assert issue_admin_code.status_code == 403

    reissue_admin = client.post(
        "/api/admin/users/usr-adm-sam/reissue-code",
        headers=admin_headers,
    )
    assert reissue_admin.status_code == 403

    # 4. Super Admin CAN manage admins and issue ADM- / SA- codes
    sa_issue = client.post(
        "/api/admin/access-codes",
        json={"role": "admin"},
        headers=super_admin_headers,
    )
    assert sa_issue.status_code == 200
    assert sa_issue.json()["plaintext_code"].startswith("ADM-")

    # 5. Engineer queue isolation & take-for-self rule
    # Security Operations ticket is outside Jordan's queues -> Jordan gets 403
    sec_tkt = client.post(
        "/api/tickets",
        json={
            "title": "Suspicious phishing link",
            "description": "Clicked a phishing email",
            "category": "security",
            "priority": "P2",
            "force_new": True,
        },
        headers=employee_alex_headers,
    ).json()["ticket"]
    assert client.get(f"/api/tickets/{sec_tkt['ticket_id']}", headers=engineer_headers).status_code == 403

    # Hardware ticket IS in Jordan's queue -> Jordan can take for self, CANNOT assign to someone else
    hw_tkt = client.post(
        "/api/tickets",
        json={
            "title": "Monitor flickering",
            "description": "External monitor flickers on dock",
            "category": "hardware",
            "priority": "P3",
            "force_new": True,
        },
        headers=employee_alex_headers,
    ).json()["ticket"]
    assign_other = client.patch(
        f"/api/tickets/{hw_tkt['ticket_id']}",
        json={"assigned_to_id": "usr-adm-sam"},
        headers=engineer_headers,
    )
    assert assign_other.status_code == 403

    take_self = client.patch(
        f"/api/tickets/{hw_tkt['ticket_id']}",
        json={"assigned_to_id": "usr-eng-jordan", "status": "In Progress"},
        headers=engineer_headers,
    )
    assert take_self.status_code == 200
    assert take_self.json()["assigned_to_id"] == "usr-eng-jordan"

    # Resolving requires resolution_notes; employee can close or reopen resolved ticket
    no_res_note = client.patch(
        f"/api/tickets/{hw_tkt['ticket_id']}",
        json={"status": "Resolved"},
        headers=engineer_headers,
    )
    assert no_res_note.status_code == 400
    assert no_res_note.json()["code"] == "RESOLUTION_NOTE_REQUIRED"

    resolved = client.patch(
        f"/api/tickets/{hw_tkt['ticket_id']}",
        json={"status": "Resolved", "resolution_notes": "Replaced faulty USB-C dock cable."},
        headers=engineer_headers,
    )
    assert resolved.status_code == 200
    assert resolved.json()["resolution_notes"] == "Replaced faulty USB-C dock cable."

    closed = client.patch(
        f"/api/tickets/{hw_tkt['ticket_id']}",
        json={"status": "Closed"},
        headers=employee_alex_headers,
    )
    assert closed.status_code == 200
    assert closed.json()["status"] == "Closed"


def test_signup_requires_unused_code_reissue_and_demo_pin_reveal(
    client: TestClient,
    admin_headers: dict,
) -> None:
    # Signup with invalid/missing code rejected
    no_code = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Priya Nair",
            "email": "priya.nair@northstar.example",
            "password": "StrongPass!2026",
            "access_code": "EMP-NOPE00",
        },
    )
    assert no_code.status_code == 403

    # Admin issues an unused SUP- invite code for a new engineer
    issued = client.post(
        "/api/admin/access-codes",
        json={"role": "support_engineer", "assigned_queues": ["Network Operations"]},
        headers=admin_headers,
    )
    assert issued.status_code == 200
    sup_code = issued.json()["plaintext_code"]
    assert sup_code.startswith("SUP-")

    # Plaintext code must NOT be stored in DB
    db = get_db()
    code_doc = db.access_codes.find_one({"code_id": issued.json()["code_id"]})
    assert code_doc is not None
    assert sup_code not in str(code_doc)

    # Weak password rejected
    weak = client.post(
        "/api/auth/signup",
        json={"full_name": "New User", "email": "new.user@northstar.example", "password": "weak", "access_code": sup_code},
    )
    assert weak.status_code in {400, 422}

    # Valid signup succeeds and code decides role + queues
    ok = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Priya Nair",
            "email": "priya.nair@northstar.example",
            "password": "StrongPass!2026",
            "access_code": sup_code,
        },
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["role"] == "support_engineer"
    assert ok.json()["user"]["assigned_queues"] == ["Network Operations"]
    new_user_id = ok.json()["user"]["user_id"]

    # Reusing already-used signup code fails
    reuse = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Other User",
            "email": "other.user@northstar.example",
            "password": "StrongPass!2026",
            "access_code": sup_code,
        },
    )
    assert reuse.status_code == 403

    # Reissue code revokes old code and enables new code
    reissued = client.post(f"/api/admin/users/{new_user_id}/reissue-code", headers=admin_headers)
    assert reissued.status_code == 200
    new_code = reissued.json()["plaintext_code"]
    assert new_code != sup_code

    old_login = client.post(
        "/api/auth/login",
        json={"email": "priya.nair@northstar.example", "password": "StrongPass!2026", "access_code": sup_code},
    )
    assert old_login.status_code == 403

    new_login = client.post(
        "/api/auth/login",
        json={"email": "priya.nair@northstar.example", "password": "StrongPass!2026", "access_code": new_code},
    )
    assert new_login.status_code == 200

    # Demo reveal PIN check includes access_code in dev mode when configured
    pin = get_settings().dev_demo_reveal_pin
    assert pin
    bad_pin = client.post(
        "/api/auth/demo-accounts/reveal",
        json={"email": "alex.rivera@northstar.example", "pin": "0000"},
    )
    assert bad_pin.status_code == 403

    good_pin = client.post(
        "/api/auth/demo-accounts/reveal",
        json={"email": "alex.rivera@northstar.example", "pin": pin},
    )
    assert good_pin.status_code == 200
    assert good_pin.json()["email"] == "alex.rivera@northstar.example"
    assert good_pin.json()["access_code"] == "EMP-ALEX26"
