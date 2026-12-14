export type Role = 'employee' | 'support_engineer' | 'admin' | 'super_admin';

export type IssueCategory =
  | 'network'
  | 'hardware'
  | 'software'
  | 'identity_access'
  | 'security'
  | 'knowledge_general'
  | 'unknown';

export type Priority = 'P1' | 'P2' | 'P3' | 'P4';

export type TicketStatus =
  | 'Open'
  | 'In Progress'
  | 'Waiting for User'
  | 'Escalated'
  | 'Resolved'
  | 'Closed';

export type ApprovalStatus = 'pending' | 'approved' | 'rejected' | 'expired' | 'executed';

export interface UserPublic {
  user_id: string;
  email: string;
  full_name: string;
  department: string;
  role: Role;
  assigned_queues?: string[];
  id_number_hint?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface IdNumberSummary {
  record_id: string;
  role: Role;
  id_hint: string;
  status: string;
  assigned_user_id?: string | null;
  assigned_email?: string | null;
  assigned_queues: string[];
  created_at: string;
  used_at?: string | null;
}

export interface IdNumberIssuedResponse extends IdNumberSummary {
  plaintext_id_number: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserPublic;
}

export interface DemoAccountHint {
  email: string;
  full_name: string;
  role: Role;
  department: string;
}

export interface SourceReference {
  document_id: string;
  title?: string;
  filename: string;
  scope: 'shared' | 'conversation';
  score: number;
}

export interface DiagnosticResult {
  request_id: string;
  tool_name: string;
  domain: string;
  classification: 'read_only' | 'state_changing';
  simulated: boolean;
  status: 'passed' | 'failed' | 'inconclusive' | 'timeout';
  summary: string;
  details: Record<string, unknown>;
  timestamp: string;
}

export interface VerificationResult {
  verified: boolean;
  status: 'passed' | 'failed' | 'inconclusive';
  check_name: string;
  summary: string;
  details: Record<string, unknown>;
  simulated: boolean;
  timestamp: string;
}

export interface ApprovalRequestModel {
  approval_id: string;
  conversation_id: string;
  user_id: string;
  action_name: string;
  domain: string;
  parameters: Record<string, unknown>;
  parameters_hash: string;
  reason: string;
  impact_description: string;
  status: ApprovalStatus;
  expires_at: string;
  decided_at?: string | null;
  decided_by?: string | null;
  execution_result?: DiagnosticResult | null;
  verification_result?: VerificationResult | null;
  created_at: string;
}

export interface ActivityStep {
  step: string;
  label: string;
  status: string;
}

export interface ConversationMessage {
  message_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  created_at: string;
  category?: IssueCategory | null;
  urgency?: Priority | null;
  selected_specialist?: string | null;
  activity_trace: ActivityStep[];
  sources: SourceReference[];
  diagnostics: DiagnosticResult[];
  approval_request?: ApprovalRequestModel | null;
  verification?: VerificationResult | null;
  ticket_id?: string | null;
  resolution_status?: string | null;
  escalation_reason?: string | null;
  evidence_warning?: string | null;
  intent?: string | null;
  priority_reason?: string | null;
  offline_mode?: boolean;
  detected_language?: string | null;
  detected_language_name?: string | null;
  language_confidence?: number | null;
  language_detection_source?: string | null;
  language_status?: 'detected' | 'fallback' | 'failed' | null;
  language_fallback?: boolean;
  feedback_rating?: 'up' | 'down' | null;
  feedback_comment?: string | null;
}

export interface AttachedDocumentSummary {
  document_id: string;
  filename: string;
  size_bytes: number;
  chunk_count: number;
  scope: 'shared' | 'conversation';
  ingestion_status: string;
  created_at: string;
}

export interface ConversationSummary {
  conversation_id: string;
  owner_user_id: string;
  title: string;
  category: IssueCategory;
  urgency?: Priority | null;
  workflow_status: string;
  selected_specialist?: string | null;
  ticket_id?: string | null;
  detected_language?: string | null;
  detected_language_name?: string | null;
  language_status?: 'detected' | 'fallback' | 'failed' | null;
  language_fallback?: boolean;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail extends ConversationSummary {
  messages: ConversationMessage[];
  attached_documents: AttachedDocumentSummary[];
  latest_sources: SourceReference[];
  latest_diagnostics: DiagnosticResult[];
  active_approval?: ApprovalRequestModel | null;
  latest_verification?: VerificationResult | null;
}

export interface DocumentRecord {
  document_id: string;
  title?: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  scope: 'shared' | 'conversation';
  owner_user_id: string;
  conversation_id?: string | null;
  category: string;
  chunk_count: number;
  ingestion_status: string;
  parse_error?: string | null;
  created_at: string;
}

export interface TicketNote {
  note_id: string;
  author_id: string;
  author_name: string;
  author_role: Role;
  content: string;
  internal: boolean;
  created_at: string;
}

export interface TicketHistoryEntry {
  timestamp: string;
  actor_id: string;
  actor_role: string;
  action: string;
  from_status?: TicketStatus | null;
  to_status?: TicketStatus | null;
  note?: string | null;
}

export interface TicketModel {
  ticket_id: string;
  title: string;
  description: string;
  category: IssueCategory;
  priority: Priority;
  priority_reason?: string | null;
  status: TicketStatus;
  requester_id: string;
  requester_name: string;
  requester_email: string;
  assigned_queue: string;
  assigned_to_id?: string | null;
  assigned_to_name?: string | null;
  conversation_id?: string | null;
  conversation_summary?: string | null;
  source_references: SourceReference[];
  diagnostic_evidence: DiagnosticResult[];
  notes: TicketNote[];
  resolution_notes?: string | null;
  escalation_reason?: string | null;
  history: TicketHistoryEntry[];
  first_response_due_at?: string | null;
  resolution_due_at?: string | null;
  first_responded_at?: string | null;
  resolved_at?: string | null;
  is_overdue?: boolean;
  overdue_escalated?: boolean;
  created_at: string;
  updated_at: string;
}

export interface NotificationModel {
  notification_id: string;
  user_id: string;
  title: string;
  message: string;
  ticket_id?: string | null;
  category: string;
  read: boolean;
  created_at: string;
}

export interface KnowledgeGapEntry {
  gap_id: string;
  group_key: string;
  topic: string;
  reason: string;
  count: number;
  sample_queries: string[];
  comments: string[];
  latest_at: string;
}

export interface AdminAnalytics {
  total_tickets: number;
  volume_over_time: { date: string; count: number }[];
  by_priority: Record<string, number>;
  by_category: Record<string, number>;
  by_status: Record<string, number>;
  avg_resolution_hours: number | null;
  sla_breaches: number;
}

export interface TicketAIAssistResponse {
  ticket_id: string;
  summary: string;
  suggested_reply: string;
  sources: SourceReference[];
  offline_mode: boolean;
}

export interface AssigneeOption {
  user_id: string;
  full_name: string;
  email: string;
  role: Role;
}

export interface AuditEvent {
  event_id: string;
  event_type: string;
  actor_user_id?: string | null;
  actor_role?: string | null;
  resource_type?: string | null;
  resource_id?: string | null;
  outcome: string;
  details: Record<string, unknown>;
  timestamp: string;
}

export interface SystemStatus {
  mongodb_connected: boolean;
  llm_provider: string;
  llm_model: string;
  llm_configured?: boolean;
  llm_last_error?: string | null;
  llm_last_error_at?: string | null;
  llm_last_success_at?: string | null;
  counts: Record<string, number>;
}
