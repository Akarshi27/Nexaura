"""Tests for authentication, JWT validation, and backend-enforced RBAC."""

from fastapi.testclient import TestClient


def test_unauthenticated_requests_rejected(client: TestClient) -> None:
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/conversations").status_code == 401
    assert client.get("/api/tickets").status_code == 401
    assert client.get("/api/admin/users").status_code == 401


def test_invalid_login_rejected(client: TestClient) -> None:
    resp = client.post(
        "/api/auth/login",
        json={"email": "alex.rivera@northstar.example", "password": "wrong-password"},
    )
    assert resp.status_code == 401
    assert resp.json()["code"] == "INVALID_CREDENTIALS"


def test_rbac_role_boundaries(
    client: TestClient,
    employee_alex_headers: dict,
    engineer_headers: dict,
    admin_headers: dict,
) -> None:
    # Employee cannot access admin endpoints or engineer assignee list
    assert client.get("/api/admin/users", headers=employee_alex_headers).status_code == 403
    assert client.get("/api/admin/audit-events", headers=employee_alex_headers).status_code == 403
    assert client.get("/api/tickets/assignees/list", headers=employee_alex_headers).status_code == 403

    # Support engineer can list assignees, but cannot access admin governance
    assert client.get("/api/tickets/assignees/list", headers=engineer_headers).status_code == 200
    assert client.get("/api/admin/users", headers=engineer_headers).status_code == 403

    # Admin can access governance endpoints and system status
    users_resp = client.get("/api/admin/users", headers=admin_headers)
    assert users_resp.status_code == 200
    assert len(users_resp.json()) >= 4
    assert client.get("/api/admin/system-status", headers=admin_headers).status_code == 200


def test_signup_constraints_and_demo_pin_reveal(client: TestClient) -> None:
    # Weak password rejected
    weak = client.post(
        "/api/auth/signup",
        json={"full_name": "New User", "email": "new.user@northstar.example", "password": "weak"},
    )
    assert weak.status_code in {400, 422}

    # Invalid email rejected
    bad_email = client.post(
        "/api/auth/signup",
        json={"full_name": "New User", "email": "not-an-email", "password": "StrongPass!2026"},
    )
    assert bad_email.status_code == 400
    assert bad_email.json()["code"] == "INVALID_EMAIL"

    # Valid signup succeeds and always assigns employee role
    ok = client.post(
        "/api/auth/signup",
        json={"full_name": "Priya Nair", "email": "priya.nair@northstar.example", "password": "StrongPass!2026"},
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["role"] == "employee"
    assert "access_token" in ok.json()

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/signup",
        json={"full_name": "Priya Nair", "email": "priya.nair@northstar.example", "password": "StrongPass!2026"},
    )
    assert dup.status_code == 409

    # Demo reveal PIN check
    bad_pin = client.post(
        "/api/auth/demo-accounts/reveal",
        json={"email": "alex.rivera@northstar.example", "pin": "0000"},
    )
    assert bad_pin.status_code == 403

    good_pin = client.post(
        "/api/auth/demo-accounts/reveal",
        json={"email": "alex.rivera@northstar.example", "pin": "1554"},
    )
    assert good_pin.status_code == 200
    assert good_pin.json()["email"] == "alex.rivera@northstar.example"
    assert len(good_pin.json()["password"]) > 0
