"""Simulated Network Specialist diagnostic and action tools."""

from app.models.schemas import DiagnosticResult, ToolClassification, utc_now_iso
from app.tools.base import SIM_STATE, is_known_simulated_device, make_request_id


def check_internet_connectivity(network_profile: str = "corporate-wlan") -> DiagnosticResult:
    """Simulated read-only check of baseline internet connectivity."""
    offline_profiles = {"offline-test", "airplane-mode", "no-link"}
    is_offline = network_profile.lower().strip() in offline_profiles
    return DiagnosticResult(
        request_id=make_request_id("SIM-NET"),
        tool_name="check_internet_connectivity",
        domain="network",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="failed" if is_offline else "passed",
        summary=(
            f"Simulated internet reachability check failed for profile '{network_profile}'."
            if is_offline
            else f"Simulated internet connectivity verified for profile '{network_profile}' (24 ms RTT)."
        ),
        details={
            "network_profile": network_profile,
            "packet_loss_pct": 100 if is_offline else 0,
            "avg_latency_ms": None if is_offline else 24,
            "simulated": True,
        },
        timestamp=utc_now_iso(),
    )


def check_dns_resolution(hostname: str = "vpn.northstar.example") -> DiagnosticResult:
    """Simulated read-only DNS resolution check."""
    normalized = hostname.lower().strip()
    if "bad-dns" in normalized or normalized == "unreachable-dns.northstar.example":
        return DiagnosticResult(
            request_id=make_request_id("SIM-NET"),
            tool_name="check_dns_resolution",
            domain="network",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="failed",
            summary=f"Simulated DNS lookup failed for '{hostname}' (NXDOMAIN / resolver timeout).",
            details={"hostname": hostname, "resolved_ip": None, "dns_server": "10.20.0.10", "simulated": True},
            timestamp=utc_now_iso(),
        )
    return DiagnosticResult(
        request_id=make_request_id("SIM-NET"),
        tool_name="check_dns_resolution",
        domain="network",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="passed",
        summary=f"Simulated DNS resolved '{hostname}' to 198.51.100.42.",
        details={"hostname": hostname, "resolved_ip": "198.51.100.42", "dns_server": "10.20.0.10", "simulated": True},
        timestamp=utc_now_iso(),
    )


def check_vpn_gateway_reachability(
    gateway: str = "vpn.northstar.example",
    device_id: str = "laptop-042",
) -> DiagnosticResult:
    """Simulated read-only VPN gateway reachability and client tunnel health check."""
    if not is_known_simulated_device(device_id):
        return DiagnosticResult(
            request_id=make_request_id("SIM-NET"),
            tool_name="check_vpn_gateway_reachability",
            domain="network",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="inconclusive",
            summary=(
                f"NEXAURA does not have live agent access to inspect '{device_id}' directly. "
                "Local VPN tunnel telemetry is unavailable and requires human Network Operations review."
            ),
            details={"gateway": gateway, "device_id": device_id, "device_access": False, "simulated": True},
            timestamp=utc_now_iso(),
        )
    key = f"{device_id}:{gateway}".lower()
    if "down" in gateway.lower() or "gw-down" in device_id.lower() or "reset_vpn_client_profile:fail" in SIM_STATE.forced_failures:
        return DiagnosticResult(
            request_id=make_request_id("SIM-NET"),
            tool_name="check_vpn_gateway_reachability",
            domain="network",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="failed",
            summary=f"Simulated VPN gateway '{gateway}' is unreachable from '{device_id}' (TLS handshake timeout on UDP/443).",
            details={"gateway": gateway, "device_id": device_id, "tls_handshake": "timeout", "simulated": True},
            timestamp=utc_now_iso(),
        )

    if key in SIM_STATE.vpn_profiles_reset:
        return DiagnosticResult(
            request_id=make_request_id("SIM-NET"),
            tool_name="check_vpn_gateway_reachability",
            domain="network",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="passed",
            summary=f"Simulated VPN gateway '{gateway}' reachable from '{device_id}' after profile refresh (tunnel healthy).",
            details={"gateway": gateway, "device_id": device_id, "tunnel_state": "connected", "simulated": True},
            timestamp=utc_now_iso(),
        )

    # Default demo scenario: stale local VPN profile needs an approved profile reset
    return DiagnosticResult(
        request_id=make_request_id("SIM-NET"),
        tool_name="check_vpn_gateway_reachability",
        domain="network",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="failed",
        summary=f"Simulated VPN gateway '{gateway}' reachable over TCP, but '{device_id}' has a stale client tunnel profile causing 'Connecting' loop.",
        details={
            "gateway": gateway,
            "device_id": device_id,
            "gateway_tcp_reachable": True,
            "client_profile_state": "stale_certificate_cache",
            "simulated": True,
        },
        timestamp=utc_now_iso(),
    )


def reset_vpn_client_profile(
    device_id: str = "laptop-042",
    gateway: str = "vpn.northstar.example",
) -> DiagnosticResult:
    """Simulated state-changing action: resets the cached simulated VPN profile."""
    key = f"{device_id}:{gateway}".lower()
    if "fail" in device_id.lower() or "reset_vpn_client_profile" in SIM_STATE.forced_failures:
        return DiagnosticResult(
            request_id=make_request_id("SIM-NET"),
            tool_name="reset_vpn_client_profile",
            domain="network",
            classification=ToolClassification.STATE_CHANGING,
            simulated=True,
            status="failed",
            summary=f"Simulated VPN profile reset failed for '{device_id}' (simulated policy lock).",
            details={"device_id": device_id, "gateway": gateway, "simulated": True},
            timestamp=utc_now_iso(),
        )

    SIM_STATE.vpn_profiles_reset.add(key)
    return DiagnosticResult(
        request_id=make_request_id("SIM-NET"),
        tool_name="reset_vpn_client_profile",
        domain="network",
        classification=ToolClassification.STATE_CHANGING,
        simulated=True,
        status="passed",
        summary=f"Simulated VPN client profile refreshed for '{device_id}' targeting '{gateway}'. Verification required.",
        details={"device_id": device_id, "gateway": gateway, "profile_refreshed": True, "simulated": True},
        timestamp=utc_now_iso(),
    )
