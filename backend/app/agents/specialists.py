"""Domain-specialized IT agents with explicit system prompts, typed contracts, and scoped tools."""

import re
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.models.schemas import DiagnosticResult
from app.services.audit import record_audit_event
from app.tools.registry import execute_readonly_tool, get_allowed_tools_for_domain


class SpecialistFinding(BaseModel):
    """Structured output contract returned by every specialist agent."""

    domain: str
    specialist_name: str
    summary: str
    steps: List[str] = Field(default_factory=list)
    diagnostics: List[DiagnosticResult] = Field(default_factory=list)
    proposed_action: Optional[str] = None
    proposed_action_params: Dict[str, Any] = Field(default_factory=dict)
    proposed_action_reason: Optional[str] = None
    needs_escalation: bool = False
    escalation_reason: Optional[str] = None
    needs_clarification: bool = False
    clarification_question: Optional[str] = None
    authorization_blocked: bool = False


def _extract_device_id(text: str) -> Optional[str]:
    match = re.search(r"\b(laptop-[a-z0-9-]+|desktop-[a-z0-9-]+|pc-[a-z0-9-]+|ws-[a-z0-9-]+)\b", text, re.IGNORECASE)
    return match.group(1).lower() if match else None


def _extract_printer_id(text: str) -> Optional[str]:
    match = re.search(r"\b(printer-[a-z0-9-]+)\b", text, re.IGNORECASE)
    return match.group(1).lower() if match else None


def _extract_hostname(text: str, passages: Optional[List[Any]] = None) -> Optional[str]:
    match = re.search(r"\b([a-z0-9-]+\.northstar\.example)\b", text, re.IGNORECASE)
    if match:
        return match.group(1).lower()
    if passages:
        for p in passages:
            scope_val = p.scope.value if hasattr(p, "scope") and hasattr(p.scope, "value") else (p.get("scope") if isinstance(p, dict) else getattr(p, "scope", ""))
            body = p.text if hasattr(p, "text") else (p.get("text", "") if isinstance(p, dict) else getattr(p, "excerpt", ""))
            if scope_val == "conversation" and body:
                src_match = re.search(r"\b([a-z0-9-]+\.northstar\.example)\b", body, re.IGNORECASE)
                if src_match:
                    return src_match.group(1).lower()
    return None


def _extract_app_name(text: str) -> Optional[str]:
    lower = text.lower()
    explicit = [
        ("northstar vpn", "Northstar VPN"),
        ("teams", "Teams"),
        ("outlook", "Outlook"),
        ("slack", "Slack"),
        ("vs code", "VS Code"),
        ("vscode", "VS Code"),
        ("chrome", "Chrome"),
        ("edge", "Edge"),
        ("zoom", "Zoom"),
        ("onedrive", "OneDrive"),
        ("photoshop", "Photoshop"),
        ("blender", "Blender"),
        ("excel", "Excel"),
        ("word", "Word"),
    ]
    for needle, display in explicit:
        if re.search(rf"\b{re.escape(needle)}\b", lower):
            return display
    if re.search(r"\bvpn\b", lower) and any(k in lower for k in ["app", "application", "client", "open", "launch", "crash", "install"]):
        return "Northstar VPN"
    return None


def _extract_resource_name(text: str) -> Optional[str]:
    lower = text.lower()
    for res in ["payroll-restricted", "hr-portal", "finance-erp", "vpn", "teams", "slack", "jira", "confluence"]:
        if res in lower:
            return res
    if re.search(r"\bhr\b", lower):
        return "hr-portal"
    if "payroll" in lower:
        return "payroll-restricted"
    if "finance" in lower:
        return "finance-erp"
    return None


