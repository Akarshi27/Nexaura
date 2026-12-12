"""Approval binding, authorization, state-changing execution, and mandatory verification."""

import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from pymongo.database import Database

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import (
    ApprovalDecisionRequest,
    ApprovalRequestModel,
    ApprovalStatus,
    ConversationMessage,
    DiagnosticResult,
    IssueCategory,
    Priority,
    Role,
    TicketCreateRequest,
    ToolClassification,
    UserPublic,
    VerificationResult,
    utc_now_iso,
)
from app.services.audit import record_audit_event
from app.tickets.service import create_or_update_ticket_for_issue
from app.tools.registry import execute_approved_state_changing_tool, execute_readonly_tool, get_tool_spec


def compute_parameters_hash(action_name: str, parameters: Dict[str, Any]) -> str:
    """Compute a canonical SHA-256 hash binding an approval to exact action and parameters."""
    canonical = json.dumps({"action": action_name, "parameters": parameters}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def create_approval_request(
    *,
    conversation_id: str,
    user_id: str,
    action_name: str,
    parameters: Dict[str, Any],
    reason: str,
    db: Optional[Database] = None,
) -> ApprovalRequestModel:
    """Persist a pending approval request for a simulated state-changing action."""
    spec = get_tool_spec(action_name)
    if spec.classification != ToolClassification.STATE_CHANGING:
        raise AppError(400, "NOT_STATE_CHANGING", f"Tool '{action_name}' does not require state-changing approval.")

    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=settings.approval_ttl_minutes)
    approval = ApprovalRequestModel(
        approval_id=f"APR-{uuid.uuid4().hex[:10].upper()}",
        conversation_id=conversation_id,
        user_id=user_id,
        action_name=action_name,
        domain=spec.domain,
        parameters=parameters,
        parameters_hash=compute_parameters_hash(action_name, parameters),
        reason=reason,
        impact_description=spec.impact_template or spec.description,
        status=ApprovalStatus.PENDING,
        expires_at=expires.isoformat(),
        created_at=now.isoformat(),
    )
    target_db = db if db is not None else get_db()
    target_db.approvals.insert_one(approval.model_dump())

    record_audit_event(
        "approval.requested",
        actor_user_id=user_id,
        resource_type="approval",
        resource_id=approval.approval_id,
        details={"action_name": action_name, "domain": spec.domain, "parameters": parameters},
        db=target_db,
    )
    return approval


def run_post_action_verification(action_name: str, parameters: Dict[str, Any]) -> VerificationResult:
    """Run an independent read-only check after a state-changing action to verify actual outcome."""
    if action_name == "reset_vpn_client_profile":
        diag = execute_readonly_tool(
            "network",
            "check_vpn_gateway_reachability",
            gateway=parameters.get("gateway", "vpn.northstar.example"),
            device_id=parameters.get("device_id", "laptop-042"),
        )
        return VerificationResult(
            verified=diag.status == "passed",
            status="passed" if diag.status == "passed" else ("inconclusive" if diag.status == "timeout" else "failed"),
            check_name="check_vpn_gateway_reachability",
            summary=diag.summary,
            details=diag.details,
            simulated=True,
            timestamp=utc_now_iso(),
        )

    if action_name == "reset_printer_spooler_queue":
        diag = execute_readonly_tool(
            "hardware",
            "check_printer_queue_status",
            printer_id=parameters.get("printer_id", "printer-3f-west"),
        )
        return VerificationResult(
            verified=diag.status == "passed",
            status="passed" if diag.status == "passed" else "failed",
            check_name="check_printer_queue_status",
            summary=diag.summary,
            details=diag.details,
            simulated=True,
            timestamp=utc_now_iso(),
        )

    if action_name in {"restart_application_service", "clear_application_cache"}:
        diag = execute_readonly_tool(
            "software",
            "check_application_status",
            app_name=parameters.get("app_name", "Northstar VPN"),
            device_id=parameters.get("device_id", "laptop-042"),
        )
        return VerificationResult(
            verified=diag.status == "passed",
            status="passed" if diag.status == "passed" else "failed",
            check_name="check_application_status",
            summary=diag.summary,
            details=diag.details,
            simulated=True,
            timestamp=utc_now_iso(),
        )

    if action_name == "request_access_entitlement_sync":
        diag = execute_readonly_tool(
            "identity_access",
            "check_resource_entitlement",
            user_email=parameters.get("user_email", "alex.rivera@northstar.example"),
            resource_name=parameters.get("resource_name", "hr-portal"),
        )
        return VerificationResult(
            verified=diag.status == "passed",
            status="passed" if diag.status == "passed" else "failed",
            check_name="check_resource_entitlement",
            summary=diag.summary,
            details=diag.details,
            simulated=True,
            timestamp=utc_now_iso(),
        )

    return VerificationResult(
        verified=False,
        status="inconclusive",
        check_name="none",
        summary="No post-action verification probe is defined for this action.",
        simulated=True,
        timestamp=utc_now_iso(),
    )


