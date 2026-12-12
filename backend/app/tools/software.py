"""Simulated Software Specialist diagnostic and action tools."""

from app.models.schemas import DiagnosticResult, ToolClassification, utc_now_iso
from app.tools.base import SIM_STATE, is_known_simulated_device, make_request_id

APPROVED_CATALOGUE = {
    "northstar vpn": {"approved": True, "latest_version": "4.8.2"},
    "vpn": {"approved": True, "latest_version": "4.8.2"},
    "teams": {"approved": True, "latest_version": "24.215.1"},
    "outlook": {"approved": True, "latest_version": "16.89"},
    "slack": {"approved": True, "latest_version": "4.40.1"},
    "vs code": {"approved": True, "latest_version": "1.96.0"},
}


def check_software_catalogue_approval(app_name: str) -> DiagnosticResult:
    """Simulated read-only lookup in the fictional approved software catalogue."""
    normalized = app_name.lower().strip()
    entry = next((v for k, v in APPROVED_CATALOGUE.items() if k in normalized), None)
    if not entry:
        return DiagnosticResult(
            request_id=make_request_id("SIM-SW"),
            tool_name="check_software_catalogue_approval",
            domain="software",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="failed",
            summary=f"Simulated catalogue check: '{app_name}' is not listed in the approved software catalogue.",
            details={"app_name": app_name, "approved": False, "simulated": True},
            timestamp=utc_now_iso(),
        )
    return DiagnosticResult(
        request_id=make_request_id("SIM-SW"),
        tool_name="check_software_catalogue_approval",
        domain="software",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="passed",
        summary=f"Simulated catalogue check: '{app_name}' is approved (latest version {entry['latest_version']}).",
        details={"app_name": app_name, "approved": True, "latest_version": entry["latest_version"], "simulated": True},
        timestamp=utc_now_iso(),
    )


def check_application_status(app_name: str = "Northstar VPN", device_id: str = "laptop-042") -> DiagnosticResult:
    """Simulated read-only check of application process and launch status."""
    if not is_known_simulated_device(device_id):
        return DiagnosticResult(
            request_id=make_request_id("SIM-SW"),
            tool_name="check_application_status",
            domain="software",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="inconclusive",
            summary=(
                f"NEXAURA does not have live agent access to inspect '{device_id}' directly. "
                f"Process state for '{app_name}' is unavailable and requires human IT engineer review."
            ),
            details={"app_name": app_name, "device_id": device_id, "device_access": False, "simulated": True},
            timestamp=utc_now_iso(),
        )
    key = f"{device_id}:{app_name}".lower()
    if key in SIM_STATE.restarted_apps or key in SIM_STATE.cleared_caches:
        return DiagnosticResult(
            request_id=make_request_id("SIM-SW"),
            tool_name="check_application_status",
            domain="software",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="passed",
            summary=f"Simulated application '{app_name}' on '{device_id}' is running cleanly with healthy cache.",
            details={"app_name": app_name, "device_id": device_id, "process_state": "running", "simulated": True},
            timestamp=utc_now_iso(),
        )
    if "crash" in app_name.lower() or "corrupt" in device_id.lower():
        return DiagnosticResult(
            request_id=make_request_id("SIM-SW"),
            tool_name="check_application_status",
            domain="software",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="failed",
            summary=f"Simulated application '{app_name}' on '{device_id}' crashed on startup (corrupt local cache detected).",
            details={"app_name": app_name, "device_id": device_id, "process_state": "crashed", "error_code": "ERR_CACHE_LOCK", "simulated": True},
            timestamp=utc_now_iso(),
        )
    return DiagnosticResult(
        request_id=make_request_id("SIM-SW"),
        tool_name="check_application_status",
        domain="software",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="failed",
        summary=f"Simulated application '{app_name}' on '{device_id}' is stuck in a background hang state.",
        details={"app_name": app_name, "device_id": device_id, "process_state": "not_responding", "error_code": "ERR_PROC_HANG", "simulated": True},
        timestamp=utc_now_iso(),
    )


def check_application_logs(app_name: str = "Northstar VPN", device_id: str = "laptop-042") -> DiagnosticResult:
    """Simulated read-only application diagnostic log inspection."""
    if not is_known_simulated_device(device_id):
        return DiagnosticResult(
            request_id=make_request_id("SIM-SW"),
            tool_name="check_application_logs",
            domain="software",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="inconclusive",
            summary=(
                f"NEXAURA does not have live agent access to inspect logs on '{device_id}' directly."
            ),
            details={"app_name": app_name, "device_id": device_id, "device_access": False, "simulated": True},
            timestamp=utc_now_iso(),
        )
    return DiagnosticResult(
        request_id=make_request_id("SIM-SW"),
        tool_name="check_application_logs",
        domain="software",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="passed",
        summary=f"Simulated log summary for '{app_name}' on '{device_id}': found stale lockfile / cache entry.",
        details={"app_name": app_name, "device_id": device_id, "last_error": "ERR_CACHE_LOCK", "simulated": True},
        timestamp=utc_now_iso(),
    )


def restart_application_service(app_name: str = "Northstar VPN", device_id: str = "laptop-042") -> DiagnosticResult:
    """Simulated state-changing action: restarts the simulated application background service."""
    key = f"{device_id}:{app_name}".lower()
    if "fail" in device_id.lower() or "restart_application_service" in SIM_STATE.forced_failures:
        return DiagnosticResult(
            request_id=make_request_id("SIM-SW"),
            tool_name="restart_application_service",
            domain="software",
            classification=ToolClassification.STATE_CHANGING,
            simulated=True,
            status="failed",
            summary=f"Simulated service restart failed for '{app_name}' on '{device_id}'.",
            details={"app_name": app_name, "device_id": device_id, "simulated": True},
            timestamp=utc_now_iso(),
        )
    SIM_STATE.restarted_apps.add(key)
    return DiagnosticResult(
        request_id=make_request_id("SIM-SW"),
        tool_name="restart_application_service",
        domain="software",
        classification=ToolClassification.STATE_CHANGING,
        simulated=True,
        status="passed",
        summary=f"Simulated service restart completed for '{app_name}' on '{device_id}'. Verification required.",
        details={"app_name": app_name, "device_id": device_id, "restarted": True, "simulated": True},
        timestamp=utc_now_iso(),
    )


def clear_application_cache(app_name: str = "Northstar VPN", device_id: str = "laptop-042") -> DiagnosticResult:
    """Simulated state-changing action: clears the simulated application cache."""
    key = f"{device_id}:{app_name}".lower()
    if "fail" in device_id.lower() or "clear_application_cache" in SIM_STATE.forced_failures:
        return DiagnosticResult(
            request_id=make_request_id("SIM-SW"),
            tool_name="clear_application_cache",
            domain="software",
            classification=ToolClassification.STATE_CHANGING,
            simulated=True,
            status="failed",
            summary=f"Simulated cache clear failed for '{app_name}' on '{device_id}'.",
            details={"app_name": app_name, "device_id": device_id, "simulated": True},
            timestamp=utc_now_iso(),
        )
    SIM_STATE.cleared_caches.add(key)
    return DiagnosticResult(
        request_id=make_request_id("SIM-SW"),
        tool_name="clear_application_cache",
        domain="software",
        classification=ToolClassification.STATE_CHANGING,
        simulated=True,
        status="passed",
        summary=f"Simulated application cache cleared for '{app_name}' on '{device_id}'. Verification required.",
        details={"app_name": app_name, "device_id": device_id, "cache_cleared": True, "simulated": True},
        timestamp=utc_now_iso(),
    )
