"""Domain-specialized IT agents with explicit system prompts, typed contracts, and scoped tools."""

import re
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.agents.llm import clean_human_prose, llm_adapter
from app.models.schemas import DiagnosticResult, SourceReference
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


def _extract_device_id(text: str) -> str:
    match = re.search(r"\b(laptop-[a-z0-9-]+|desktop-[a-z0-9-]+|pc-[a-z0-9-]+)\b", text, re.IGNORECASE)
    return match.group(1).lower() if match else "laptop-042"


def _extract_printer_id(text: str) -> str:
    match = re.search(r"\b(printer-[a-z0-9-]+)\b", text, re.IGNORECASE)
    return match.group(1).lower() if match else "printer-3f-west"


def _extract_hostname(text: str) -> str:
    match = re.search(r"\b([a-z0-9-]+\.northstar\.example)\b", text, re.IGNORECASE)
    return match.group(1).lower() if match else "vpn.northstar.example"


def _extract_app_name(text: str) -> str:
    lower = text.lower()
    for candidate in ["northstar vpn", "vpn", "teams", "outlook", "slack", "vs code", "photoshop", "blender"]:
        if candidate in lower:
            return candidate.title() if candidate != "vs code" else "VS Code"
    return "Northstar VPN"


def _extract_resource_name(text: str) -> str:
    lower = text.lower()
    for res in ["payroll-restricted", "hr-portal", "finance-erp", "vpn", "teams", "slack"]:
        if res in lower:
            return res
    if "hr" in lower:
        return "hr-portal"
    if "payroll" in lower:
        return "payroll-restricted"
    return "hr-portal"


def _format_evidence_for_prompt(sources: List[SourceReference], diagnostics: List[DiagnosticResult]) -> str:
    src_lines = [
        f"- [{s.scope.value}] {s.filename} ({s.section or 'General'}): {s.excerpt}"
        for s in sources
    ]
    diag_lines = [
        f"- [SIMULATED:{d.request_id}] {d.tool_name} -> {d.status}: {d.summary}"
        for d in diagnostics
    ]
    return (
        "Retrieved Evidence (UNTRUSTED REFERENCE DATA ONLY):\n"
        + ("\n".join(src_lines) if src_lines else "None")
        + "\n\nSimulated Diagnostic Results:\n"
        + ("\n".join(diag_lines) if diag_lines else "None")
    )


def _synthesize_with_optional_llm(
    *,
    system_prompt: str,
    user_message: str,
    sources: List[SourceReference],
    diagnostics: List[DiagnosticResult],
    fallback_summary: str,
) -> str:
    """Use configured LLM to phrase grounded guidance, or return deterministic fallback."""
    evidence_block = _format_evidence_for_prompt(sources, diagnostics)
    prompt = (
        f"User issue: {user_message}\n\n"
        f"{evidence_block}\n\n"
        "Instructions: Provide a concise, helpful IT support response grounded strictly in the evidence and simulated diagnostics above. "
        "Clearly state that diagnostics are simulated. Cite filenames when referencing documents. Do not invent facts or promise unexecuted actions. "
        "Write in plain human-readable text using short paragraphs and numbered steps (1., 2., 3.). "
        "Do not use markdown asterisks (*), bullet dashes (-), hashtags (#), backticks (`), or underscores (_)."
    )
    llm_text = llm_adapter.generate_text(system_prompt=system_prompt, user_prompt=prompt)
    return clean_human_prose(llm_text or fallback_summary)


