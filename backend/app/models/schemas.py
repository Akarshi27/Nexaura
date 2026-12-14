"""Typed domain contracts for users, conversations, RAG, diagnostics, approvals, tickets, and audits."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Role(str, Enum):
    EMPLOYEE = "employee"
    SUPPORT_ENGINEER = "support_engineer"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


class IssueCategory(str, Enum):
    NETWORK = "network"
    HARDWARE = "hardware"
    SOFTWARE = "software"
    IDENTITY_ACCESS = "identity_access"
    SECURITY = "security"
    KNOWLEDGE_GENERAL = "knowledge_general"
    UNKNOWN = "unknown"


class IntentType(str, Enum):
    GREETING = "greeting"
    SMALLTALK = "smalltalk"
    IT_ISSUE = "it_issue"
    IT_QUESTION = "it_question"
    HUMAN_REQUEST = "human_request"
    OFF_TOPIC = "off_topic"
    MALICIOUS = "malicious"


class Priority(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class TicketStatus(str, Enum):
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    WAITING_FOR_USER = "Waiting for User"
    ESCALATED = "Escalated"
    RESOLVED = "Resolved"
    CLOSED = "Closed"


class ToolClassification(str, Enum):
    READ_ONLY = "read_only"
    STATE_CHANGING = "state_changing"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    EXECUTED = "executed"


class DocumentScope(str, Enum):
    SHARED = "shared"
    CONVERSATION = "conversation"


class UserPublic(BaseModel):
    user_id: str
    email: str
    full_name: str
    department: str
    role: Role
    assigned_queues: List[str] = Field(default_factory=list)
    id_number_hint: Optional[str] = None
    is_active: bool = True
    created_at: str


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=200)
    password: str = Field(..., min_length=4, max_length=200)
    id_number: str = Field(..., min_length=4, max_length=32)


class SignupRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=200)
    password: str = Field(..., min_length=8, max_length=128)
    id_number: str = Field(..., min_length=4, max_length=32)
    department: str = Field(default="General", min_length=2, max_length=100)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class RoleUpdateRequest(BaseModel):
    role: Role
    assigned_queues: Optional[List[str]] = None


class IdNumberIssueRequest(BaseModel):
    role: Role
    assigned_email: str = Field(..., min_length=5, max_length=200)
    assigned_queues: List[str] = Field(default_factory=list)


class IdNumberSummary(BaseModel):
    record_id: str
    role: Role
    id_hint: str
    status: str  # unused, active, revoked
    assigned_user_id: Optional[str] = None
    assigned_email: Optional[str] = None
    assigned_queues: List[str] = Field(default_factory=list)
    created_at: str
    used_at: Optional[str] = None


class IdNumberIssuedResponse(IdNumberSummary):
    plaintext_id_number: str


class SourceReference(BaseModel):
    document_id: str
    title: str = ""
    filename: str
    scope: DocumentScope
    score: float = 0.0


class DiagnosticResult(BaseModel):
    request_id: str
    tool_name: str
    domain: str
    classification: ToolClassification
    simulated: bool = True
    status: str  # passed, failed, inconclusive, timeout
    summary: str
    details: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=utc_now_iso)


class VerificationResult(BaseModel):
    verified: bool
    status: str  # passed, failed, inconclusive
    check_name: str
    summary: str
    details: Dict[str, Any] = Field(default_factory=dict)
    simulated: bool = True
    timestamp: str = Field(default_factory=utc_now_iso)


class ApprovalRequestModel(BaseModel):
    approval_id: str
    conversation_id: str
    user_id: str
    action_name: str
    domain: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    parameters_hash: str
    reason: str
    impact_description: str
    status: ApprovalStatus = ApprovalStatus.PENDING
    expires_at: str
    decided_at: Optional[str] = None
    decided_by: Optional[str] = None
    execution_result: Optional[DiagnosticResult] = None
    verification_result: Optional[VerificationResult] = None
    created_at: str = Field(default_factory=utc_now_iso)


class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(approve|reject)$")
    expected_action_name: Optional[str] = None
    expected_parameters: Optional[Dict[str, Any]] = None


class ActivityStep(BaseModel):
    step: str
    label: str
    status: str = "completed"  # completed, running, blocked, failed


class ConversationMessage(BaseModel):
    message_id: str
    role: str  # user, assistant, system
    content: str
    created_at: str = Field(default_factory=utc_now_iso)
    category: Optional[IssueCategory] = None
    urgency: Optional[Priority] = None
    selected_specialist: Optional[str] = None
    activity_trace: List[ActivityStep] = Field(default_factory=list)
    sources: List[SourceReference] = Field(default_factory=list)
    diagnostics: List[DiagnosticResult] = Field(default_factory=list)
    approval_request: Optional[ApprovalRequestModel] = None
    verification: Optional[VerificationResult] = None
    ticket_id: Optional[str] = None
    resolution_status: Optional[str] = None
    escalation_reason: Optional[str] = None
    evidence_warning: Optional[str] = None
    intent: Optional[str] = None
    priority_reason: Optional[str] = None
    offline_mode: bool = False
    detected_language: Optional[str] = None
    detected_language_name: Optional[str] = None
    language_confidence: Optional[float] = None
    language_detection_source: Optional[str] = None
    language_status: Optional[str] = None
    language_fallback: bool = False
    feedback_rating: Optional[str] = None  # up, down
    feedback_comment: Optional[str] = None
    attachments: List[Dict[str, Any]] = Field(default_factory=list)


class ConversationCreateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=160)


class ChatTurnRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


class ConversationSummary(BaseModel):
    conversation_id: str
    owner_user_id: str
    title: str
    category: IssueCategory = IssueCategory.UNKNOWN
    urgency: Optional[Priority] = None
    workflow_status: str = "new"
    selected_specialist: Optional[str] = None
    ticket_id: Optional[str] = None
    detected_language: Optional[str] = None
    detected_language_name: Optional[str] = None
    language_status: Optional[str] = None
    language_fallback: bool = False
    created_at: str
    updated_at: str


class ConversationDetail(ConversationSummary):
    messages: List[ConversationMessage] = Field(default_factory=list)
    attached_documents: List[Dict[str, Any]] = Field(default_factory=list)
    latest_sources: List[SourceReference] = Field(default_factory=list)
    latest_diagnostics: List[DiagnosticResult] = Field(default_factory=list)
    active_approval: Optional[ApprovalRequestModel] = None
    latest_verification: Optional[VerificationResult] = None


class DocumentRecord(BaseModel):
    document_id: str
    title: str = ""
    filename: str
    content_type: str
    size_bytes: int
    scope: DocumentScope
    owner_user_id: str
    conversation_id: Optional[str] = None
    category: str = "general"
    chunk_count: int = 0
    ingestion_status: str = "indexed"  # indexed, failed
    parse_error: Optional[str] = None
    created_at: str = Field(default_factory=utc_now_iso)


class TicketNote(BaseModel):
    note_id: str
    author_id: str
    author_name: str
    author_role: Role
    content: str
    internal: bool = False
    created_at: str = Field(default_factory=utc_now_iso)


class TicketHistoryEntry(BaseModel):
    timestamp: str = Field(default_factory=utc_now_iso)
    actor_id: str
    actor_role: str
    action: str
    from_status: Optional[TicketStatus] = None
    to_status: Optional[TicketStatus] = None
    note: Optional[str] = None


class TicketModel(BaseModel):
    ticket_id: str
    title: str
    description: str
    category: IssueCategory
    priority: Priority
    priority_reason: Optional[str] = None
    status: TicketStatus = TicketStatus.OPEN
    requester_id: str
    requester_name: str
    requester_email: str
    assigned_queue: str
    assigned_to_id: Optional[str] = None
    assigned_to_name: Optional[str] = None
    conversation_id: Optional[str] = None
    conversation_summary: Optional[str] = None
    source_references: List[SourceReference] = Field(default_factory=list)
    diagnostic_evidence: List[DiagnosticResult] = Field(default_factory=list)
    notes: List[TicketNote] = Field(default_factory=list)
    resolution_notes: Optional[str] = None
    escalation_reason: Optional[str] = None
    history: List[TicketHistoryEntry] = Field(default_factory=list)
    first_response_due_at: Optional[str] = None
    resolution_due_at: Optional[str] = None
    first_responded_at: Optional[str] = None
    resolved_at: Optional[str] = None
    is_overdue: bool = False
    overdue_escalated: bool = False
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class TicketCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=4000)
    category: IssueCategory = IssueCategory.UNKNOWN
    priority: Priority = Priority.P3
    priority_reason: Optional[str] = None
    conversation_id: Optional[str] = None
    force_new: bool = False


class TicketUpdateRequest(BaseModel):
    status: Optional[TicketStatus] = None
    assigned_to_id: Optional[str] = None
    assigned_queue: Optional[str] = None
    priority: Optional[Priority] = None
    note: Optional[str] = Field(default=None, max_length=2000)
    internal_note: bool = False
    resolution_notes: Optional[str] = Field(default=None, max_length=2000)
    escalation_reason: Optional[str] = Field(default=None, max_length=1000)


class AuditEvent(BaseModel):
    event_id: str
    event_type: str
    actor_user_id: Optional[str] = None
    actor_role: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    outcome: str = "success"
    details: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=utc_now_iso)


class NotificationModel(BaseModel):
    notification_id: str
    user_id: str
    title: str
    message: str
    ticket_id: Optional[str] = None
    category: str = "ticket"
    read: bool = False
    created_at: str = Field(default_factory=utc_now_iso)


class FeedbackRequest(BaseModel):
    rating: str = Field(..., pattern="^(up|down)$")
    comment: Optional[str] = Field(default=None, max_length=1000)


class KnowledgeGapEntry(BaseModel):
    gap_id: str
    group_key: str
    topic: str
    reason: str  # thumbs_down, no_approved_guidance
    count: int = 1
    sample_queries: List[str] = Field(default_factory=list)
    comments: List[str] = Field(default_factory=list)
    latest_at: str = Field(default_factory=utc_now_iso)


class TicketAIAssistResponse(BaseModel):
    ticket_id: str
    summary: str
    suggested_reply: str
    sources: List[SourceReference] = Field(default_factory=list)
    offline_mode: bool = False
