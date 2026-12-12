"""Phase 5 & ID-number tests: 4-role RBAC, 6-digit personal ID numbers, backfill, and startup super admin."""

import logging
import re

import pytest
from fastapi.testclient import TestClient

from app.auth.seed import ensure_startup_super_admin, get_demo_seed_users
from app.core.config import get_settings
from app.core.database import get_db

ID_SIX_DIGIT_RE = re.compile(r"^(SA|ADM|SUP|EMP)-\d{6}$")


def test_unauthenticated_requests_rejected(client: TestClient) -> None:
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/conversations").status_code == 401
    assert client.get("/api/tickets").status_code == 401
    assert client.get("/api/admin/users").status_code == 401


def test_invalid_login_and_wrong_id_number_rejected(client: TestClient) -> None:
    demo = {u["user_id"]: u for u in get_demo_seed_users()}
    alex_pw = demo["usr-emp-alex"]["demo_password"]

    # Wrong password -> generic error
    resp = client.post(
        "/api/auth/login",
        json={"email": "alex.rivera@northstar.example", "password": "wrong-password", "id_number": "EMP-100001"},
    )
    assert resp.status_code == 401
    assert resp.json()["code"] == "INVALID_CREDENTIALS"

    # Right password, someone else's ID number -> specific error
    other_id = client.post(
        "/api/auth/login",
        json={
            "email": "alex.rivera@northstar.example",
            "password": alex_pw,
            "id_number": demo["usr-emp-maya"]["demo_id_number"],
        },
    )
    assert other_id.status_code == 403
    assert other_id.json()["message"] == "This is not your ID number."

    # Right password, wrong role prefix / non-matching ID -> specific error
    role_mismatch = client.post(
        "/api/auth/login",
        json={
            "email": "alex.rivera@northstar.example",
            "password": alex_pw,
            "id_number": demo["usr-adm-sam"]["demo_id_number"],
        },
    )
    assert role_mismatch.status_code == 403
    assert role_mismatch.json()["message"] == "This is not your ID number."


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

    issue_admin_id = client.post(
        "/api/admin/id-numbers",
        json={"role": "admin", "assigned_email": "new.admin1@northstar.example"},
        headers=admin_headers,
    )
    assert issue_admin_id.status_code == 403

    reissue_admin = client.post(
        "/api/admin/users/usr-adm-sam/reissue-id",
        headers=admin_headers,
    )
    assert reissue_admin.status_code == 403

    # 4. Super Admin CAN manage admins and issue ADM- / SA- 6-digit ID numbers
    sa_issue = client.post(
        "/api/admin/id-numbers",
        json={"role": "admin", "assigned_email": "new.admin1@northstar.example"},
        headers=super_admin_headers,
    )
    assert sa_issue.status_code == 200
    assert re.match(r"^ADM-\d{6}$", sa_issue.json()["plaintext_id_number"])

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