HARDWARE_SAFETY_OR_PHYSICAL_RE = re.compile(
    r"(?i)\b(on\s+fire|catch(?:ing)?\s+fire|caught\s+fire|\bfire\b|smoke|smoking|sparks?|sparking|"
    r"burning\s+(?:smell|odor|plastic|battery)|melted|melting|swollen\s+battery|bulging\s+battery|"
    r"explod(?:e|ing|ed)|electric\s+shock|electrocuted|burnt|liquid\s+spill|"
    r"spilled\s+(?:water|coffee|tea|drink|liquid)|water\s+damage|wet\s+laptop|"
    r"cracked\s+screen|shattered\s+screen|broken\s+(?:hinge|chassis|keyboard|port|screen)|dropped\s+(?:my\s+)?laptop)\b"
)


def _device_access_unavailable_finding(
    *,
    domain: str,
    specialist_name: str,
    target_id: str,
    diags: List[DiagnosticResult],
) -> SpecialistFinding:
    reason = f"NEXAURA does not have live agent access to inspect '{target_id}' directly."
    return SpecialistFinding(
        domain=domain,
        specialist_name=specialist_name,
        summary=(
            f"NEXAURA does not have direct remote access to inspect '{target_id}', so no live device tests could be run. "
            "Escalating this issue to a human IT engineer for direct inspection."
        ),
        steps=[
            f"Do not rely on remote checks for '{target_id}' because NEXAURA lacks live agent access.",
            "Track the escalated support ticket so an IT engineer can inspect the device directly.",
        ],
        diagnostics=diags,
        needs_escalation=True,
        escalation_reason=reason,
    )


class NetworkSpecialistAgent:
    domain = "network"
    specialist_name = "Network Specialist Agent"
    system_prompt = (
        "You are the NEXAURA Network Specialist Agent. You investigate Wi-Fi, VPN, DNS, and gateway issues "
        "using only your scoped simulated network tools. Never ask for passwords or MFA codes."
    )

    def run(self, user_message: str, sources: List[Any], context_text: str = "", **_: Any) -> SpecialistFinding:
        allowed = set(get_allowed_tools_for_domain(self.domain))
        combined = f"{context_text}\n{user_message}".strip()
        device_id = _extract_device_id(combined)
        hostname = _extract_hostname(combined, sources)
        if not hostname and "vpn" in combined.lower() and device_id:
            hostname = "vpn.northstar.example"
        profile = "offline-test" if "offline" in combined.lower() or "no internet" in combined.lower() else "corporate-wlan"

        diags: List[DiagnosticResult] = []
        if "check_internet_connectivity" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_internet_connectivity", network_profile=profile))

        internet_ok = diags[0].status == "passed" if diags else True
        if not internet_ok:
            summary = (
                f"Simulated network checks indicate baseline internet connectivity failed for profile '{profile}'. "
                "Verify local Wi-Fi association or switch to a known working network before retrying VPN."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=summary,
                steps=["Confirm Wi-Fi is connected to corporate or home internet.", "Test opening an external site before retrying VPN."],
                diagnostics=diags,
                needs_escalation=True,
                escalation_reason="Simulated baseline internet connectivity failed.",
            )

        if not hostname or not device_id:
            missing_parts = []
            if not device_id:
                missing_parts.append("your device ID (for example laptop-042)")
            if not hostname:
                missing_parts.append("the target hostname or VPN gateway (for example vpn.northstar.example)")
            question = f"Simulated baseline internet connectivity passed. Before I run targeted DNS or VPN gateway diagnostics, could you share {' and '.join(missing_parts)}?"
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=question,
                steps=["Reply with your device ID and target hostname so I can run the scoped network checks."],
                diagnostics=diags,
                needs_clarification=True,
                clarification_question=question,
            )

        if "check_dns_resolution" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_dns_resolution", hostname=hostname))
        if "check_vpn_gateway_reachability" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_vpn_gateway_reachability", gateway=hostname, device_id=device_id))

        dns_ok = diags[1].status == "passed"
        gw_diag = diags[2]

        if gw_diag.status == "inconclusive":
            return _device_access_unavailable_finding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                target_id=device_id,
                diags=diags,
            )

        if not dns_ok:
            summary = (
                f"Simulated internet is reachable, but DNS resolution failed for '{hostname}'. "
                "This requires Network Operations review."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=summary,
                steps=["Record DNS failure details for Network Operations."],
                diagnostics=diags,
                needs_escalation=True,
                escalation_reason=f"Simulated DNS resolution failed for {hostname}.",
            )

        if gw_diag.details.get("client_profile_state") == "stale_certificate_cache":
            fallback = (
                f"Simulated diagnostics show baseline internet and DNS resolution for '{hostname}' passed, "
                f"while '{device_id}' has a stale local VPN client profile causing the connection loop. "
                "I can run a simulated VPN client profile reset if you approve it."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=fallback,
                steps=[
                    "Review simulated diagnostic findings.",
                    "Approve or reject the proposed simulated VPN profile reset.",
                    "Wait for post-action verification before concluding resolution.",
                ],
                diagnostics=diags,
                proposed_action="reset_vpn_client_profile",
                proposed_action_params={"device_id": device_id, "gateway": hostname},
                proposed_action_reason="Stale simulated VPN certificate cache detected on the device.",
            )

        if gw_diag.status == "passed":
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=f"Simulated internet, DNS, and VPN gateway reachability checks for '{hostname}' on '{device_id}' all passed.",
                steps=["Confirm whether your internal resource loads now."],
                diagnostics=diags,
            )

        return SpecialistFinding(
            domain=self.domain,
            specialist_name=self.specialist_name,
            summary=(
                f"Simulated internet and DNS passed, but VPN gateway '{hostname}' is unreachable from '{device_id}'. "
                "Escalating to Network Operations with diagnostic evidence."
            ),
            steps=["Escalate gateway timeout evidence to Network Operations."],
            diagnostics=diags,
            needs_escalation=True,
            escalation_reason=gw_diag.summary,
        )