def decide_and_execute_approval(
    *,
    approval_id: str,
    decision_payload: ApprovalDecisionRequest,
    current_user: UserPublic,
    db: Optional[Database] = None,
) -> ApprovalRequestModel:
    """Validate ownership, expiry, parameter hash, and replay; execute and verify if approved."""
    target_db = db if db is not None else get_db()
    doc = target_db.approvals.find_one({"approval_id": approval_id})
    if not doc:
        raise AppError(404, "APPROVAL_NOT_FOUND", "Approval request not found.")

    approval = ApprovalRequestModel(**{k: v for k, v in doc.items() if k != "_id"})

    # Ownership / role authorization check
    if approval.user_id != current_user.user_id and current_user.role not in {Role.SUPPORT_ENGINEER, Role.ADMIN, Role.SUPER_ADMIN}:
        record_audit_event(
            "approval.blocked",
            actor_user_id=current_user.user_id,
            actor_role=current_user.role.value,
            resource_type="approval",
            resource_id=approval_id,
            outcome="denied",
            details={"reason": "unauthorized_actor"},
            db=target_db,
        )
        raise AppError(403, "FORBIDDEN", "You are not authorized to decide this approval request.")

    if approval.action_name == "request_access_entitlement_sync" and current_user.role == Role.EMPLOYEE:
        target_email = str(approval.parameters.get("user_email", "")).lower().strip()
        if target_email != current_user.email.lower().strip():
            record_audit_event(
                "guardrail.authorization_blocked",
                actor_user_id=current_user.user_id,
                actor_role=current_user.role.value,
                resource_type="approval",
                resource_id=approval_id,
                outcome="denied",
                details={"reason": "cross_user_entitlement_sync"},
                db=target_db,
            )
            raise AppError(403, "FORBIDDEN", "Employees can only approve entitlement syncs for their own account.")

    # Prevent replay / re-execution
    if approval.status != ApprovalStatus.PENDING:
        record_audit_event(
            "approval.blocked",
            actor_user_id=current_user.user_id,
            actor_role=current_user.role.value,
            resource_type="approval",
            resource_id=approval_id,
            outcome="blocked",
            details={"reason": "already_decided", "current_status": approval.status.value},
            db=target_db,
        )
        raise AppError(
            409,
            "APPROVAL_NOT_PENDING",
            f"Approval request cannot be processed because its current status is '{approval.status.value}'.",
        )

    # Expiry check
    expires_at = datetime.fromisoformat(approval.expires_at)
    if datetime.now(timezone.utc) > expires_at:
        target_db.approvals.update_one(
            {"approval_id": approval_id},
            {"$set": {"status": ApprovalStatus.EXPIRED.value, "decided_at": utc_now_iso()}},
        )
        record_audit_event(
            "approval.blocked",
            actor_user_id=current_user.user_id,
            actor_role=current_user.role.value,
            resource_type="approval",
            resource_id=approval_id,
            outcome="expired",
            details={"reason": "approval_expired"},
            db=target_db,
        )
        raise AppError(410, "APPROVAL_EXPIRED", "This approval request has expired. Please start a fresh check.")

    # Parameter binding check (reject tampered action/parameters)
    if decision_payload.expected_action_name and decision_payload.expected_action_name != approval.action_name:
        record_audit_event(
            "approval.blocked",
            actor_user_id=current_user.user_id,
            actor_role=current_user.role.value,
            resource_type="approval",
            resource_id=approval_id,
            outcome="blocked",
            details={"reason": "action_mismatch"},
            db=target_db,
        )
        raise AppError(400, "APPROVAL_PARAMETER_MISMATCH", "Action name does not match the pending approval.")

    if decision_payload.expected_parameters is not None:
        supplied_hash = compute_parameters_hash(approval.action_name, decision_payload.expected_parameters)
        if supplied_hash != approval.parameters_hash:
            record_audit_event(
                "approval.blocked",
                actor_user_id=current_user.user_id,
                actor_role=current_user.role.value,
                resource_type="approval",
                resource_id=approval_id,
                outcome="blocked",
                details={"reason": "parameter_hash_mismatch"},
                db=target_db,
            )
            raise AppError(400, "APPROVAL_PARAMETER_MISMATCH", "Parameters do not match the bound approval hash.")

    now = utc_now_iso()
    if decision_payload.decision == "reject":
        target_db.approvals.update_one(
            {"approval_id": approval_id},
            {
                "$set": {
                    "status": ApprovalStatus.REJECTED.value,
                    "decided_at": now,
                    "decided_by": current_user.user_id,
                }
            },
        )
        record_audit_event(
            "approval.rejected",
            actor_user_id=current_user.user_id,
            actor_role=current_user.role.value,
            resource_type="approval",
            resource_id=approval_id,
            details={"action_name": approval.action_name},
            db=target_db,
        )
        _append_approval_outcome_to_conversation(
            conversation_id=approval.conversation_id,
            approval_id=approval_id,
            status=ApprovalStatus.REJECTED,
            current_user=current_user,
            exec_res=None,
            verif_res=None,
            db=target_db,
        )
        updated = target_db.approvals.find_one({"approval_id": approval_id})
        return ApprovalRequestModel(**{k: v for k, v in updated.items() if k != "_id"})

    # Approved -> execute simulated state-changing tool, then mandatory verification
    exec_result: DiagnosticResult = execute_approved_state_changing_tool(
        approval.action_name,
        **approval.parameters,
    )
    if exec_result.status == "passed":
        verif_result = run_post_action_verification(approval.action_name, approval.parameters)
    else:
        verif_result = VerificationResult(
            verified=False,
            status="failed",
            check_name="pre_verification_action_failed",
            summary=f"Simulated action '{approval.action_name}' did not succeed, so the issue remains unresolved.",
            details=exec_result.details,
            simulated=True,
            timestamp=utc_now_iso(),
        )

    target_db.approvals.update_one(
        {"approval_id": approval_id},
        {
            "$set": {
                "status": ApprovalStatus.EXECUTED.value,
                "decided_at": now,
                "decided_by": current_user.user_id,
                "execution_result": exec_result.model_dump(),
                "verification_result": verif_result.model_dump(),
            }
        },
    )
    record_audit_event(
        "approval.approved",
        actor_user_id=current_user.user_id,
        actor_role=current_user.role.value,
        resource_type="approval",
        resource_id=approval_id,
        details={"action_name": approval.action_name, "execution_status": exec_result.status},
        db=target_db,
    )
    record_audit_event(
        "verification.completed",
        actor_user_id=current_user.user_id,
        actor_role=current_user.role.value,
        resource_type="approval",
        resource_id=approval_id,
        outcome="passed" if verif_result.verified else "failed",
        details={"check_name": verif_result.check_name, "verified": verif_result.verified},
        db=target_db,
    )

    _append_approval_outcome_to_conversation(
        conversation_id=approval.conversation_id,
        approval_id=approval_id,
        status=ApprovalStatus.EXECUTED,
        current_user=current_user,
        exec_res=exec_result,
        verif_res=verif_result,
        db=target_db,
    )
    updated = target_db.approvals.find_one({"approval_id": approval_id})
    return ApprovalRequestModel(**{k: v for k, v in updated.items() if k != "_id"})


