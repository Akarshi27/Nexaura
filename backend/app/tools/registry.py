"""Domain-scoped simulated tool registry enforcing least privilege."""

from typing import Any, Dict, List

from app.core.errors import AppError
from app.models.schemas import DiagnosticResult, ToolClassification
from app.tools import hardware, identity, network, software
from app.tools.base import ToolSpec, run_tool_with_timeout

TOOL_REGISTRY: Dict[str, ToolSpec] = {
    # Network
    "check_internet_connectivity": ToolSpec(
        name="check_internet_connectivity",
        domain="network",
        classification=ToolClassification.READ_ONLY,
        description="Check simulated internet connectivity for the current network profile.",
        handler=network.check_internet_connectivity,
    ),
    "check_dns_resolution": ToolSpec(
        name="check_dns_resolution",
        domain="network",
        classification=ToolClassification.READ_ONLY,
        description="Check simulated DNS resolution for an internal hostname.",
        handler=network.check_dns_resolution,
    ),
    "check_vpn_gateway_reachability": ToolSpec(
        name="check_vpn_gateway_reachability",
        domain="network",
        classification=ToolClassification.READ_ONLY,
        description="Check simulated VPN gateway reachability and tunnel health.",
        handler=network.check_vpn_gateway_reachability,
    ),
    "reset_vpn_client_profile": ToolSpec(
        name="reset_vpn_client_profile",
        domain="network",
        classification=ToolClassification.STATE_CHANGING,
        description="Reset cached simulated VPN client profile on the user's demo device.",
        handler=network.reset_vpn_client_profile,
        impact_template="Refreshes the simulated VPN profile cache on the target demo device.",
    ),
    # Hardware
    "check_device_health": ToolSpec(
        name="check_device_health",
        domain="hardware",
        classification=ToolClassification.READ_ONLY,
        description="Check simulated device telemetry and controller health.",
        handler=hardware.check_device_health,
    ),
    "check_camera_mic_permissions": ToolSpec(
        name="check_camera_mic_permissions",
        domain="hardware",
        classification=ToolClassification.READ_ONLY,
        description="Check simulated camera/microphone device detection and app permissions.",
        handler=hardware.check_camera_mic_permissions,
    ),
    "check_printer_queue_status": ToolSpec(
        name="check_printer_queue_status",
        domain="hardware",
        classification=ToolClassification.READ_ONLY,
        description="Check simulated printer availability and spooler queue state.",
        handler=hardware.check_printer_queue_status,
    ),
    "check_battery_power_status": ToolSpec(
        name="check_battery_power_status",
        domain="hardware",
        classification=ToolClassification.READ_ONLY,
        description="Check simulated battery capacity and AC adapter status.",
        handler=hardware.check_battery_power_status,
    ),
    "reset_printer_spooler_queue": ToolSpec(
        name="reset_printer_spooler_queue",
        domain="hardware",
        classification=ToolClassification.STATE_CHANGING,
        description="Clear stalled print jobs from the simulated printer spooler queue.",
        handler=hardware.reset_printer_spooler_queue,
        impact_template="Clears stalled jobs from the simulated print queue only.",
    ),
    # Software
    "check_software_catalogue_approval": ToolSpec(
        name="check_software_catalogue_approval",
        domain="software",
        classification=ToolClassification.READ_ONLY,
        description="Check whether an application is approved in the fictional software catalogue.",
        handler=software.check_software_catalogue_approval,
    ),
    "check_application_status": ToolSpec(
        name="check_application_status",
        domain="software",
        classification=ToolClassification.READ_ONLY,
        description="Check simulated process state and startup errors for an application.",
        handler=software.check_application_status,
    ),
    "check_application_logs": ToolSpec(
        name="check_application_logs",
        domain="software",
        classification=ToolClassification.READ_ONLY,
        description="Inspect simulated application diagnostic logs.",
        handler=software.check_application_logs,
    ),
    "restart_application_service": ToolSpec(
        name="restart_application_service",
        domain="software",
        classification=ToolClassification.STATE_CHANGING,
        description="Restart a simulated hung application background service.",
        handler=software.restart_application_service,
        impact_template="Restarts the simulated background service for the specified application.",
    ),
    "clear_application_cache": ToolSpec(
        name="clear_application_cache",
        domain="software",
        classification=ToolClassification.STATE_CHANGING,
        description="Clear simulated corrupted cache files for an application.",
        handler=software.clear_application_cache,
        impact_template="Clears simulated temporary application cache on the demo device.",
    ),
    # Identity & Access
    "lookup_account_status": ToolSpec(
        name="lookup_account_status",
        domain="identity_access",
        classification=ToolClassification.READ_ONLY,
        description="Look up simulated directory account status.",
        handler=identity.lookup_account_status,
    ),
    "check_resource_entitlement": ToolSpec(
        name="check_resource_entitlement",
        domain="identity_access",
        classification=ToolClassification.READ_ONLY,
        description="Check simulated user entitlement for an enterprise resource.",
        handler=identity.check_resource_entitlement,
    ),
    "check_mfa_enrollment_status": ToolSpec(
        name="check_mfa_enrollment_status",
        domain="identity_access",
        classification=ToolClassification.READ_ONLY,
        description="Check simulated MFA enrollment status (never accesses secrets/codes).",
        handler=identity.check_mfa_enrollment_status,
    ),
    "request_access_entitlement_sync": ToolSpec(
        name="request_access_entitlement_sync",
        domain="identity_access",
        classification=ToolClassification.STATE_CHANGING,
        description="Perform a simulated directory entitlement group sync for a standard resource.",
        handler=identity.request_access_entitlement_sync,
        impact_template="Refreshes simulated directory group entitlement for the requested resource.",
    ),
}


def get_allowed_tools_for_domain(domain: str) -> List[str]:
    """Return tool names scoped strictly to the given specialist domain."""
    return [name for name, spec in TOOL_REGISTRY.items() if spec.domain == domain]


def get_tool_spec(tool_name: str) -> ToolSpec:
    spec = TOOL_REGISTRY.get(tool_name)
    if not spec:
        raise AppError(400, "UNKNOWN_TOOL", f"Unknown tool '{tool_name}'.")
    return spec


def execute_readonly_tool(agent_domain: str, tool_name: str, **kwargs: Any) -> DiagnosticResult:
    """Execute a read-only tool, enforcing both domain scope and read-only policy."""
    spec = get_tool_spec(tool_name)
    if spec.domain != agent_domain:
        raise AppError(
            403,
            "TOOL_SCOPE_VIOLATION",
            f"Agent domain '{agent_domain}' is not permitted to invoke '{tool_name}' ({spec.domain}).",
        )
    if spec.classification != ToolClassification.READ_ONLY:
        raise AppError(
            403,
            "APPROVAL_REQUIRED",
            f"State-changing action '{tool_name}' cannot execute without explicit user approval.",
        )
    return run_tool_with_timeout(
        spec.handler,
        _domain=spec.domain,
        _classification=spec.classification,
        **kwargs,
    )


def execute_approved_state_changing_tool(tool_name: str, **kwargs: Any) -> DiagnosticResult:
    """Execute a state-changing tool ONLY after approval service validation."""
    spec = get_tool_spec(tool_name)
    return run_tool_with_timeout(
        spec.handler,
        _domain=spec.domain,
        _classification=spec.classification,
        **kwargs,
    )