class HardwareSpecialistAgent:
    domain = "hardware"
    specialist_name = "Hardware Specialist Agent"
    system_prompt = (
        "You are the NEXAURA Hardware Specialist Agent. You diagnose simulated laptop, battery, camera, "
        "microphone, and printer issues using only scoped simulated hardware checks."
    )

    def run(self, user_message: str, sources: List[Any], context_text: str = "", **_: Any) -> SpecialistFinding:
        allowed = set(get_allowed_tools_for_domain(self.domain))
        combined = f"{context_text}\n{user_message}".strip()
        lower = combined.lower()
        if HARDWARE_SAFETY_OR_PHYSICAL_RE.search(combined):
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=(
                    "Physical hardware hazard or physical damage cannot be diagnosed remotely. "
                    "Unplug the device immediately if safe, keep it powered off, and escalate to human IT support right away."
                ),
                steps=[
                    "Unplug power/charger immediately if safe and do not turn the device on.",
                    "If there is fire, smoke, sparks, or a burning smell, move away and alert building/fire safety immediately.",
                    "Wait for an End User Computing engineer to inspect or replace the hardware.",
                ],
                diagnostics=[],
                needs_escalation=True,
                escalation_reason="Physical hardware hazard or damage requires immediate human inspection.",
            )

        device_id = _extract_device_id(combined)
        diags: List[DiagnosticResult] = []

        if "printer" in lower or "print" in lower:
            printer_id = _extract_printer_id(combined)
            if not printer_id:
                question = "Which printer ID are you trying to print to (for example printer-3f-west)?"
                return SpecialistFinding(
                    domain=self.domain,
                    specialist_name=self.specialist_name,
                    summary=question,
                    steps=["Provide the printer ID from the printer label or print dialog."],
                    needs_clarification=True,
                    clarification_question=question,
                )
            if "check_printer_queue_status" in allowed:
                diags.append(execute_readonly_tool(self.domain, "check_printer_queue_status", printer_id=printer_id))
            p_diag = diags[0]
            if p_diag.status == "inconclusive":
                return _device_access_unavailable_finding(
                    domain=self.domain,
                    specialist_name=self.specialist_name,
                    target_id=printer_id,
                    diags=diags,
                )
            if p_diag.details.get("online") and p_diag.details.get("stalled_jobs", 0) > 0:
                fallback = (
                    f"Simulated printer check shows '{printer_id}' is online, but 1 stalled print job is blocking the queue. "
                    "Approve the simulated print spooler reset to clear the stalled job and verify queue health."
                )
                return SpecialistFinding(
                    domain=self.domain,
                    specialist_name=self.specialist_name,
                    summary=fallback,
                    steps=["Approve the simulated print spooler queue reset.", "Verify queue count drops to zero."],
                    diagnostics=diags,
                    proposed_action="reset_printer_spooler_queue",
                    proposed_action_params={"printer_id": printer_id},
                    proposed_action_reason="Stalled print job detected on online simulated printer queue.",
                )
            if p_diag.status == "passed":
                return SpecialistFinding(
                    domain=self.domain,
                    specialist_name=self.specialist_name,
                    summary=f"Simulated printer '{printer_id}' is online and healthy with no stalled jobs.",
                    steps=["Re-submit your test print job to verify output."],
                    diagnostics=diags,
                )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=f"Simulated printer '{printer_id}' is offline and unreachable. Creating a support ticket for End User Computing.",
                steps=["Switch to an alternate floor printer if urgent.", "Track the support ticket for hardware dispatch."],
                diagnostics=diags,
                needs_escalation=True,
                escalation_reason=p_diag.summary,
            )

        if "camera" in lower or "webcam" in lower or "mic" in lower or "audio" in lower:
            app_name = _extract_app_name(combined)
            if not device_id or not app_name:
                missing = []
                if not device_id:
                    missing.append("your device ID (for example laptop-042)")
                if not app_name:
                    missing.append("which application is affected (for example Teams or Zoom)")
                question = f"Could you share {' and '.join(missing)} so I can check simulated camera and audio permissions?"
                return SpecialistFinding(
                    domain=self.domain,
                    specialist_name=self.specialist_name,
                    summary=question,
                    steps=["Reply with your device ID and application name."],
                    needs_clarification=True,
                    clarification_question=question,
                )
            if "check_device_health" in allowed:
                diags.append(execute_readonly_tool(self.domain, "check_device_health", device_id=device_id))
            if "check_camera_mic_permissions" in allowed:
                diags.append(execute_readonly_tool(self.domain, "check_camera_mic_permissions", device_id=device_id, application=app_name))
            perm_diag = diags[-1]
            if any(d.status == "inconclusive" for d in diags):
                return _device_access_unavailable_finding(
                    domain=self.domain,
                    specialist_name=self.specialist_name,
                    target_id=device_id,
                    diags=diags,
                )
            fallback = (
                f"Simulated device telemetry on '{device_id}' checked hardware and '{app_name}' permissions: {perm_diag.summary} "
                "Check the physical camera shutter and OS privacy toggle for the affected app, or escalate if blocked by policy."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=fallback,
                steps=[
                    "Check physical privacy shutter on the laptop bezel.",
                    f"Verify OS camera and microphone permissions are enabled for {app_name}.",
                    "Escalate to End User Computing if policy blocks permissions.",
                ],
                diagnostics=diags,
                needs_escalation=perm_diag.details.get("app_permission") == "denied",
                escalation_reason=perm_diag.summary if perm_diag.details.get("app_permission") == "denied" else None,
            )

        if not device_id:
            question = "What is your device ID (for example laptop-042) so I can check simulated hardware and battery telemetry?"
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=question,
                steps=["Reply with the asset or device ID shown on your machine."],
                needs_clarification=True,
                clarification_question=question,
            )

        if "check_device_health" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_device_health", device_id=device_id))
        if "check_battery_power_status" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_battery_power_status", device_id=device_id))

        if any(d.status == "inconclusive" for d in diags):
            return _device_access_unavailable_finding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                target_id=device_id,
                diags=diags,
            )

        failed = [d for d in diags if d.status != "passed"]
        fallback = (
            f"Simulated hardware diagnostics on '{device_id}' detected an issue requiring technician inspection: {failed[0].summary}"
            if failed
            else f"Simulated hardware and battery telemetry on '{device_id}' passed with no faults."
        )
        return SpecialistFinding(
            domain=self.domain,
            specialist_name=self.specialist_name,
            summary=fallback,
            steps=["Confirm AC charger seating if battery-related.", "Escalate for physical inspection if fault persists."],
            diagnostics=diags,
            needs_escalation=bool(failed),
            escalation_reason=failed[0].summary if failed else None,
        )