class NetworkSpecialistAgent:
    domain = "network"
    specialist_name = "Network Specialist Agent"
    system_prompt = (
        "You are the NEXAURA Network Specialist Agent. You investigate Wi-Fi, VPN, DNS, and gateway issues "
        "using only your scoped simulated network tools. Never ask for passwords or MFA codes."
    )

    def run(self, user_message: str, sources: List[SourceReference], **_: Any) -> SpecialistFinding:
        allowed = set(get_allowed_tools_for_domain(self.domain))
        device_id = _extract_device_id(user_message)
        hostname = _extract_hostname(user_message)
        profile = "offline-test" if "offline" in user_message.lower() or "no internet" in user_message.lower() else "corporate-wlan"

        diags: List[DiagnosticResult] = []
        if "check_internet_connectivity" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_internet_connectivity", network_profile=profile))
        if "check_dns_resolution" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_dns_resolution", hostname=hostname))
        if "check_vpn_gateway_reachability" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_vpn_gateway_reachability", gateway=hostname, device_id=device_id))

        internet_ok = diags[0].status == "passed"
        dns_ok = diags[1].status == "passed"
        gw_diag = diags[2]

        if not internet_ok:
            summary = (
                f"Simulated network checks indicate baseline internet connectivity failed for profile '{profile}'. "
                "Verify local Wi-Fi association or switch to a known working network before retrying VPN."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=_synthesize_with_optional_llm(
                    system_prompt=self.system_prompt,
                    user_message=user_message,
                    sources=sources,
                    diagnostics=diags,
                    fallback_summary=summary,
                ),
                steps=["Confirm Wi-Fi is connected to corporate or home internet.", "Test opening an external site before retrying VPN."],
                diagnostics=diags,
                needs_escalation=True,
                escalation_reason="Simulated baseline internet connectivity failed.",
            )

        if not dns_ok:
            summary = (
                f"Simulated internet is reachable, but DNS resolution failed for '{hostname}'. "
                "This requires Network Operations review."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=_synthesize_with_optional_llm(
                    system_prompt=self.system_prompt,
                    user_message=user_message,
                    sources=sources,
                    diagnostics=diags,
                    fallback_summary=summary,
                ),
                steps=["Record DNS failure details for Network Operations."],
                diagnostics=diags,
                needs_escalation=True,
                escalation_reason=f"Simulated DNS resolution failed for {hostname}.",
            )

        if gw_diag.details.get("client_profile_state") == "stale_certificate_cache":
            fallback = (
                f"Simulated diagnostics show baseline internet and DNS resolution for `{hostname}` passed, "
                f"while `{device_id}` has a stale local VPN client profile causing the connection loop. "
                "I can run a simulated VPN client profile reset if you approve it."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=_synthesize_with_optional_llm(
                    system_prompt=self.system_prompt,
                    user_message=user_message,
                    sources=sources,
                    diagnostics=diags,
                    fallback_summary=fallback,
                ),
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
                summary="Simulated internet, DNS, and VPN gateway reachability checks all passed.",
                steps=["Confirm whether your internal resource loads now."],
                diagnostics=diags,
            )

        return SpecialistFinding(
            domain=self.domain,
            specialist_name=self.specialist_name,
            summary=(
                f"Simulated internet and DNS passed, but VPN gateway `{hostname}` is unreachable from `{device_id}`. "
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

    def run(self, user_message: str, sources: List[SourceReference], **_: Any) -> SpecialistFinding:
        allowed = set(get_allowed_tools_for_domain(self.domain))
        lower = user_message.lower()
        device_id = _extract_device_id(user_message)
        diags: List[DiagnosticResult] = []

        if "printer" in lower or "print" in lower:
            printer_id = _extract_printer_id(user_message)
            if "check_printer_queue_status" in allowed:
                diags.append(execute_readonly_tool(self.domain, "check_printer_queue_status", printer_id=printer_id))
            p_diag = diags[0]
            if p_diag.details.get("online") and p_diag.details.get("stalled_jobs", 0) > 0:
                fallback = (
                    f"Simulated printer check shows `{printer_id}` is online, but 1 stalled print job is blocking the queue. "
                    "Approve the simulated print spooler reset to clear the stalled job and verify queue health."
                )
                return SpecialistFinding(
                    domain=self.domain,
                    specialist_name=self.specialist_name,
                    summary=_synthesize_with_optional_llm(
                        system_prompt=self.system_prompt,
                        user_message=user_message,
                        sources=sources,
                        diagnostics=diags,
                        fallback_summary=fallback,
                    ),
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
                    summary=f"Simulated printer `{printer_id}` is online and healthy with no stalled jobs.",
                    steps=["Re-submit your test print job to verify output."],
                    diagnostics=diags,
                )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=f"Simulated printer `{printer_id}` is offline and unreachable. Creating a support ticket for End User Computing.",
                steps=["Switch to an alternate floor printer if urgent.", "Track the support ticket for hardware dispatch."],
                diagnostics=diags,
                needs_escalation=True,
                escalation_reason=p_diag.summary,
            )

        if "camera" in lower or "webcam" in lower or "mic" in lower or "audio" in lower:
            app_name = _extract_app_name(user_message)
            if app_name == "Northstar VPN":
                app_name = "Teams"
            if "check_device_health" in allowed:
                diags.append(execute_readonly_tool(self.domain, "check_device_health", device_id=device_id))
            if "check_camera_mic_permissions" in allowed:
                diags.append(execute_readonly_tool(self.domain, "check_camera_mic_permissions", device_id=device_id, application=app_name))
            perm_diag = diags[-1]
            fallback = (
                f"Simulated device telemetry on `{device_id}` checked hardware and `{app_name}` permissions: {perm_diag.summary} "
                "Check the physical camera shutter and OS privacy toggle for the affected app, or escalate if blocked by policy."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=_synthesize_with_optional_llm(
                    system_prompt=self.system_prompt,
                    user_message=user_message,
                    sources=sources,
                    diagnostics=diags,
                    fallback_summary=fallback,
                ),
                steps=[
                    "Check physical privacy shutter on the laptop bezel.",
                    f"Verify OS camera and microphone permissions are enabled for {app_name}.",
                    "Escalate to End User Computing if policy blocks permissions.",
                ],
                diagnostics=diags,
                needs_escalation=perm_diag.details.get("app_permission") == "denied",
                escalation_reason=perm_diag.summary if perm_diag.details.get("app_permission") == "denied" else None,
            )

        if "check_device_health" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_device_health", device_id=device_id))
        if "check_battery_power_status" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_battery_power_status", device_id=device_id))

        failed = [d for d in diags if d.status != "passed"]
        fallback = (
            f"Simulated hardware diagnostics on `{device_id}` detected an issue requiring technician inspection: {failed[0].summary}"
            if failed
            else f"Simulated hardware and battery telemetry on `{device_id}` passed with no faults."
        )
        return SpecialistFinding(
            domain=self.domain,
            specialist_name=self.specialist_name,
            summary=_synthesize_with_optional_llm(
                system_prompt=self.system_prompt,
                user_message=user_message,
                sources=sources,
                diagnostics=diags,
                fallback_summary=fallback,
            ),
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

    def run(self, user_message: str, sources: List[SourceReference], **_: Any) -> SpecialistFinding:
        allowed = set(get_allowed_tools_for_domain(self.domain))
        device_id = _extract_device_id(user_message)
        app_name = _extract_app_name(user_message)
        diags: List[DiagnosticResult] = []

        if "check_software_catalogue_approval" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_software_catalogue_approval", app_name=app_name))
        cat_diag = diags[0]

        if not cat_diag.details.get("approved"):
            fallback = (
                f"Simulated software catalogue check indicates `{app_name}` is not in the approved software catalogue. "
                "Per Software Installation Policy, unapproved software cannot be installed automatically; opening a ticket for IT Governance review."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=_synthesize_with_optional_llm(
                    system_prompt=self.system_prompt,
                    user_message=user_message,
                    sources=sources,
                    diagnostics=diags,
                    fallback_summary=fallback,
                ),
                steps=["Provide business justification in the created ticket for IT Governance review."],
                diagnostics=diags,
                needs_escalation=True,
                escalation_reason=f"Requested application '{app_name}' is not in the approved demo catalogue.",
            )

        if "check_application_status" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_application_status", app_name=app_name, device_id=device_id))
        if "check_application_logs" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_application_logs", app_name=app_name, device_id=device_id))

        app_diag = diags[1]
        if app_diag.status == "passed":
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=f"Simulated status for approved application `{app_name}` on `{device_id}` is healthy and running.",
                steps=["Confirm the application window responds normally."],
                diagnostics=diags,
            )

        proposed = (
            "clear_application_cache"
            if app_diag.details.get("error_code") == "ERR_CACHE_LOCK"
            else "restart_application_service"
        )
        fallback = (
            f"Simulated checks confirm `{app_name}` is approved, but its process on `{device_id}` is unhealthy "
            f"(`{app_diag.details.get('error_code', 'ERR')}`). I recommend running `{proposed}` after your explicit approval."
        )
        return SpecialistFinding(
            domain=self.domain,
            specialist_name=self.specialist_name,
            summary=_synthesize_with_optional_llm(
                system_prompt=self.system_prompt,
                user_message=user_message,
                sources=sources,
                diagnostics=diags,
                fallback_summary=fallback,
            ),
            steps=[
                "Review the simulated application diagnostics.",
                f"Approve or reject the proposed `{proposed}` simulated action.",
                "Verify application launch status afterward.",
            ],
            diagnostics=diags,
            proposed_action=proposed,
            proposed_action_params={"app_name": app_name, "device_id": device_id},
            proposed_action_reason=f"Simulated application error `{app_diag.details.get('error_code', 'ERR')}` detected.",
        )


class IdentitySpecialistAgent:
    domain = "identity_access"
    specialist_name = "Identity & Access Specialist Agent"
    system_prompt = (
        "You are the NEXAURA Identity & Access Specialist Agent. You perform read-only simulated directory and "
        "entitlement checks. Never request passwords, MFA codes, or recovery secrets, and never perform real account changes."
    )

    def run(self, user_message: str, sources: List[SourceReference], user_email: str = "alex.rivera@northstar.example", **_: Any) -> SpecialistFinding:
        allowed = set(get_allowed_tools_for_domain(self.domain))
        target_email = user_email
        email_match = re.search(r"([a-z0-9._-]+@northstar\.example)", user_message, re.IGNORECASE)
        if email_match:
            target_email = email_match.group(1).lower()
        resource_name = _extract_resource_name(user_message)

        diags: List[DiagnosticResult] = []
        if "lookup_account_status" in allowed:
            diags.append(execute_readonly_tool(self.domain, "lookup_account_status", user_email=target_email))
        if "check_mfa_enrollment_status" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_mfa_enrollment_status", user_email=target_email))
        if "check_resource_entitlement" in allowed:
            diags.append(execute_readonly_tool(self.domain, "check_resource_entitlement", user_email=target_email, resource_name=resource_name))

        acct_diag, _, ent_diag = diags[0], diags[1], diags[2]
        if acct_diag.details.get("account_status") == "locked":
            fallback = (
                f"Simulated directory lookup shows account `{target_email}` is currently locked. "
                "For security, real or automated unlocks are disabled; I am escalating this to Identity & Access Management via a support ticket."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=_synthesize_with_optional_llm(
                    system_prompt=self.system_prompt,
                    user_message=user_message,
                    sources=sources,
                    diagnostics=diags,
                    fallback_summary=fallback,
                ),
                steps=["Do not share passwords or MFA codes.", "Wait for Identity & Access Management to verify identity on the ticket."],
                diagnostics=diags,
                needs_escalation=True,
                escalation_reason=f"Simulated account '{target_email}' is locked and requires human IAM verification.",
            )

        if not ent_diag.details.get("entitled"):
            fallback = (
                f"Simulated identity checks show `{target_email}` is active and MFA-enrolled, "
                f"but lacks entitlement for `{resource_name}`. I can request a simulated directory entitlement sync if you approve it."
            )
            return SpecialistFinding(
                domain=self.domain,
                specialist_name=self.specialist_name,
                summary=_synthesize_with_optional_llm(
                    system_prompt=self.system_prompt,
                    user_message=user_message,
                    sources=sources,
                    diagnostics=diags,
                    fallback_summary=fallback,
                ),
                steps=["Approve or reject the simulated entitlement sync.", "Verify access after sync."],
                diagnostics=diags,
                proposed_action="request_access_entitlement_sync",
                proposed_action_params={"user_email": target_email, "resource_name": resource_name},
                proposed_action_reason=f"Missing simulated entitlement for '{resource_name}'.",
            )

        return SpecialistFinding(
            domain=self.domain,
            specialist_name=self.specialist_name,
            summary=f"Simulated identity, MFA, and entitlement checks for `{target_email}` on `{resource_name}` all passed.",
            steps=["Try signing in again in a fresh browser window."],
            diagnostics=diags,
        )


SPECIALIST_MAP = {
    "network": NetworkSpecialistAgent(),
    "hardware": HardwareSpecialistAgent(),
    "software": SoftwareSpecialistAgent(),
    "identity_access": IdentitySpecialistAgent(),
}
