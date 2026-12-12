"""Simulated Hardware Specialist diagnostic and action tools."""

from app.models.schemas import DiagnosticResult, ToolClassification, utc_now_iso
from app.tools.base import (
    SIM_STATE,
    is_known_simulated_device,
    is_known_simulated_printer,
    make_request_id,
)


def _no_device_access_result(tool_name: str, target_id: str) -> DiagnosticResult:
    return DiagnosticResult(
        request_id=make_request_id("SIM-HW"),
        tool_name=tool_name,
        domain="hardware",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="inconclusive",
        summary=(
            f"NEXAURA does not have live agent access to inspect '{target_id}' directly. "
            "Hardware telemetry is unavailable and requires human IT engineer review."
        ),
        details={"device_id": target_id, "device_access": False, "simulated": True},
        timestamp=utc_now_iso(),
    )


def check_device_health(device_id: str = "laptop-042") -> DiagnosticResult:
    """Simulated read-only laptop/device hardware health check."""
    if not is_known_simulated_device(device_id):
        return _no_device_access_result("check_device_health", device_id)
    if "fault" in device_id.lower():
        return DiagnosticResult(
            request_id=make_request_id("SIM-HW"),
            tool_name="check_device_health",
            domain="hardware",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="failed",
            summary=f"Simulated device health check detected hardware controller fault on '{device_id}'.",
            details={"device_id": device_id, "thermal_status": "normal", "usb_bus": "controller_fault", "simulated": True},
            timestamp=utc_now_iso(),
        )
    return DiagnosticResult(
        request_id=make_request_id("SIM-HW"),
        tool_name="check_device_health",
        domain="hardware",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="passed",
        summary=f"Simulated device '{device_id}' core hardware telemetry is healthy.",
        details={"device_id": device_id, "thermal_status": "normal", "memory_health": "ok", "simulated": True},
        timestamp=utc_now_iso(),
    )


def check_camera_mic_permissions(device_id: str = "laptop-042", application: str = "Teams") -> DiagnosticResult:
    """Simulated read-only check of camera/microphone availability and app permissions."""
    if not is_known_simulated_device(device_id):
        return _no_device_access_result("check_camera_mic_permissions", device_id)
    if "blocked" in device_id.lower() or "camera-fail" in device_id.lower():
        return DiagnosticResult(
            request_id=make_request_id("SIM-HW"),
            tool_name="check_camera_mic_permissions",
            domain="hardware",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="failed",
            summary=f"Simulated camera/microphone permission for '{application}' on '{device_id}' is blocked by OS privacy policy.",
            details={
                "device_id": device_id,
                "application": application,
                "camera_detected": True,
                "mic_detected": True,
                "app_permission": "denied",
                "simulated": True,
            },
            timestamp=utc_now_iso(),
        )
    return DiagnosticResult(
        request_id=make_request_id("SIM-HW"),
        tool_name="check_camera_mic_permissions",
        domain="hardware",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="failed",
        summary=f"Simulated camera detected on '{device_id}', but privacy shutter / permission toggle is disabled for '{application}'.",
        details={
            "device_id": device_id,
            "application": application,
            "camera_detected": True,
            "app_permission": "prompt_needed",
            "simulated": True,
        },
        timestamp=utc_now_iso(),
    )


def check_printer_queue_status(printer_id: str = "printer-3f-west") -> DiagnosticResult:
    """Simulated read-only check of enterprise printer availability and spooler queue."""
    if not is_known_simulated_printer(printer_id):
        return _no_device_access_result("check_printer_queue_status", printer_id)
    key = printer_id.lower().strip()
    if "offline" in key:
        return DiagnosticResult(
            request_id=make_request_id("SIM-HW"),
            tool_name="check_printer_queue_status",
            domain="hardware",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="failed",
            summary=f"Simulated printer '{printer_id}' is offline and unreachable on print server.",
            details={"printer_id": printer_id, "online": False, "queued_jobs": 4, "simulated": True},
            timestamp=utc_now_iso(),
        )
    if key in SIM_STATE.printer_queues_cleared:
        return DiagnosticResult(
            request_id=make_request_id("SIM-HW"),
            tool_name="check_printer_queue_status",
            domain="hardware",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="passed",
            summary=f"Simulated printer '{printer_id}' is online with an empty, healthy spooler queue.",
            details={"printer_id": printer_id, "online": True, "queued_jobs": 0, "stalled_jobs": 0, "simulated": True},
            timestamp=utc_now_iso(),
        )
    return DiagnosticResult(
        request_id=make_request_id("SIM-HW"),
        tool_name="check_printer_queue_status",
        domain="hardware",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="failed",
        summary=f"Simulated printer '{printer_id}' is online, but 1 stalled print job is blocking the queue.",
        details={"printer_id": printer_id, "online": True, "queued_jobs": 2, "stalled_jobs": 1, "simulated": True},
        timestamp=utc_now_iso(),
    )


def check_battery_power_status(device_id: str = "laptop-042") -> DiagnosticResult:
    """Simulated read-only battery and charger status check."""
    if not is_known_simulated_device(device_id):
        return _no_device_access_result("check_battery_power_status", device_id)
    degraded = "battery" in device_id.lower()
    return DiagnosticResult(
        request_id=make_request_id("SIM-HW"),
        tool_name="check_battery_power_status",
        domain="hardware",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="failed" if degraded else "passed",
        summary=(
            f"Simulated battery telemetry on '{device_id}' shows degraded cell capacity (41%)."
            if degraded
            else f"Simulated battery health on '{device_id}' is normal (89% capacity, AC adapter connected)."
        ),
        details={
            "device_id": device_id,
            "capacity_pct": 41 if degraded else 89,
            "ac_connected": True,
            "simulated": True,
        },
        timestamp=utc_now_iso(),
    )


def reset_printer_spooler_queue(printer_id: str = "printer-3f-west") -> DiagnosticResult:
    """Simulated state-changing action: clears stalled jobs on a simulated print queue."""
    key = printer_id.lower().strip()
    if "offline" in key or "reset_printer_spooler_queue" in SIM_STATE.forced_failures:
        return DiagnosticResult(
            request_id=make_request_id("SIM-HW"),
            tool_name="reset_printer_spooler_queue",
            domain="hardware",
            classification=ToolClassification.STATE_CHANGING,
            simulated=True,
            status="failed",
            summary=f"Simulated print spooler reset could not complete because '{printer_id}' is offline.",
            details={"printer_id": printer_id, "simulated": True},
            timestamp=utc_now_iso(),
        )
    SIM_STATE.printer_queues_cleared.add(key)
    return DiagnosticResult(
        request_id=make_request_id("SIM-HW"),
        tool_name="reset_printer_spooler_queue",
        domain="hardware",
        classification=ToolClassification.STATE_CHANGING,
        simulated=True,
        status="passed",
        summary=f"Simulated stalled jobs cleared from print queue '{printer_id}'. Verification required.",
        details={"printer_id": printer_id, "cleared_stalled_jobs": 1, "simulated": True},
        timestamp=utc_now_iso(),
    )