class SoftwareSpecialistAgent:
    domain = "software"
    specialist_name = "Software Specialist Agent"
    system_prompt = (
        "You are the NEXAURA Software Specialist Agent. You verify approved catalogue status, inspect simulated "
        "application health and logs, and propose safe simulated restarts or cache clears with explicit approval."
    )

    def run(self, user_message: str, sources: List[Any], context_text: str = "", **_: Any) -> SpecialistFinding:
        allowed = set(get_allowed_tools_for_domain(self.domain))
        combined = f"{context_text}\n{user_message}".strip()
        device_id = _extract_device_id(combined)
        app_name = _extract_app_name(combined)
        diags: List[DiagnosticResult] = []

        if not app_name:
            question = "Which application are you having trouble with (for example Teams, Outlook, Slack, or VS Code), and what is your device ID?"
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=question,
                steps=["Reply with the application name and your device ID."],
                needs_clarification=True,
                clarification_question=question,
            )

        if "check_software_catalogue_approval" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_software_catalogue_approval", app_name=app_name))
        cat_diag = diags[0]

        if not cat_diag.details.get("approved"):
            fallback = (
                f"Simulated software catalogue check indicates '{app_name}' is not in the approved software catalogue. "
                "Per Software Installation Policy, unapproved software cannot be installed automatically; opening a ticket for IT Governance review."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=fallback,
                steps=["Provide business justification in the created ticket for IT Governance review."],
                diagnostics=diags,
                needs_escalation=True,
                escalation_reason=f"Requested application '{app_name}' is not in the approved demo catalogue.",
            )

        if not device_id:
            question = f"Simulated catalogue check confirms '{app_name}' is approved. What is your device ID (for example laptop-042) so I can inspect its simulated application status?"
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=question,
                steps=["Provide your device ID so I can run application diagnostics."],
                diagnostics=diags,
                needs_clarification=True,
                clarification_question=question,
            )

        if "check_application_status" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_application_status", app_name=app_name, device_id=device_id))
        if "check_application_logs" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_application_logs", app_name=app_name, device_id=device_id))

        app_diag = diags[1]
        if app_diag.status == "inconclusive":
            return _device_access_unavailable_finding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                target_id=device_id,
                diags=diags,
            )
        if app_diag.status == "passed":
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=f"Simulated status for approved application '{app_name}' on '{device_id}' is healthy and running.",
                steps=["Confirm the application window responds normally."],
                diagnostics=diags,
            )

        proposed = (
            "clear_application_cache"
            if app_diag.details.get("error_code") == "ERR_CACHE_LOCK"
            else "restart_application_service"
        )
        fallback = (
            f"Simulated checks confirm '{app_name}' is approved, but its process on '{device_id}' is unhealthy "
            f"({app_diag.details.get('error_code', 'ERR')}). I recommend running {proposed.replace('_', ' ')} after your explicit approval."
        )
        return SpecialistFinding(
            domain=self.domain,
            specialist_name=self.specialist_name,
            summary=fallback,
            steps=[
                "Review the simulated application diagnostics.",
                f"Approve or reject the proposed {proposed.replace('_', ' ')} simulated action.",
                "Verify application launch status afterward.",
            ],
            diagnostics=diags,
            proposed_action=proposed,
            proposed_action_params={"app_name": app_name, "device_id": device_id},
            proposed_action_reason=f"Simulated application error {app_diag.details.get('error_code', 'ERR')} detected.",
        )


