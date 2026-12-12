"""Tests for simulated IT tools, least-privilege scoping, timeouts, and safety."""

import pytest

from app.core.errors import AppError
from app.tools.base import SIM_STATE
from app.tools.registry import execute_readonly_tool


def test_all_four_domains_have_working_simulated_diagnostics() -> None:
    net = execute_readonly_tool("network", "check_dns_resolution", hostname="vpn.northstar.example")
    hw = execute_readonly_tool("hardware", "check_device_health", device_id="laptop-042")
    sw = execute_readonly_tool("software", "check_software_catalogue_approval", app_name="Teams")
    iam = execute_readonly_tool("identity_access", "lookup_account_status", user_email="alex.rivera@northstar.example")

    for res in (net, hw, sw, iam):
        assert res.simulated is True
        assert res.request_id.startswith("SIM-")
        assert res.status == "passed"


def test_specialist_tool_scope_enforcement() -> None:
    with pytest.raises(AppError) as exc_info:
        execute_readonly_tool("network", "lookup_account_status", user_email="alex.rivera@northstar.example")
    assert exc_info.value.code == "TOOL_SCOPE_VIOLATION"


def test_state_changing_tool_cannot_run_as_readonly() -> None:
    with pytest.raises(AppError) as exc_info:
        execute_readonly_tool("network", "reset_vpn_client_profile", device_id="laptop-042")
    assert exc_info.value.code == "APPROVAL_REQUIRED"


def test_tool_timeout_returns_safe_timeout_result() -> None:
    SIM_STATE.forced_timeouts.add("check_dns_resolution")
    res = execute_readonly_tool("network", "check_dns_resolution", hostname="vpn.northstar.example")
    assert res.status == "timeout"
    assert res.simulated is True
