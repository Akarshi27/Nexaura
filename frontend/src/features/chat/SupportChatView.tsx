import { useRef, useState, type FormEvent, type KeyboardEvent } from 'react';
import { AssistantMascot } from '../../components/AssistantMascot';
import { IconArrowLeft, IconDocument, IconPanel, IconPaperclip, IconSend } from '../../components/Icons';
import { ApiError, api } from '../../services/api';
import type {
  ApprovalRequestModel,
  ConversationDetail,
  ConversationMessage,
  SourceReference,
  UserPublic,
} from '../../types/api';

interface SupportChatViewProps {
  user: UserPublic;
  conversation: ConversationDetail | null;
  onConversationUpdated: (conv: ConversationDetail) => void;
  onStartNewWithPrompt: (prompt: string) => Promise<void>;
  onOpenTicket: (ticketId: string) => void;
}

const SUGGESTED_PROMPTS = [
  'My VPN remains stuck on Connecting for vpn.northstar.example on laptop-042.',
  'The approved Northstar VPN application will not open on laptop-042.',
  'My laptop camera is not detected in Teams on laptop-042.',
  'I cannot access the HR portal with my account.',
];

function formatTime(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch {
    return '';
  }
}

function formatHumanReadableText(text: string): string {
  if (!text) return '';
  const cleanedLines = text
    .split(/\r?\n/)
    .map((raw) => {
      let line = raw.trimEnd();
      if (/^\s*[-*_]{3,}\s*$/.test(line)) return '';
      line = line.replace(/^\s*#{1,6}\s+/, '');
      line = line.replace(/^\s*[-*]\s+/, '• ');
      line = line.replace(/\*\*/g, '').replace(/__/g, '').replace(/`/g, '');
      line = line.replace(/(?<!\w)\*([^\n*]+?)\*(?!\w)/g, '$1');
      line = line.replace(/\b([a-zA-Z0-9]+(?:_[a-zA-Z0-9]+)+)\b/g, (m) => m.replace(/_/g, ' '));
      line = line.replace(/\s+--\s+/g, ': ');
      return line;
    });
  return cleanedLines.join('\n').replace(/\n{3,}/g, '\n\n').trim();
}

function statusBadgeClass(status?: string | null): string {
  if (!status) return 'badge';
  if (status === 'resolved' || status === 'passed' || status === 'executed') return 'badge badge-success';
  if (status === 'awaiting_approval' || status === 'waiting_for_user' || status === 'pending') return 'badge badge-warning';
  if (status === 'escalated' || status === 'failed' || status === 'rejected' || status === 'expired') return 'badge badge-danger';
  return 'badge badge-blue';
}

export function SupportChatView({
  user,
  conversation,
  onConversationUpdated,
  onStartNewWithPrompt,
  onOpenTicket,
}: SupportChatViewProps) {
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [chatError, setChatError] = useState<string | null>(null);
  const [decidingId, setDecidingId] = useState<string | null>(null);
  const [contextOpen, setContextOpen] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const firstName = user.full_name.split(' ')[0] || user.full_name;
  const messages = conversation?.messages || [];
  const isEmpty = !conversation || messages.length === 0;

  async function handleSendText(text: string) {
    const trimmed = text.trim();
    if (!trimmed || sending) return;
    setChatError(null);
    setSending(true);
    try {
      if (!conversation) {
        await onStartNewWithPrompt(trimmed);
      } else {
        const updated = await api.sendMessage(conversation.conversation_id, trimmed);
        onConversationUpdated(updated);
      }
      setInput('');
    } catch (err) {
      setChatError(err instanceof ApiError ? err.message : 'Unable to send message.');
    } finally {
      setSending(false);
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void handleSendText(input);
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      void handleSendText(input);
    }
  }

  async function handleFileSelected(file: File | undefined) {
    if (!file) return;
    setUploadError(null);
    setUploading(true);
    try {
      let targetConv = conversation;
      if (!targetConv) {
        targetConv = await api.createConversation(`Attachment: ${file.name}`);
        onConversationUpdated(targetConv);
      }
      await api.uploadConversationDocument(targetConv.conversation_id, file);
      const refreshed = await api.getConversation(targetConv.conversation_id);
      onConversationUpdated(refreshed);
      setContextOpen(true);
    } catch (err) {
      setUploadError(err instanceof ApiError ? err.message : 'Document upload failed.');
    } finally {
      setUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  }

  async function handleApprovalDecision(approval: ApprovalRequestModel, decision: 'approve' | 'reject') {
    if (!conversation) return;
    setDecidingId(approval.approval_id);
    setChatError(null);
    try {
      await api.decideApproval(
        approval.approval_id,
        decision,
        approval.action_name,
        approval.parameters,
      );
      const refreshed = await api.getConversation(conversation.conversation_id);
      onConversationUpdated(refreshed);
      setContextOpen(true);
    } catch (err) {
      setChatError(err instanceof ApiError ? err.message : 'Approval action failed.');
    } finally {
      setDecidingId(null);
    }
  }

  async function handleFeedback(messageId: string, rating: 'up' | 'down', comment?: string) {
    if (!conversation) return;
    try {
      await api.submitMessageFeedback(conversation.conversation_id, messageId, rating, comment);
      const refreshed = await api.getConversation(conversation.conversation_id);
      onConversationUpdated(refreshed);
    } catch (err) {
      setChatError(err instanceof ApiError ? err.message : 'Unable to save feedback.');
    }
  }
  async function handleConfirmResolved(resolved: boolean) {
    if (!conversation) return;
    try {
      const refreshed = await api.confirmConversationResolved(conversation.conversation_id, resolved);
      onConversationUpdated(refreshed);
    } catch (err) {
      setChatError(err instanceof ApiError ? err.message : 'Unable to update resolution state.');
    }
  }

  return (
    <div className="chat-layout-wrap" style={{ display: 'flex', height: '100%', minHeight: 0, minWidth: 0, flex: 1, overflow: 'hidden' }}>
      <section className="main-stage chat-stage" style={{ flex: 1 }}>
        <header className="stage-header">
          <div className="stage-title-wrap">
            <h2 className="stage-title">{conversation ? conversation.title : 'Support Conversation'}</h2>
            {conversation && conversation.category !== 'unknown' && (
              <span className="badge badge-navy">{conversation.category.replace('_', ' ')}</span>
            )}
            {conversation && conversation.urgency && (
              <span className="badge tabular">{conversation.urgency}</span>
            )}
            {conversation && (
              <span className={statusBadgeClass(conversation.workflow_status)}>
                {conversation.workflow_status.replace(/_/g, ' ')}
              </span>
            )}
          </div>
          <div className="badge-row">
            {conversation?.ticket_id && (
              <button
                type="button"
                className="btn btn-secondary btn-sm tabular"
                onClick={() => onOpenTicket(conversation.ticket_id!)}
              >
                Ticket {conversation.ticket_id}
              </button>
            )}
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setContextOpen((prev) => !prev)}
              aria-expanded={contextOpen}
            >
              <IconPanel size={14} />
              <span>{contextOpen ? 'Hide details' : 'Context'}</span>
            </button>
          </div>
        </header>

        <div className="chat-scroll">
          <div className="chat-inner">
            {isEmpty ? (
              <div className="welcome-wrap">
                <AssistantMascot size={114} />
                <h1 className="welcome-heading">Hi {firstName}, how can I help you today?</h1>
                <p className="welcome-sub">
                  Describe a workplace network, hardware, software, or account access issue, or attach a PDF, DOCX, TXT, or Markdown document for grounded troubleshooting.
                </p>
                <div className="suggested-prompts">
                  {SUGGESTED_PROMPTS.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      className="prompt-chip"
                      onClick={() => void handleSendText(prompt)}
                      disabled={sending}
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => (
                <MessageItem
                  key={msg.message_id}
                  msg={msg}
                  user={user}
                  decidingId={decidingId}
                  onDecision={handleApprovalDecision}
                  onConfirmResolved={handleConfirmResolved}
                  onFeedback={handleFeedback}
                  onOpenTicket={onOpenTicket}
                />
              ))
            )}

            {sending && (
              <div className="msg-row assistant" aria-live="polite">
                <div className="msg-avatar-row assistant">
                  <div className="chat-avatar assistant-avatar" aria-hidden="true">
                    <AssistantMascot size={30} withHalo={false} />
                  </div>
                  <div className="msg-bubble-col assistant">
                    <div className="assistant-block">
                      <div className="assistant-head">
                        <span className="assistant-identity">NEXAURA Orchestrator</span>
                        <span className="badge badge-blue">Processing</span>
                      </div>
                      <div className="assistant-prose">
                        Classifying issue, retrieving authorized knowledge, and running scoped simulated checks...
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>

        <div className="composer-wrap">
          <div className="composer-inner">
            {chatError && (
              <div className="alert alert-danger" role="alert">
                {chatError}
              </div>
            )}
            {uploadError && (
              <div className="alert alert-danger" role="alert">
                {uploadError}
              </div>
            )}

            {conversation && conversation.attached_documents.length > 0 && (
              <div className="attachment-bar" aria-label="Private conversation attachments">
                {conversation.attached_documents.map((doc) => (
                  <span key={doc.document_id} className="attachment-chip">
                    <IconDocument size={13} />
                    <span>{doc.filename}</span>
                    <span className="badge">Private upload ({doc.chunk_count} chunks)</span>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      style={{ padding: '1px 6px', fontSize: 11 }}
                      onClick={() => void api.downloadDocument(doc.document_id, doc.filename)}
                    >
                      Download
                    </button>
                  </span>
                ))}
              </div>
            )}

            <form className="composer-box" onSubmit={handleSubmit}>
              <textarea
                className="composer-textarea"
                placeholder="Describe your IT issue or ask a question about an attached document..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                rows={2}
                aria-label="Support message input"
              />
              <div className="composer-controls">
                <div className="composer-left-tools">
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".pdf,.docx,.txt,.md,.png,.jpg,.jpeg"
                    style={{ display: 'none' }}
                    onChange={(e) => void handleFileSelected(e.target.files?.[0])}
                  />
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={uploading}
                  >
                    <IconPaperclip size={14} />
                    <span>{uploading ? 'Indexing...' : 'Attach file'}</span>
                  </button>
                  <span className="composer-hint">
                    Private to this conversation (PDF, DOCX, TXT, MD, PNG, JPG). Do not enter passwords or MFA codes, or upload screenshots showing secrets.
                  </span>
                </div>
                <button type="submit" className="btn btn-navy btn-sm composer-send-btn" disabled={sending || !input.trim()}>
                  <IconSend size={14} />
                  <span>{sending ? 'Sending...' : 'Send'}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      </section>

      {contextOpen && conversation && (
        <aside className="context-panel" aria-label="Contextual workflow details">
          <div className="context-panel-header">
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setContextOpen(false)}
              aria-label="Hide details"
            >
              <IconArrowLeft size={15} />
              <span>Hide details</span>
            </button>
            <div className="stage-title-wrap">
              <span className="stage-title">Context &amp; Workflow Details</span>
              <span className="badge badge-navy">{conversation.category.replace(/_/g, ' ')}</span>
            </div>
          </div>

          <div className="context-panel-body">
            <div className="context-section">
              <div className="section-subhead">Issue Summary</div>
              <div className="kv-grid">
                <span className="kv-key">Category</span>
                <span>{conversation.category.replace(/_/g, ' ')}</span>
                <span className="kv-key">Urgency</span>
                <span className="tabular">{conversation.urgency || 'None'}</span>
                <span className="kv-key">Status</span>
                <span>{conversation.workflow_status.replace(/_/g, ' ')}</span>
                <span className="kv-key">Specialist</span>
                <span>{conversation.selected_specialist || 'Pending triage'}</span>
                <span className="kv-key">Language</span>
                <span>
                  {conversation.detected_language_name || conversation.detected_language || 'English'}
                  {conversation.language_status === 'failed'
                    ? ' (detection unavailable)'
                    : conversation.language_status === 'fallback' || conversation.language_fallback
                      ? ' (fallback)'
                      : ''}
                </span>
              </div>
            </div>

            <div className="context-section">
              <div className="section-subhead">Knowledge Sources ({conversation.latest_sources.length})</div>
              {conversation.latest_sources.length === 0 ? (
                <div className="composer-hint">No sources retrieved in the latest turn.</div>
              ) : (
                <div className="evidence-list">
                  {conversation.latest_sources.map((src, idx) => (
                    <SourceCard key={`${src.document_id}-${idx}`} source={src} />
                  ))}
                </div>
              )}
            </div>

            <div className="context-section">
              <div className="section-subhead">Simulated Diagnostics ({conversation.latest_diagnostics.length})</div>
              {conversation.latest_diagnostics.length === 0 ? (
                <div className="composer-hint">No diagnostics run yet.</div>
              ) : (
                <div className="evidence-list">
                  <div className="composer-hint">
                    Simulated check: passed = no problem found, failed = a problem was found, inconclusive or timeout = could not tell. Nothing on your real device is inspected.
                  </div>
                  {conversation.latest_diagnostics.map((diag) => (
                    <div key={diag.request_id} className="diag-row">
                      <div className="evidence-head">
                        <strong>{diag.tool_name.replace(/_/g, ' ')}</strong>
                        <span className={statusBadgeClass(diag.status)}>{diag.status}</span>
                      </div>
                      <div>{diag.summary}</div>
                      <div className="composer-hint tabular" style={{ marginTop: 4 }}>
                        Simulated | {diag.request_id}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {conversation.ticket_id && (
              <div className="context-section">
                <div className="section-subhead">Linked Ticket</div>
                <div className="kv-grid">
                  <span className="kv-key">Ticket ID</span>
                  <span className="tabular">{conversation.ticket_id}</span>
                </div>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  style={{ marginTop: 8 }}
                  onClick={() => onOpenTicket(conversation.ticket_id!)}
                >
                  Open ticket detail
                </button>
              </div>
            )}
          </div>
        </aside>
      )}
    </div>
  );
}

function SourceCard({ source }: { source: SourceReference }) {
  const displayTitle = source.title || source.filename;
  return (
    <div className="evidence-row" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
      <strong>{displayTitle}</strong>
      <span className="badge tabular">{source.score.toFixed(2)}</span>
    </div>
  );
}

interface MessageItemProps {
  msg: ConversationMessage;
  user: UserPublic;
  decidingId: string | null;
  onDecision: (approval: ApprovalRequestModel, decision: 'approve' | 'reject') => void;
  onConfirmResolved: (resolved: boolean) => void;
  onFeedback: (messageId: string, rating: 'up' | 'down', comment?: string) => void;
  onOpenTicket: (ticketId: string) => void;
}

function getUserInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return 'U';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

function MessageItem({ msg, user, decidingId, onDecision, onConfirmResolved, onFeedback, onOpenTicket }: MessageItemProps) {
  const [feedbackOpen, setFeedbackOpen] = useState(false);
  const [feedbackComment, setFeedbackComment] = useState('');
  if (msg.role === 'user') {
    return (
      <div className="msg-row user">
        <div className="msg-avatar-row user">
          <div className="msg-bubble-col user">
            <div className="user-bubble">{msg.content}</div>
            <div className="msg-meta-time tabular">{formatTime(msg.created_at)}</div>
          </div>
          <div className="chat-avatar user-avatar" title={user.full_name} aria-label={`${user.full_name} profile`}>
            <span className="user-avatar-initials">{getUserInitials(user.full_name)}</span>
          </div>
        </div>
      </div>
    );
  }

  const approval = msg.approval_request;
  const verification = msg.verification;

  return (
    <div className="msg-row assistant">
      <div className="msg-avatar-row assistant">
        <div className="chat-avatar assistant-avatar" aria-label="NEXAURA Assistant profile">
          <AssistantMascot size={30} withHalo={false} />
        </div>
        <div className="msg-bubble-col assistant">
          <div className="assistant-block">
            <div className="assistant-head">
              <div className="assistant-identity">
                <span>{msg.selected_specialist || 'NEXAURA Orchestrator'}</span>
                {msg.category && msg.category !== 'unknown' && (
                  <span className="badge">{msg.category.replace('_', ' ')}</span>
                )}
                {msg.urgency && <span className="badge tabular">{msg.urgency}</span>}
                {msg.language_status === 'failed' ? (
                  <span className="badge badge-warning" title="Language detection unavailable">
                    Language detection unavailable, replying in English
                  </span>
                ) : msg.language_status === 'fallback' || (!msg.language_status && msg.language_fallback) ? (
                  <span className="badge" title="Language signal was unclear or low confidence">
                    Language unclear, replying in {msg.detected_language_name || msg.detected_language || 'English'}
                  </span>
                ) : (
                  msg.detected_language &&
                  msg.detected_language !== 'en' && (
                    <span className="badge badge-blue" title="Response aligned to user input language">
                      {msg.detected_language_name || msg.detected_language.toUpperCase()}
                    </span>
                  )
                )}
                {msg.offline_mode && user.role !== 'employee' && (
                  <span className="badge badge-warning">Offline mode</span>
                )}
              </div>
              <span className="composer-hint tabular">{formatTime(msg.created_at)}</span>
            </div>

            {msg.activity_trace.length > 0 && (
              <div className="activity-strip" aria-label="Agent workflow steps">
                {msg.activity_trace.map((step, i) => (
                  <span key={`${step.step}-${i}`} className="activity-step">
                    {step.label}
                  </span>
                ))}
              </div>
            )}

            <div className="assistant-prose">{formatHumanReadableText(msg.content)}</div>

            {msg.evidence_warning && (
              <div className="alert alert-warning" style={{ marginBottom: 0 }}>
                {msg.evidence_warning}
              </div>
            )}

            {msg.sources.length > 0 && (
              <div>
                <div className="section-subhead">Retrieved Evidence ({msg.sources.length})</div>
                <div className="evidence-list">
                  {msg.sources.map((src, idx) => (
                    <SourceCard key={`${src.document_id}-${idx}`} source={src} />
                  ))}
                </div>
              </div>
            )}

            {msg.diagnostics.length > 0 && (
              <div>
                <div className="section-subhead">Simulated Diagnostic Output</div>
                <div className="composer-hint" style={{ marginBottom: 6 }}>
                  Simulated check: passed = no problem found, failed = a problem was found, inconclusive or timeout = could not tell. Nothing on your real device is inspected.
                </div>
                <div className="evidence-list">
                  {msg.diagnostics.map((d) => (
                    <div key={d.request_id} className="diag-row">
                      <div className="evidence-head">
                        <span>
                          <strong>{d.tool_name.replace(/_/g, ' ')}</strong> ({d.domain.replace(/_/g, ' ')})
                        </span>
                        <span className={statusBadgeClass(d.status)}>
                          Simulated: {d.status}
                        </span>
                      </div>
                      <div>{d.summary}</div>
                      <div className="composer-hint tabular" style={{ marginTop: 3 }}>
                        Request ID: {d.request_id}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {approval && (
              <div className="approval-box">
                <div className="evidence-head">
                  <strong>
                    Approval Gate: <span>{approval.action_name.replace(/_/g, ' ')}</span>
                  </strong>
                  <span className={statusBadgeClass(approval.status)}>{approval.status}</span>
                </div>
                <div>
                  <strong>Reason:</strong> {approval.reason}
                </div>
                <div>
                  <strong>Simulated impact:</strong> {approval.impact_description}
                </div>
                <div className="approval-params">{JSON.stringify(approval.parameters)}</div>
                {approval.status === 'pending' && (
                  <div className="approval-actions">
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      disabled={decidingId === approval.approval_id}
                      onClick={() => onDecision(approval, 'approve')}
                    >
                      {decidingId === approval.approval_id ? 'Executing...' : 'Approve simulated action'}
                    </button>
                    <button
                      type="button"
                      className="btn btn-danger btn-sm"
                      disabled={decidingId === approval.approval_id}
                      onClick={() => onDecision(approval, 'reject')}
                    >
                      Reject
                    </button>
                    <span className="composer-hint">
                      Expires {formatTime(approval.expires_at)}
                    </span>
                  </div>
                )}
              </div>
            )}

            {verification && (
              <div className={`verification-box ${verification.verified ? 'passed' : 'failed'}`}>
                <div className="evidence-head">
                  <strong>
                    Post-Action Verification (<span>{verification.check_name.replace(/_/g, ' ')}</span>)
                  </strong>
                  <span className={statusBadgeClass(verification.status)}>
                    {verification.status}
                  </span>
                </div>
                <div>{verification.summary}</div>
                {verification.verified && (
                  <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
                    <button type="button" className="btn btn-success btn-sm" onClick={() => onConfirmResolved(true)}>
                      Confirm issue is fixed
                    </button>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => onConfirmResolved(false)}>
                      Still experiencing issue
                    </button>
                  </div>
                )}
              </div>
            )}

            {msg.ticket_id && (
              <div className="alert alert-warning" style={{ marginBottom: 0, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
                <span>
                  <strong>Ticket {msg.ticket_id}</strong> ({msg.resolution_status || 'open'})
                  {msg.escalation_reason ? `: ${msg.escalation_reason}` : ''}
                </span>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => onOpenTicket(msg.ticket_id!)}>
                  View ticket
                </button>
              </div>
            )}

            <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 6 }}>
              <button
                type="button"
                className={`btn btn-sm ${msg.feedback_rating === 'up' ? 'btn-success' : 'btn-secondary'}`}
                onClick={() => onFeedback(msg.message_id, 'up')}
                aria-label="Helpful answer"
              >
                Thumbs up
              </button>
              <button
                type="button"
                className={`btn btn-sm ${msg.feedback_rating === 'down' ? 'btn-danger' : 'btn-secondary'}`}
                onClick={() => {
                  setFeedbackOpen(true);
                  onFeedback(msg.message_id, 'down');
                }}
                aria-label="Unhelpful answer"
              >
                Thumbs down
              </button>
              {msg.feedback_rating && (
                <span className="composer-hint">Feedback recorded ({msg.feedback_rating})</span>
              )}
            </div>
            {feedbackOpen && (
              <div style={{ display: 'flex', gap: 6, marginTop: 4 }}>
                <input
                  type="text"
                  className="text-input"
                  placeholder="Optional feedback comment (no passwords/secrets)..."
                  value={feedbackComment}
                  onChange={(e) => setFeedbackComment(e.target.value)}
                />
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={() => {
                    onFeedback(msg.message_id, msg.feedback_rating || 'down', feedbackComment);
                    setFeedbackOpen(false);
                  }}
                >
                  Save
                </button>
              </div>
            )}
          </div>
          <div className="msg-meta-time tabular">{formatTime(msg.created_at)}</div>
        </div>
      </div>
    </div>
  );
}
