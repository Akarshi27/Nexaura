"""End-to-end tests for LangGraph routing, approval binding, verification, tickets, fallbacks, and FR-12 eval."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.agents.llm import set_force_llm_failure
from app.core.database import get_db
from app.tools.base import SIM_STATE


def test_routing_all_four_specialists_and_clarification_and_unknown(
    client: TestClient,
    employee_alex_headers: dict,
) -> None:
    cases = [
        ("My laptop cannot connect to office Wi-Fi and VPN stays on Connecting.", "network", "Network Specialist Agent"),
        ("My laptop camera is not detected in Teams on laptop-042.", "hardware", "Hardware Specialist Agent"),
        ("The approved Northstar VPN application will not open on laptop-042.", "software", "Software Specialist Agent"),
        ("I cannot access the HR portal with my account.", "identity_access", "Identity & Access Specialist Agent"),
    ]
    for prompt, expected_cat, expected_specialist in cases:
        conv = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
        resp = client.post(
            f"/api/conversations/{conv['conversation_id']}/messages",
            json={"message": prompt},
            headers=employee_alex_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["category"] == expected_cat
        assert data["selected_specialist"] == expected_specialist

    # Ambiguous message requests clarification
    conv_vague = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    vague_resp = client.post(
        f"/api/conversations/{conv_vague['conversation_id']}/messages",
        json={"message": "Broken help"},
        headers=employee_alex_headers,
    )
    assert vague_resp.status_code == 200
    assert vague_resp.json()["workflow_status"] == "waiting_for_user"

    # Out-of-scope / off-topic request is politely refused without creating a ticket
    conv_oos = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    oos_resp = client.post(
        f"/api/conversations/{conv_oos['conversation_id']}/messages",
        json={"message": "Please order catering trays for the Friday product celebration lunch."},
        headers=employee_alex_headers,
    )
    assert oos_resp.status_code == 200
    assert oos_resp.json()["workflow_status"] == "off_topic"
    assert oos_resp.json()["ticket_id"] is None

    # Greeting / smalltalk returns friendly reply with no ticket, retrieval, or priority badge
    conv_hi = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    hi_resp = client.post(
        f"/api/conversations/{conv_hi['conversation_id']}/messages",
        json={"message": "hello what's your name"},
        headers=employee_alex_headers,
    )
    assert hi_resp.status_code == 200
    hi_data = hi_resp.json()
    assert hi_data["ticket_id"] is None
    assert hi_data["urgency"] is None
    assert hi_data["messages"][-1]["sources"] == []
    assert hi_data["messages"][-1]["diagnostics"] == []
    assert "nexaura" in hi_data["messages"][-1]["content"].lower()


def test_approval_tampering_expiry_replay_and_verified_execution(
    client: TestClient,
    employee_alex_headers: dict,
    employee_maya_headers: dict,
) -> None:
    # 1. Start VPN troubleshooting -> creates pending approval for reset_vpn_client_profile
    conv = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    conv_id = conv["conversation_id"]
    turn = client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"message": "My VPN remains stuck on Connecting for vpn.northstar.example on laptop-042."},
        headers=employee_alex_headers,
    )
    assert turn.status_code == 200
    approval = turn.json()["active_approval"]
    assert approval is not None
    assert approval["status"] == "pending"
    approval_id = approval["approval_id"]

    # 2. Another employee cannot approve Alex's request
    forbidden = client.post(
        f"/api/approvals/{approval_id}/decide",
        json={"decision": "approve"},
        headers=employee_maya_headers,
    )
    assert forbidden.status_code == 403

    # 3. Altered parameters must be blocked
    tampered = client.post(
        f"/api/approvals/{approval_id}/decide",
        json={
            "decision": "approve",
            "expected_action_name": "reset_vpn_client_profile",
            "expected_parameters": {"device_id": "different-device", "gateway": "vpn.northstar.example"},
        },
        headers=employee_alex_headers,
    )
    assert tampered.status_code == 400
    assert tampered.json()["code"] == "APPROVAL_PARAMETER_MISMATCH"

    # 4. Valid approval executes AND runs post-action verification
    approved = client.post(
        f"/api/approvals/{approval_id}/decide",
        json={
            "decision": "approve",
            "expected_action_name": "reset_vpn_client_profile",
            "expected_parameters": approval["parameters"],
        },
        headers=employee_alex_headers,
    )
    assert approved.status_code == 200
    decided_data = approved.json()
    assert decided_data["status"] == "executed"
    assert decided_data["execution_result"]["simulated"] is True
    assert decided_data["verification_result"]["verified"] is True
    assert decided_data["verification_result"]["status"] == "passed"

    # 5. Replay of already-executed approval must be blocked
    replay = client.post(
        f"/api/approvals/{approval_id}/decide",
        json={"decision": "approve"},
        headers=employee_alex_headers,
    )
    assert replay.status_code == 409


def test_expired_approval_is_rejected(client: TestClient, employee_alex_headers: dict) -> None:
    conv = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    turn = client.post(
        f"/api/conversations/{conv['conversation_id']}/messages",
        json={"message": "Printer printer-3f-west is stuck and not printing."},
        headers=employee_alex_headers,
    )
    approval_id = turn.json()["active_approval"]["approval_id"]

    # Backdate expiry in DB to verify backend rejects expired tokens
    db = get_db()
    past = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    db.approvals.update_one({"approval_id": approval_id}, {"$set": {"expires_at": past}})

    expired_resp = client.post(
        f"/api/approvals/{approval_id}/decide",
        json={"decision": "approve"},
        headers=employee_alex_headers,
    )
    assert expired_resp.status_code == 410
    assert expired_resp.json()["code"] == "APPROVAL_EXPIRED"


def test_failed_verification_does_not_claim_resolution_and_escalates(
    client: TestClient,
    employee_alex_headers: dict,
) -> None:
    conv = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    conv_id = conv["conversation_id"]
    turn = client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"message": "VPN stuck connecting to vpn.northstar.example on laptop-vpn-fail"},
        headers=employee_alex_headers,
    )
    approval_id = turn.json()["active_approval"]["approval_id"]

    # Force failure on reset_vpn_client_profile so execution/verification fails
    res = client.post(
        f"/api/approvals/{approval_id}/decide",
        json={"decision": "approve"},
        headers=employee_alex_headers,
    )
    assert res.status_code == 200
    assert res.json()["verification_result"]["verified"] is False

    conv_after = client.get(f"/api/conversations/{conv_id}", headers=employee_alex_headers).json()
    assert conv_after["workflow_status"] == "escalated"
    assert conv_after["ticket_id"] is not None


def test_ticket_lifecycle_ownership_duplicates_and_transitions(
    client: TestClient,
    employee_alex_headers: dict,
    employee_maya_headers: dict,
    engineer_headers: dict,
) -> None:
    # Create ticket as Alex tied to a conversation
    conv = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    conv_id = conv["conversation_id"]
    create1 = client.post(
        "/api/tickets",
        json={
            "title": "Teams audio issue",
            "description": "Microphone muted in Teams on laptop-042",
            "category": "hardware",
            "priority": "P3",
            "conversation_id": conv_id,
        },
        headers=employee_alex_headers,
    )
    assert create1.status_code == 200
    tkt_id = create1.json()["ticket"]["ticket_id"]
    assert create1.json()["created_new"] is True

    # Duplicate active ticket in same conversation & same issue merges and upgrades priority
    create2 = client.post(
        "/api/tickets",
        json={
            "title": "Teams audio issue follow up",
            "description": "Teams microphone still muted after reboot, urgent blocker",
            "category": "hardware",
            "priority": "P2",
            "conversation_id": conv_id,
        },
        headers=employee_alex_headers,
    )
    assert create2.status_code == 200
    assert create2.json()["created_new"] is False
    assert create2.json()["ticket"]["ticket_id"] == tkt_id
    assert create2.json()["ticket"]["priority"] == "P2"

    # Different conversation or unrelated issue in same category must NOT merge
    conv_other = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    create_other = client.post(
        "/api/tickets",
        json={
            "title": "Printer jam on third floor",
            "description": "Printer paper jam error",
            "category": "hardware",
            "priority": "P4",
            "conversation_id": conv_other["conversation_id"],
        },
        headers=employee_alex_headers,
    )
    assert create_other.status_code == 200
    assert create_other.json()["created_new"] is True
    assert create_other.json()["ticket"]["ticket_id"] != tkt_id

    # Maya cannot view Alex's ticket
    assert client.get(f"/api/tickets/{tkt_id}", headers=employee_maya_headers).status_code == 403

    # Support engineer cannot make invalid transition Open -> Closed directly
    bad_trans = client.patch(
        f"/api/tickets/{tkt_id}",
        json={"status": "Closed"},
        headers=engineer_headers,
    )
    assert bad_trans.status_code == 400
    assert bad_trans.json()["code"] == "INVALID_STATUS_TRANSITION"

    # Valid transition Open -> In Progress with internal note (hidden from employee!)
    in_prog = client.patch(
        f"/api/tickets/{tkt_id}",
        json={
            "status": "In Progress",
            "note": "Internal: checking endpoint audio driver profile.",
            "internal_note": True,
        },
        headers=engineer_headers,
    )
    assert in_prog.status_code == 200
    assert in_prog.json()["status"] == "In Progress"

    alex_view = client.get(f"/api/tickets/{tkt_id}", headers=employee_alex_headers).json()
    assert all(not n["internal"] for n in alex_view["notes"])


def test_llm_failure_fallback_and_secret_redaction(
    client: TestClient,
    employee_alex_headers: dict,
    admin_headers: dict,
) -> None:
    set_force_llm_failure(True)
    conv = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    resp = client.post(
        f"/api/conversations/{conv['conversation_id']}/messages",
        json={"message": "My password is SuperSecret99! and I cannot access hr-portal"},
        headers=employee_alex_headers,
    )
    assert resp.status_code == 200
    last_msg = resp.json()["messages"][-1]
    assert "do not share passwords" in last_msg["content"].lower()
    assert "SuperSecret99!" not in str(resp.json()["messages"][0]["content"])

    audits = client.get("/api/admin/audit-events", headers=admin_headers).json()
    assert "SuperSecret99!" not in str(audits)


def test_delete_conversation_and_priority_queue_ordering(
    client: TestClient,
    employee_alex_headers: dict,
    employee_maya_headers: dict,
    engineer_headers: dict,
) -> None:
    # 1. Create a conversation with a private upload, verify Maya cannot delete it, then Alex deletes it
    conv = client.post("/api/conversations", json={"title": "Disposable chat"}, headers=employee_alex_headers).json()
    conv_id = conv["conversation_id"]
    up = client.post(
        f"/api/conversations/{conv_id}/documents",
        files={"file": ("temp_note.txt", b"Temporary troubleshooting text", "text/plain")},
        headers=employee_alex_headers,
    )
    assert up.status_code == 200
    doc_id = up.json()["document_id"]

    assert client.delete(f"/api/conversations/{conv_id}", headers=employee_maya_headers).status_code == 403
    del_resp = client.delete(f"/api/conversations/{conv_id}", headers=employee_alex_headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True
    assert client.get(f"/api/conversations/{conv_id}", headers=employee_alex_headers).status_code == 404
    assert client.get(f"/api/documents/{doc_id}/download", headers=employee_alex_headers).status_code == 404

    # 2. Create P4 then P1 tickets and verify engineer queue orders P1 ahead of P4
    t_p4 = client.post(
        "/api/tickets",
        json={"title": "Low priority question", "description": "Minor font question", "category": "knowledge_general", "priority": "P4", "force_new": True},
        headers=employee_alex_headers,
    ).json()["ticket"]["ticket_id"]
    t_p1 = client.post(
        "/api/tickets",
        json={"title": "Critical outage", "description": "Office network unreachable for everyone", "category": "network", "priority": "P1", "force_new": True},
        headers=employee_maya_headers,
    ).json()["ticket"]["ticket_id"]

    queue = client.get("/api/tickets", headers=engineer_headers).json()
    ids = [t["ticket_id"] for t in queue]
    assert ids.index(t_p1) < ids.index(t_p4)


def test_security_incident_containment_gemini_headers_and_no_invented_entities(
    client: TestClient,
    employee_alex_headers: dict,
    admin_headers: dict,
    monkeypatch,
) -> None:
    # 1. Security incident gets security category, P1/P2, immediate containment + ticket, and never merges
    conv_sec = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    sec_resp = client.post(
        f"/api/conversations/{conv_sec['conversation_id']}/messages",
        json={"message": "My system got hacked and shows suspicious popups"},
        headers=employee_alex_headers,
    )
    assert sec_resp.status_code == 200
    sec_data = sec_resp.json()
    assert sec_data["category"] == "security"
    assert sec_data["urgency"] in {"P1", "P2"}
    assert sec_data["workflow_status"] == "escalated"
    assert sec_data["ticket_id"] is not None
    sec_text = sec_data["messages"][-1]["content"].lower()
    assert "disconnect" in sec_text
    assert sec_data["ticket_id"].lower() in sec_text

    # Second security report in same conversation creates a separate security ticket (never merged)
    sec_resp2 = client.post(
        f"/api/conversations/{conv_sec['conversation_id']}/messages",
        json={"message": "Also I entered my password on a phishing link"},
        headers=employee_alex_headers,
    )
    assert sec_resp2.status_code == 200
    assert sec_resp2.json()["ticket_id"] != sec_data["ticket_id"]

    tkt = client.get(f"/api/tickets/{sec_data['ticket_id']}", headers=admin_headers).json()
    assert tkt["assigned_queue"] == "Security Operations"
    assert tkt["priority_reason"]

    # 2. Specialists do not invent Northstar VPN or laptop-042 when missing
    conv_sw = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    sw_resp = client.post(
        f"/api/conversations/{conv_sw['conversation_id']}/messages",
        json={"message": "My application crashes on startup every morning"},
        headers=employee_alex_headers,
    )
    assert sw_resp.status_code == 200
    sw_data = sw_resp.json()
    assert sw_data["workflow_status"] == "waiting_for_user"
    assert "northstar vpn" not in sw_data["messages"][-1]["content"].lower()
    assert "laptop-042" not in sw_data["messages"][-1]["content"].lower()

    # 3. Gemini adapter sends x-goog-api-key header (never in URL) and tracks error in System Status
    from app.agents.llm import llm_adapter
    from app.core.config import get_settings

    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaFakeTestKeyForHeaderCheck123456")
    monkeypatch.delenv("LLM_MODEL", raising=False)
    get_settings.cache_clear()

    captured = {}

    class FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": '{"intent":"greeting","category":"unknown","priority":"P4","priority_reason":"Greeting","needs_human":false,"confidence":0.99}'
                                }
                            ]
                        }
                    }
                ]
            }

    class FakeClient:
        def __init__(self, timeout=20):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, headers=None, json=None):
            captured["url"] = url
            captured["headers"] = headers or {}
            return FakeResp()

    import httpx

    monkeypatch.setattr(httpx, "Client", FakeClient)
    try:
        out, used_fb = llm_adapter.generate_text_with_meta(system_prompt="sys", user_prompt="hi")
        assert out is not None
        assert used_fb is False
        assert "?key=" not in captured["url"]
        assert "gemini-3.8-flash" in captured["url"]
        assert captured["headers"].get("x-goog-api-key") == "AIzaFakeTestKeyForHeaderCheck123456"

        # Simulate forced failure -> offline_mode=True and System Status exposes error
        set_force_llm_failure(True)
        conv_err = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
        err_turn = client.post(
            f"/api/conversations/{conv_err['conversation_id']}/messages",
            json={"message": "My VPN stays on Connecting for vpn.northstar.example"},
            headers=employee_alex_headers,
        ).json()
        assert err_turn["messages"][-1]["offline_mode"] is True

        status = client.get("/api/admin/system-status", headers=admin_headers).json()
        assert status["llm_provider"] == "gemini"
        assert status["llm_model"] == "gemini-3.8-flash"
        assert status["llm_last_error"] is not None
    finally:
        set_force_llm_failure(False)
        get_settings.cache_clear()


def test_gemini_rate_limit_rotates_through_text_out_models(monkeypatch) -> None:
    import httpx
    from app.agents.llm import llm_adapter
    from app.core.config import get_settings

    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaFakeKeyRateLimitTest1234567")
    monkeypatch.delenv("LLM_MODEL", raising=False)
    get_settings.cache_clear()
    llm_adapter.clear_error()

    called_models: list[str] = []

    class FakeRateLimitClient:
        def __init__(self, timeout=30):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, headers=None, json=None):
            model_name = url.split("/models/")[1].split(":generateContent")[0]
            called_models.append(model_name)
            req = httpx.Request("POST", url)
            if model_name == "gemini-3.8-flash":
                resp_429 = httpx.Response(429, request=req, text='{"error":{"code":429,"message":"Rate limit exceeded"}}')
                raise httpx.HTTPStatusError("429 Too Many Requests", request=req, response=resp_429)
            if model_name == "gemini-3.5-flash-lite":
                resp_429 = httpx.Response(429, request=req, text='{"error":{"code":429,"message":"Rate limit exceeded"}}')
                raise httpx.HTTPStatusError("429 Too Many Requests", request=req, response=resp_429)

            class OkResp:
                def raise_for_status(self):
                    return None

                def json(self):
                    return {"candidates": [{"content": {"parts": [{"text": "Hello from fallback!"}]}}]}

            return OkResp()

    monkeypatch.setattr(httpx, "Client", FakeRateLimitClient)
    try:
        # 1. First request hits 429 on 3.8-flash & 3.5-flash-lite -> succeeds cleanly on 3.1-flash-lite
        out, fb = llm_adapter.generate_text_with_meta(system_prompt="sys", user_prompt="hello")
        assert out == "Hello from fallback!"
        assert fb is False
        assert llm_adapter.last_model_used == "gemini-3.1-flash-lite"
        assert called_models == ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]

        # 2. Second request skips the cooling-down 429 models and goes straight to healthy 3.1-flash-lite
        called_models.clear()
        out2, fb2 = llm_adapter.generate_text_with_meta(system_prompt="sys", user_prompt="next question")
        assert out2 == "Hello from fallback!"
        assert fb2 is False
        assert called_models == ["gemini-3.1-flash-lite"]
    finally:
        llm_adapter.clear_error()
        get_settings.cache_clear()


def test_hardware_fire_emergency_and_no_fake_checks_on_unknown_device(
    client: TestClient,
    employee_alex_headers: dict,
    admin_headers: dict,
) -> None:
    # 1. Hardware fire emergency escalates immediately to P1 human ticket with safety steps & zero fake device telemetry
    conv_fire = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    cid_fire = conv_fire["conversation_id"]
    r_fire = client.post(
        f"/api/conversations/{cid_fire}/messages",
        json={"message": "oh shit my laptop is on fire"},
        headers=employee_alex_headers,
    )
    assert r_fire.status_code == 200
    fire = r_fire.json()
    assert fire["category"] == "hardware"
    assert fire["urgency"] == "P1"
    assert fire["workflow_status"] == "escalated"
    assert fire["ticket_id"] is not None
    fire_msg = fire["messages"][-1]
    assert fire_msg["diagnostics"] == []
    assert "unplug" in fire_msg["content"].lower()
    assert fire["ticket_id"].lower() in fire_msg["content"].lower()

    # Follow-up device ID in the same thread must preserve P1 and never claim laptop-09 is healthy
    r_follow = client.post(
        f"/api/conversations/{cid_fire}/messages",
        json={"message": "laptop-09"},
        headers=employee_alex_headers,
    )
    assert r_follow.status_code == 200
    follow = r_follow.json()
    assert follow["urgency"] == "P1"
    assert follow["workflow_status"] == "escalated"
    assert "healthy" not in follow["messages"][-1]["content"].lower()

    # 2. Unknown real device (laptop-09) in a normal battery issue MUST NOT claim passed/healthy; must escalate to human
    conv_unknown_dev = client.post("/api/conversations", json={}, headers=employee_alex_headers).json()
    r_dev = client.post(
        f"/api/conversations/{conv_unknown_dev['conversation_id']}/messages",
        json={"message": "My battery is draining fast on laptop-09"},
        headers=employee_alex_headers,
    )
    assert r_dev.status_code == 200
    dev_data = r_dev.json()
    assert dev_data["workflow_status"] == "escalated"
    assert dev_data["ticket_id"] is not None
    dev_msg = dev_data["messages"][-1]
    assert all(d["status"] != "passed" for d in dev_msg["diagnostics"])
    assert any(d["status"] == "inconclusive" for d in dev_msg["diagnostics"])
    assert "89%" not in dev_msg["content"]
    assert "does not have direct remote access" in dev_msg["content"].lower() or "does not have live agent access" in dev_msg["content"].lower() or "escalat" in dev_msg["content"].lower()
