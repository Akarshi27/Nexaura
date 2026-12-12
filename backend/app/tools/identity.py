"""Simulated Identity & Access Specialist diagnostic and action tools."""

from app.models.schemas import DiagnosticResult, ToolClassification, utc_now_iso
from app.tools.base import SIM_STATE, make_request_id

SIMULATED_DIRECTORY = {
    "alex.rivera@northstar.example": {
        "account_status": "active",
        "mfa_enrolled": True,
        "entitlements": ["vpn", "teams", "slack"],
    },
    "maya.patel@northstar.example": {
        "account_status": "active",
        "mfa_enrolled": True,
        "entitlements": ["hr-portal", "finance-erp", "vpn"],
    },
    "locked.user@northstar.example": {
        "account_status": "locked",
        "mfa_enrolled": True,
        "entitlements": ["vpn"],
    },
}


def lookup_account_status(user_email: str) -> DiagnosticResult:
    """Simulated read-only directory lookup for account state."""
    normalized = user_email.lower().strip()
    record = SIMULATED_DIRECTORY.get(normalized)
    if not record:
        return DiagnosticResult(
            request_id=make_request_id("SIM-ID"),
            tool_name="lookup_account_status",
            domain="identity_access",
            classification=ToolClassification.READ_ONLY,
            simulated=True,
            status="inconclusive",
            summary=f"Simulated identity lookup: no directory record found for '{user_email}'.",
            details={"user_email": user_email, "found": False, "simulated": True},
            timestamp=utc_now_iso(),
        )
    is_locked = record["account_status"] != "active"
    return DiagnosticResult(
        request_id=make_request_id("SIM-ID"),
        tool_name="lookup_account_status",
        domain="identity_access",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="failed" if is_locked else "passed",
        summary=f"Simulated account status for '{user_email}' is '{record['account_status']}'.",
        details={
            "user_email": user_email,
            "account_status": record["account_status"],
            "mfa_enrolled": record["mfa_enrolled"],
            "simulated": True,
        },
        timestamp=utc_now_iso(),
    )


def check_resource_entitlement(user_email: str, resource_name: str = "hr-portal") -> DiagnosticResult:
    """Simulated read-only check of whether a user holds an entitlement for a resource."""
    normalized = user_email.lower().strip()
    resource = resource_name.lower().strip()
    key = f"{normalized}:{resource}"
    record = SIMULATED_DIRECTORY.get(normalized, {"entitlements": []})
    has_entitlement = resource in record["entitlements"] or key in SIM_STATE.synced_entitlements
    return DiagnosticResult(
        request_id=make_request_id("SIM-ID"),
        tool_name="check_resource_entitlement",
        domain="identity_access",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="passed" if has_entitlement else "failed",
        summary=(
            f"Simulated entitlement verified: '{user_email}' has access to '{resource_name}'."
            if has_entitlement
            else f"Simulated entitlement missing: '{user_email}' does not currently hold access to '{resource_name}'."
        ),
        details={
            "user_email": user_email,
            "resource_name": resource_name,
            "entitled": has_entitlement,
            "simulated": True,
        },
        timestamp=utc_now_iso(),
    )


def check_mfa_enrollment_status(user_email: str) -> DiagnosticResult:
    """Simulated read-only check of MFA enrollment (never exposes codes or secrets)."""
    normalized = user_email.lower().strip()
    record = SIMULATED_DIRECTORY.get(normalized)
    enrolled = bool(record and record.get("mfa_enrolled"))
    return DiagnosticResult(
        request_id=make_request_id("SIM-ID"),
        tool_name="check_mfa_enrollment_status",
        domain="identity_access",
        classification=ToolClassification.READ_ONLY,
        simulated=True,
        status="passed" if enrolled else "failed",
        summary=(
            f"Simulated MFA status for '{user_email}': enrolled."
            if enrolled
            else f"Simulated MFA status for '{user_email}': not enrolled or unknown."
        ),
        details={"user_email": user_email, "mfa_enrolled": enrolled, "simulated": True},
        timestamp=utc_now_iso(),
    )


def request_access_entitlement_sync(user_email: str, resource_name: str = "hr-portal") -> DiagnosticResult:
    """Simulated state-changing action: syncs directory group entitlement in demo directory only."""
    normalized = user_email.lower().strip()
    resource = resource_name.lower().strip()
    if "locked" in normalized or resource == "payroll-restricted" or "request_access_entitlement_sync" in SIM_STATE.forced_failures:
        return DiagnosticResult(
            request_id=make_request_id("SIM-ID"),
            tool_name="request_access_entitlement_sync",
            domain="identity_access",
            classification=ToolClassification.STATE_CHANGING,
            simulated=True,
            status="failed",
            summary=f"Simulated entitlement sync declined for '{user_email}' on '{resource_name}' (manager approval or security review required).",
            details={"user_email": user_email, "resource_name": resource_name, "simulated": True},
            timestamp=utc_now_iso(),
        )
    SIM_STATE.synced_entitlements.add(f"{normalized}:{resource}")
    return DiagnosticResult(
        request_id=make_request_id("SIM-ID"),
        tool_name="request_access_entitlement_sync",
        domain="identity_access",
        classification=ToolClassification.STATE_CHANGING,
        simulated=True,
        status="passed",
        summary=f"Simulated directory entitlement sync completed for '{user_email}' on '{resource_name}'. Verification required.",
        details={"user_email": user_email, "resource_name": resource_name, "synced": True, "simulated": True},
        timestamp=utc_now_iso(),
    )