def test_signup_requires_unused_id_reissue_backfill_and_demo_pin_reveal(
    client: TestClient,
    admin_headers: dict,
) -> None:
    # Unissued privileged ID (SUP-/ADM-/SA-) or malformed ID rejected on self-signup
    no_id = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Priya Nair",
            "email": "priya.nair@northstar.example",
            "password": "StrongPass!2026",
            "id_number": "ADM-999999",
        },
    )
    assert no_id.status_code == 403

    bad_fmt = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Yash Varshney",
            "email": "yash@example.com",
            "password": "StrongPass!2026",
            "id_number": "EMP-12",
        },
    )
    assert bad_fmt.status_code == 403

    # Any employee with a pre-existing unused EMP-<6 digits> ID can sign up directly without admin invite
    self_emp = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Yash Varshney",
            "email": "yash@example.com",
            "password": "StrongPass!2026",
            "id_number": "EMP-123456",
        },
    )
    assert self_emp.status_code == 200
    assert self_emp.json()["user"]["role"] == "employee"

    # Reusing that EMP-123456 ID for a second employee fails (unique per person, registered only once)
    dup_emp = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Clone User",
            "email": "clone@example.com",
            "password": "StrongPass!2026",
            "id_number": "EMP-123456",
        },
    )
    assert dup_emp.status_code == 403

    # Admin issues an unused SUP-<6 digits> ID bound to Priya's email (no temporary password)
    issued = client.post(
        "/api/admin/id-numbers",
        json={
            "role": "support_engineer",
            "assigned_email": "priya.nair@northstar.example",
            "assigned_queues": ["Network Operations"],
        },
        headers=admin_headers,
    )
    assert issued.status_code == 200
    sup_id = issued.json()["plaintext_id_number"]
    assert re.match(r"^SUP-\d{6}$", sup_id)
    assert ID_SIX_DIGIT_RE.match(sup_id)

    # Plaintext ID must NOT be stored in DB
    db = get_db()
    id_doc = db.id_numbers.find_one({"record_id": issued.json()["record_id"]})
    assert id_doc is not None
    assert sup_id not in str(id_doc)

    # Signing up under a different email with Priya's ID fails with "This is not your ID number."
    wrong_email = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Other User",
            "email": "other.user@northstar.example",
            "password": "StrongPass!2026",
            "id_number": sup_id,
        },
    )
    assert wrong_email.status_code == 403
    assert wrong_email.json()["message"] == "This is not your ID number."

    # Weak password rejected
    weak = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Priya Nair",
            "email": "priya.nair@northstar.example",
            "password": "weak",
            "id_number": sup_id,
        },
    )
    assert weak.status_code in {400, 422}

    # Valid signup succeeds with email + chosen password + pre-issued ID
    ok = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Priya Nair",
            "email": "priya.nair@northstar.example",
            "password": "StrongPass!2026",
            "id_number": sup_id,
        },
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["role"] == "support_engineer"
    assert ok.json()["user"]["assigned_queues"] == ["Network Operations"]
    new_user_id = ok.json()["user"]["user_id"]

    # Reusing already-registered ID fails
    reuse = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Priya Clone",
            "email": "priya.nair@northstar.example",
            "password": "StrongPass!2026",
            "id_number": sup_id,
        },
    )
    assert reuse.status_code in {403, 409}

    # Issuing a new ID for an existing user's email directly returns 409 (use Reissue/Backfill instead)
    dup_issue = client.post(
        "/api/admin/id-numbers",
        json={"role": "employee", "assigned_email": "priya.nair@northstar.example"},
        headers=admin_headers,
    )
    assert dup_issue.status_code == 409

    # Reissue ID revokes old ID and enables new 6-digit ID
    reissued = client.post(f"/api/admin/users/{new_user_id}/reissue-id", headers=admin_headers)
    assert reissued.status_code == 200
    new_id = reissued.json()["plaintext_id_number"]
    assert new_id != sup_id
    assert re.match(r"^SUP-\d{6}$", new_id)

    old_login = client.post(
        "/api/auth/login",
        json={"email": "priya.nair@northstar.example", "password": "StrongPass!2026", "id_number": sup_id},
    )
    assert old_login.status_code == 403
    assert old_login.json()["message"] == "This is not your ID number."

    new_login = client.post(
        "/api/auth/login",
        json={"email": "priya.nair@northstar.example", "password": "StrongPass!2026", "id_number": new_id},
    )
    assert new_login.status_code == 200

    # Existing user missing an ID number receives one via backfill
    legacy_uid = "usr-emp-legacy01"
    db.users.insert_one(
        {
            "user_id": legacy_uid,
            "email": "legacy.emp@northstar.example",
            "full_name": "Legacy Employee",
            "department": "Operations",
            "role": "employee",
            "assigned_queues": [],
            "password_hash": db.users.find_one({"user_id": new_user_id})["password_hash"],
            "is_active": True,
            "created_at": "2026-01-01T00:00:00Z",
        }
    )
    backfill = client.post("/api/admin/id-numbers/backfill", headers=admin_headers)
    assert backfill.status_code == 200
    backfilled = [b for b in backfill.json() if b["assigned_user_id"] == legacy_uid]
    assert len(backfilled) == 1
    assert re.match(r"^EMP-\d{6}$", backfilled[0]["plaintext_id_number"])
    legacy_login = client.post(
        "/api/auth/login",
        json={
            "email": "legacy.emp@northstar.example",
            "password": "StrongPass!2026",
            "id_number": backfilled[0]["plaintext_id_number"],
        },
    )
    assert legacy_login.status_code == 200

    # Demo reveal PIN check includes id_number in dev mode when configured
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
    assert good_pin.json()["id_number"] == "EMP-100001"