def _append_approval_outcome_to_conversation(
    *,
    conversation_id: str,
    approval_id: str,
    status: ApprovalStatus,
    current_user: UserPublic,
    exec_res: Optional[DiagnosticResult],
    verif_res: Optional[VerificationResult],
    db: Database,
) -> None:
    conv = db.conversations.find_one({"conversation_id": conversation_id})
    if not conv:
        return

    approval_doc = db.approvals.find_one({"approval_id": approval_id})
    approval_model = ApprovalRequestModel(**{k: v for k, v in approval_doc.items() if k != "_id"}) if approval_doc else None
    category = IssueCategory(conv.get("category", IssueCategory.UNKNOWN.value))
    priority = Priority(conv.get("urgency", Priority.P3.value))

    ticket_id = conv.get("ticket_id")
    resolution_status = conv.get("workflow_status", "active")
    escalation_reason = None

    if status == ApprovalStatus.REJECTED:
        ticket, _ = create_or_update_ticket_for_issue(
            requester=current_user,
            payload=TicketCreateRequest(
                title=f"Follow-up needed: {conv.get('title', 'IT Support Issue')}",
                description=f"User declined proposed simulated action '{approval_model.action_name if approval_model else ''}'. Escalating for human support review.",
                category=category,
                priority=priority,
                conversation_id=conversation_id,
            ),
            conversation_summary=conv.get("title"),
            escalated=True,
            escalation_reason="Proposed automated action was declined by the user.",
            db=db,
        )
        ticket_id = ticket.ticket_id
        resolution_status = "escalated"
        escalation_reason = "Proposed simulated action was rejected; escalated to human support."
        msg_text = (
            f"Approval was declined, so no simulated action was executed. "
            f"Ticket {ticket_id} has been created/updated for a human support engineer to review alternatives."
        )
    elif verif_res and verif_res.verified:
        resolution_status = "resolved"
        action_label = exec_res.tool_name.replace("_", " ") if exec_res else "action"
        check_label = verif_res.check_name.replace("_", " ")
        msg_text = (
            f"Approved simulated action {action_label} completed, and independent verification "
            f"({check_label}) passed: {verif_res.summary}\n\n"
            f"Please confirm whether your issue is now working as expected."
        )
    else:
        reason = verif_res.summary if verif_res else "Post-action verification did not confirm resolution."
        ticket, _ = create_or_update_ticket_for_issue(
            requester=current_user,
            payload=TicketCreateRequest(
                title=f"Escalated: {conv.get('title', 'Unresolved IT Issue')}",
                description=f"Simulated action executed, but verification failed/inconclusive: {reason}",
                category=category,
                priority=priority,
                conversation_id=conversation_id,
            ),
            conversation_summary=conv.get("title"),
            diagnostics=[exec_res] if exec_res else [],
            escalated=True,
            escalation_reason=reason,
            db=db,
        )
        ticket_id = ticket.ticket_id
        resolution_status = "escalated"
        escalation_reason = reason
        msg_text = (
            f"The simulated action finished, but verification did not confirm the issue is resolved ({verif_res.status if verif_res else 'inconclusive'}): "
            f"{reason}\n\nI have kept the issue unresolved and opened/updated ticket {ticket_id} for human support."
        )

    assistant_msg = ConversationMessage(
        message_id=f"MSG-{uuid.uuid4().hex[:10].upper()}",
        role="assistant",
        content=msg_text,
        category=category,
        urgency=priority,
        selected_specialist=conv.get("selected_specialist"),
        diagnostics=[exec_res] if exec_res else [],
        approval_request=approval_model,
        verification=verif_res,
        ticket_id=ticket_id,
        resolution_status=resolution_status,
        escalation_reason=escalation_reason,
    )
    set_data: dict = {
        "workflow_status": resolution_status,
        "active_approval": approval_model.model_dump() if approval_model else None,
        "updated_at": utc_now_iso(),
    }
    if verif_res:
        set_data["latest_verification"] = verif_res.model_dump()
    if ticket_id:
        set_data["ticket_id"] = ticket_id

    db.conversations.update_one(
        {"conversation_id": conversation_id},
        {
            "$set": set_data,
            "$push": {"messages": assistant_msg.model_dump()},
        },
    )