class IdentitySpecialistAgent:
    domain = "identity_access"
    specialist_name = "Identity & Access Specialist Agent"
    system_prompt = (
        "You are the NEXAURA Identity & Access Specialist Agent. You perform read-only simulated directory and "
        "entitlement checks. Never request passwords, MFA codes, or recovery secrets, and never perform real account changes."
    )

    def run(
        self,
        user_message: str,
        sources: List[Any],
        user_email: str = "alex.rivera@northstar.example",
        user_role: str = "employee",
        context_text: str = "",
        **_: Any,
    ) -> SpecialistFinding:
        allowed = set(get_allowed_tools_for_domain(self.domain))
        combined = f"{context_text}\n{user_message}".strip()
        target_email = user_email.lower().strip()
        email_match = re.search(r"([a-z0-9._-]+@[a-z0-9.-]+\.[a-z]{2,})", user_message, re.IGNORECASE)
        if email_match:
            mentioned = email_match.group(1).lower()
            if mentioned != target_email:
                if user_role == "employee":
                    record_audit_event(
                        "guardrail.authorization_blocked",
                        actor_role=user_role,
                        resource_type="identity_account",
                        outcome="denied",
                        details={"reason": "cross_user_identity_check", "requester": target_email},
                    )
                    return SpecialistFinding(
                        domain=self.domain,
                        specialist_name=self.specialist_name,
                        summary=(
                            "For security and privacy, employees can only run directory checks or request entitlement syncs "
                            "for their own authenticated account."
                        ),
                        steps=["Ask about your own account or contact IT Governance for another user's access."],
                        authorization_blocked=True,
                    )
                target_email = mentioned

        resource_name = _extract_resource_name(combined)

        diags: List[DiagnosticResult] = []
        if "lookup_account_status" in allowed:
            diags.append(execute_readonly_tool(self.domain, "lookup_account_status", user_email=target_email))
        if "check_mfa_enrollment_status" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_mfa_enrollment_status", user_email=target_email))

        acct_diag = diags[0]
        if acct_diag.details.get("account_status") == "locked":
            fallback = (
                f"Simulated directory lookup shows account '{target_email}' is currently locked. "
                "For security, real or automated unlocks are disabled; I am escalating this to Identity & Access Management via a support ticket."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=fallback,
                steps=["Do not share passwords or MFA codes.", "Wait for Identity & Access Management to verify identity on the ticket."],
                diagnostics=diags,
                needs_escalation=True,
                escalation_reason=f"Simulated account '{target_email}' is locked and requires human IAM verification.",
            )

        if not resource_name:
            question = "Your simulated account and MFA status are active. Which enterprise portal or application (for example hr-portal or finance-erp) are you trying to access?"
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=question,
                steps=["Reply with the portal or application name so I can check your simulated entitlement."],
                diagnostics=diags,
                needs_clarification=True,
                clarification_question=question,
            )

        if "check_resource_entitlement" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_resource_entitlement", user_email=target_email, resource_name=resource_name))

        ent_diag = diags[-1]
        if not ent_diag.details.get("entitled"):
            fallback = (
                f"Simulated identity checks show '{target_email}' is active and MFA-enrolled, "
                f"but lacks entitlement for '{resource_name}'. I can request a simulated directory entitlement sync if you approve it."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=fallback,
                steps=["Approve or reject the simulated entitlement sync.", "Verify access after sync."],
                diagnostics=diags,
                proposed_action="request_access_entitlement_sync",
                proposed_action_params={"user_email": target_email, "resource_name": resource_name},
                proposed_action_reason=f"Missing simulated entitlement for '{resource_name}'.",
            )

        return SpecialistFinding(
            domain=self.domain,
            specialist_name=self.specialist_name,
            summary=f"Simulated identity, MFA, and entitlement checks for '{target_email}' on '{resource_name}' all passed.",
            steps=["Try signing in again in a fresh browser window."],
            diagnostics=diags,
        )


SPECIALIST_MAP = {
    "network": NetworkSpecialistAgent(),
    "hardware": HardwareSpecialistAgent(),
    "software": SoftwareSpecialistAgent(),
    "identity_access": IdentitySpecialistAgent(),
}