def test_startup_super_admin_provisioning_rules(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    db = get_db()
    sa_filter = {"role": "super_admin"}
    saved_sa_users = list(db.users.find(sa_filter, {"_id": 0}))
    saved_sa_ids = list(db.id_numbers.find({"role": "super_admin"}, {"_id": 0}))

    secret_pw = "RootStartup!2026"
    secret_id = "SA-774411"
    try:
        # Remove existing super_admin records to test initial provisioning from empty DB
        db.users.delete_many(sa_filter)
        db.id_numbers.delete_many({"role": "super_admin"})

        # 1. Weak password or bad SA-6-digit ID skipped safely without crashing
        monkeypatch.setenv("SUPER_ADMIN_EMAIL", "founder@northstar.example")
        monkeypatch.setenv("SUPER_ADMIN_PASSWORD", "weak")
        monkeypatch.setenv("SUPER_ADMIN_ID", "SA-BAD")
        get_settings.cache_clear()
        with caplog.at_level(logging.WARNING):
            assert ensure_startup_super_admin(db) is False
        assert db.users.find_one(sa_filter) is None

        # 2. If email already belongs to an employee account, NEVER promote and log a warning without secrets
        monkeypatch.setenv("SUPER_ADMIN_EMAIL", "alex.rivera@northstar.example")
        monkeypatch.setenv("SUPER_ADMIN_PASSWORD", secret_pw)
        monkeypatch.setenv("SUPER_ADMIN_ID", secret_id)
        get_settings.cache_clear()
        caplog.clear()
        with caplog.at_level(logging.WARNING):
            assert ensure_startup_super_admin(db) is False
        assert db.users.find_one({"email": "alex.rivera@northstar.example"})["role"] == "employee"
        assert "already has an existing account" in caplog.text
        assert secret_pw not in caplog.text
        assert secret_id not in caplog.text

        # 3. Valid new email + strong password + SA-###### ID provisions super admin cleanly
        monkeypatch.setenv("SUPER_ADMIN_EMAIL", "founder.sa@northstar.example")
        monkeypatch.setenv("SUPER_ADMIN_PASSWORD", secret_pw)
        monkeypatch.setenv("SUPER_ADMIN_ID", secret_id)
        get_settings.cache_clear()
        caplog.clear()
        with caplog.at_level(logging.INFO):
            assert ensure_startup_super_admin(db) is True
        created = db.users.find_one({"email": "founder.sa@northstar.example"})
        assert created is not None
        assert created["role"] == "super_admin"
        assert created["id_number_hint"] == "SA-****11"
        assert secret_pw not in caplog.text
        assert secret_id not in caplog.text

        # 4. Never overwrite existing super admin when env changes; and app starts cleanly when empty
        monkeypatch.setenv("SUPER_ADMIN_EMAIL", "other.sa@northstar.example")
        monkeypatch.setenv("SUPER_ADMIN_PASSWORD", "OtherPass!2026")
        monkeypatch.setenv("SUPER_ADMIN_ID", "SA-889900")
        get_settings.cache_clear()
        assert ensure_startup_super_admin(db) is False
        assert db.users.find_one({"email": "other.sa@northstar.example"}) is None

        monkeypatch.setenv("SUPER_ADMIN_EMAIL", "")
        monkeypatch.setenv("SUPER_ADMIN_PASSWORD", "")
        monkeypatch.setenv("SUPER_ADMIN_ID", "")
        get_settings.cache_clear()
        assert ensure_startup_super_admin(db) is False
    finally:
        db.users.delete_many(sa_filter)
        db.id_numbers.delete_many({"role": "super_admin"})
        if saved_sa_users:
            db.users.insert_many(saved_sa_users)
        if saved_sa_ids:
            db.id_numbers.insert_many(saved_sa_ids)
        get_settings.cache_clear()
