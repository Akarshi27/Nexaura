import { useEffect, useState, type FormEvent } from 'react';
import { ApiError, api } from '../../services/api';
import type {
  AssigneeOption,
  IssueCategory,
  Priority,
  TicketAIAssistResponse,
  TicketModel,
  TicketStatus,
  UserPublic,
} from '../../types/api';

function formatSlaBadge(t: TicketModel): { label: string; overdue: boolean } | null {
  if (t.status === 'Resolved' || t.status === 'Closed') {
    return { label: 'SLA Met', overdue: false };
  }
  if (t.is_overdue) {
    return { label: 'Overdue', overdue: true };
  }
  if (!t.resolution_due_at) return null;
  const diffMs = new Date(t.resolution_due_at).getTime() - Date.now();
  if (diffMs <= 0) {
    return { label: 'Overdue', overdue: true };
  }
  const totalMins = Math.ceil(diffMs / 60000);
  if (totalMins < 60) {
    return { label: `${totalMins}m left`, overdue: false };
  }
  const hours = Math.floor(totalMins / 60);
  const mins = totalMins % 60;
  if (hours < 24) {
    return { label: mins ? `${hours}h ${mins}m left` : `${hours}h left`, overdue: false };
  }
  const days = Math.floor(hours / 24);
  const remH = hours % 24;
  return { label: remH ? `${days}d ${remH}h left` : `${days}d left`, overdue: false };
}

interface TicketsViewProps {
  user: UserPublic;
  mode: 'my' | 'queue';
  initialTicketId?: string | null;
}

const VALID_NEXT_STATUSES: Record<TicketStatus, TicketStatus[]> = {
  Open: ['In Progress', 'Waiting for User', 'Escalated', 'Resolved'],
  'In Progress': ['Waiting for User', 'Escalated', 'Resolved'],
  'Waiting for User': ['In Progress', 'Escalated', 'Resolved'],
  Escalated: ['In Progress', 'Waiting for User', 'Resolved'],
  Resolved: ['Closed', 'In Progress'],
  Closed: [],
};

export function TicketsView({ user, mode, initialTicketId }: TicketsViewProps) {
  const [tickets, setTickets] = useState<TicketModel[]>([]);
  const [selected, setSelected] = useState<TicketModel | null>(null);
  const [assignees, setAssignees] = useState<AssigneeOption[]>([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  // New ticket form
  const [showCreate, setShowCreate] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [newCategory, setNewCategory] = useState<IssueCategory>('network');
  const [newPriority, setNewPriority] = useState<Priority>('P3');

  // Update form
  const [noteText, setNoteText] = useState('');
  const [internalNote, setInternalNote] = useState(false);
  const [nextStatus, setNextStatus] = useState<string>('');
  const [nextAssignee, setNextAssignee] = useState<string>('');
  const [resolutionNotes, setResolutionNotes] = useState('');
  const [aiAssist, setAiAssist] = useState<TicketAIAssistResponse | null>(null);
  const [aiDraftReply, setAiDraftReply] = useState('');
  const [aiLoading, setAiLoading] = useState(false);

  const isAdmin = user.role === 'admin' || user.role === 'super_admin';
  const isEngineer = user.role === 'support_engineer';
  const isStaff = isEngineer || isAdmin;
  const [engineerQueueOnly, setEngineerQueueOnly] = useState(isEngineer);

  async function loadTickets() {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listTickets({
        status: statusFilter || undefined,
        category: categoryFilter || undefined,
        priority: priorityFilter || undefined,
      });
      let filtered = mode === 'my' ? list.filter((t) => t.requester_id === user.user_id) : list;
      if (mode === 'queue' && isEngineer && engineerQueueOnly) {
        filtered = filtered.filter(
          (t) => t.status === 'Escalated' || t.assigned_to_id === user.user_id,
        );
      }
      setTickets(filtered);

      if (initialTicketId) {
        const found = list.find((t) => t.ticket_id === initialTicketId);
        if (found) {
          setSelected(found);
        } else {
          const detail = await api.getTicket(initialTicketId);
          setSelected(detail);
        }
      } else if (selected) {
        const refreshed = list.find((t) => t.ticket_id === selected.ticket_id) || null;
        setSelected(refreshed);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load tickets.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadTickets();
    if (isStaff) {
      api.listAssignees().then(setAssignees).catch(() => setAssignees([]));
    }
  }, [mode, statusFilter, categoryFilter, priorityFilter, initialTicketId, engineerQueueOnly]);

  async function handleCreateTicket(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      const res = await api.createTicket({
        title: newTitle,
        description: newDesc,
        category: newCategory,
        priority: newPriority,
      });
      setFeedback(
        res.created_new
          ? `Created ticket ${res.ticket.ticket_id}.`
          : `Merged into existing active ticket ${res.ticket.ticket_id}.`,
      );
      setNewTitle('');
      setNewDesc('');
      setShowCreate(false);
      setSelected(res.ticket);
      await loadTickets();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not create ticket.');
    }
  }

  async function handleUpdateSelected(e: FormEvent) {
    e.preventDefault();
    if (!selected) return;
    setError(null);
    setFeedback(null);
    try {
      const updated = await api.updateTicket(selected.ticket_id, {
        status: nextStatus ? (nextStatus as TicketStatus) : undefined,
        assigned_to_id: nextAssignee || undefined,
        note: noteText.trim() || undefined,
        internal_note: isStaff ? internalNote : false,
        resolution_notes: resolutionNotes.trim() || undefined,
      });
      setSelected(updated);
      setNoteText('');
      setNextStatus('');
      setResolutionNotes('');
      setFeedback(`Updated ticket ${updated.ticket_id}.`);
      await loadTickets();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Ticket update failed.');
    }
  }

  async function handleQuickTicketStatus(next: TicketStatus) {
    if (!selected) return;
    setError(null);
    setFeedback(null);
    try {
      const updated = await api.updateTicket(selected.ticket_id, { status: next });
      setSelected(updated);
      setFeedback(next === 'Closed' ? `Closed ticket ${updated.ticket_id}.` : `Reopened ticket ${updated.ticket_id}.`);
      await loadTickets();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to update ticket status.');
    }
  }

  async function handleTakeForSelf() {
    if (!selected) return;
    setError(null);
    setFeedback(null);
    try {
      const updated = await api.updateTicket(selected.ticket_id, { assigned_to_id: user.user_id });
      setSelected(updated);
      setFeedback(`Assigned ticket ${updated.ticket_id} to you.`);
      await loadTickets();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to take ticket.');
    }
  }

  async function handleLoadAIAssist() {
    if (!selected) return;
    setError(null);
    setAiLoading(true);
    try {
      const assist = await api.getTicketAIAssist(selected.ticket_id);
      setAiAssist(assist);
      setAiDraftReply(assist.suggested_reply);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to generate AI assist.');
    } finally {
      setAiLoading(false);
    }
  }

  async function handleSendAiDraftReply() {
    if (!selected || !aiDraftReply.trim()) return;
    setError(null);
    setFeedback(null);
    try {
      const updated = await api.updateTicket(selected.ticket_id, {
        note: aiDraftReply.trim(),
        internal_note: false,
      });
      setSelected(updated);
      setAiAssist(null);
      setAiDraftReply('');
      setFeedback(`Sent reply on ${updated.ticket_id}.`);
      await loadTickets();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to send reply.');
    }
  }

  const openCount = tickets.filter((t) => t.status === 'Open').length;
  const escalatedCount = tickets.filter((t) => t.status === 'Escalated').length;
  const p1Count = tickets.filter((t) => t.priority === 'P1').length;
  const canWorkSelected =
    isAdmin ||
    (isEngineer &&
      !!selected &&
      (selected.assigned_to_id === user.user_id ||
        (user.assigned_queues || []).includes(selected.assigned_queue)));

  const allowedTransitions = selected ? VALID_NEXT_STATUSES[selected.status] : [];

  return (
    <section className="main-stage">
      <header className="stage-header">
        <div className="stage-title-wrap">
          <h2 className="stage-title">
            {mode === 'my' ? 'My Support Tickets' : 'IT Support Ticket Queue'}
          </h2>
          <span className="badge tabular">{tickets.length} ticket(s)</span>
        </div>
        <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowCreate((v) => !v)}>
          {showCreate ? 'Close form' : 'New ticket'}
        </button>
      </header>

      <div className="page-scroll">
        <div className="page-inner">
          {error && <div className="alert alert-danger">{error}</div>}
          {feedback && <div className="alert alert-success">{feedback}</div>}

          {mode === 'queue' && isAdmin && (
            <div className="panel-box" style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'center' }}>
              <span className="section-subhead" style={{ marginBottom: 0 }}>Queue Overview:</span>
              <span className="badge badge-blue tabular">Open: {openCount}</span>
              <span className="badge badge-danger tabular">Escalated: {escalatedCount}</span>
              <span className="badge badge-warning tabular">P1 Critical: {p1Count}</span>
              <span className="composer-hint">Sorted by priority (P1-P4) then age</span>
            </div>
          )}

          {mode === 'queue' && isEngineer && (
            <div className="panel-box" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
              <div className="composer-hint">
                Assigned queues: {(user.assigned_queues || []).join(', ') || 'None'}
              </div>
              <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12 }}>
                <input
                  type="checkbox"
                  checked={engineerQueueOnly}
                  onChange={(e) => setEngineerQueueOnly(e.target.checked)}
                />
                Escalated &amp; assigned to me only
              </label>
            </div>
          )}

          {showCreate && (
            <form className="panel-box" onSubmit={handleCreateTicket}>
              <div className="section-subhead">Create Support Ticket</div>
              <div className="field-group">
                <label className="field-label" htmlFor="tkt-title">Subject</label>
                <input
                  id="tkt-title"
                  className="text-input"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  required
                  minLength={3}
                  placeholder="Short summary of the IT issue"
                />
              </div>
              <div className="filters-row" style={{ marginBottom: 12 }}>
                <div style={{ flex: 1 }}>
                  <label className="field-label" htmlFor="tkt-cat">Category</label>
                  <select
                    id="tkt-cat"
                    className="select-input"
                    value={newCategory}
                    onChange={(e) => setNewCategory(e.target.value as IssueCategory)}
                  >
                    <option value="network">Network</option>
                    <option value="hardware">Hardware</option>
                    <option value="software">Software</option>
                    <option value="identity_access">Identity & Access</option>
                    <option value="security">Security</option>
                    <option value="knowledge_general">General IT</option>
                  </select>
                </div>
                <div style={{ width: 150 }}>
                  <label className="field-label" htmlFor="tkt-pri">Priority</label>
                  <select
                    id="tkt-pri"
                    className="select-input"
                    value={newPriority}
                    onChange={(e) => setNewPriority(e.target.value as Priority)}
                  >
                    <option value="P1">P1 Critical</option>
                    <option value="P2">P2 High</option>
                    <option value="P3">P3 Normal</option>
                    <option value="P4">P4 Low</option>
                  </select>
                </div>
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="tkt-desc">Description</label>
                <textarea
                  id="tkt-desc"
                  className="textarea-input"
                  rows={3}
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  required
                  minLength={5}
                  placeholder="Include affected device/app and error message (no passwords or MFA codes)"
                />
              </div>
              <button type="submit" className="btn btn-primary btn-sm">Submit ticket</button>
            </form>
          )}

          <div className="toolbar-row">
            <div className="filters-row">
              <select className="select-input" style={{ width: 160 }} value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
                <option value="">All statuses</option>
                <option value="Open">Open</option>
                <option value="In Progress">In Progress</option>
                <option value="Waiting for User">Waiting for User</option>
                <option value="Escalated">Escalated</option>
                <option value="Resolved">Resolved</option>
                <option value="Closed">Closed</option>
              </select>
              <select className="select-input" style={{ width: 165 }} value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
                <option value="">All categories</option>
                <option value="network">Network</option>
                <option value="hardware">Hardware</option>
                <option value="software">Software</option>
                <option value="identity_access">Identity & Access</option>
                <option value="security">Security</option>
                <option value="knowledge_general">General IT</option>
                <option value="unknown">Other</option>
              </select>
              <select className="select-input" style={{ width: 130 }} value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)}>
                <option value="">All priorities</option>
                <option value="P1">P1</option>
                <option value="P2">P2</option>
                <option value="P3">P3</option>
                <option value="P4">P4</option>
              </select>
            </div>
          </div>

          <div className="split-view">
            <div className="panel-box" style={{ padding: 0, overflow: 'hidden' }}>
              {loading ? (
                <div style={{ padding: 18 }}>Loading tickets...</div>
              ) : tickets.length === 0 ? (
                <div style={{ padding: 18 }} className="composer-hint">
                  No tickets match the current filters.
                </div>
              ) : (
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Subject</th>
                      <th>Category</th>
                      <th>Priority</th>
                      <th>Status</th>
                      <th>Updated</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tickets.map((t) => {
                      const sla = isStaff ? formatSlaBadge(t) : null;
                      return (
                        <tr
                          key={t.ticket_id}
                          onClick={() => {
                            setSelected(t);
                            setAiAssist(null);
                            setAiDraftReply('');
                          }}
                          style={{
                            cursor: 'pointer',
                            background: selected?.ticket_id === t.ticket_id ? 'var(--surface-blue)' : undefined,
                          }}
                        >
                          <td className="tabular">{t.ticket_id}</td>
                          <td>
                            <strong>{t.title}</strong>
                            <div className="composer-hint">{t.requester_name}</div>
                          </td>
                          <td>{t.category.replace('_', ' ')}</td>
                          <td className="tabular">{t.priority}</td>
                          <td>
                            <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                              <span className="badge">{t.status}</span>
                              {sla && (
                                <span className={`badge ${sla.overdue ? 'badge-danger' : 'badge-blue'} tabular`}>
                                  {sla.label}
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="tabular composer-hint">{new Date(t.updated_at).toLocaleDateString()}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              )}
            </div>

            <div className="panel-box">
              {!selected ? (
                <div className="composer-hint">Select a ticket to inspect evidence, notes, and history.</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  <div>
                    <div className="badge-row" style={{ marginBottom: 6 }}>
                      <span className="badge badge-navy tabular">{selected.ticket_id}</span>
                      <span className="badge">{selected.status}</span>
                      <span className="badge tabular">{selected.priority}</span>
                      {(() => {
                        const sla = formatSlaBadge(selected);
                        return sla ? (
                          <span className={`badge ${sla.overdue ? 'badge-danger' : 'badge-blue'} tabular`}>
                            SLA: {sla.label}
                          </span>
                        ) : null;
                      })()}
                    </div>
                    <h3 style={{ margin: '4px 0', color: 'var(--navy)' }}>{selected.title}</h3>
                    <div className="composer-hint">
                      Queue: {selected.assigned_queue} | Owner: {selected.assigned_to_name || 'Unassigned'}
                      {selected.resolution_due_at
                        ? ` | Resolution due: ${new Date(selected.resolution_due_at).toLocaleString()}`
                        : ''}
                    </div>
                    {selected.priority_reason && (
                      <div className="composer-hint" style={{ marginTop: 4 }}>
                        <strong>Priority reason:</strong> {selected.priority_reason}
                      </div>
                    )}
                  </div>

                  <div>
                    <div className="section-subhead">Description</div>
                    <div>{selected.description}</div>
                  </div>

                  {selected.resolution_notes && (
                    <div className="alert alert-success" style={{ marginBottom: 0 }}>
                      <strong>Resolution note:</strong> {selected.resolution_notes}
                    </div>
                  )}

                  {selected.escalation_reason && (
                    <div className="alert alert-warning" style={{ marginBottom: 0 }}>
                      <strong>Escalation reason:</strong> {selected.escalation_reason}
                    </div>
                  )}

                  {selected.diagnostic_evidence.length > 0 && (
                    <div>
                      <div className="section-subhead">Simulated Diagnostic Evidence</div>
                      <div className="evidence-list">
                        {selected.diagnostic_evidence.map((d) => (
                          <div key={d.request_id} className="diag-row">
                            <strong>{d.tool_name}</strong> ({d.status}): {d.summary}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {selected.source_references.length > 0 && (
                    <div>
                      <div className="section-subhead">Sources</div>
                      <div className="evidence-list">
                        {selected.source_references.map((s, i) => (
                          <div
                            key={`${s.document_id}-${i}`}
                            className="evidence-row"
                            style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}
                          >
                            <strong>{s.title || s.filename}</strong>
                            <span className="badge tabular">{s.score.toFixed(2)}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <div>
                    <div className="section-subhead">Notes ({selected.notes.length})</div>
                    {selected.notes.length === 0 ? (
                      <div className="composer-hint">No notes recorded yet.</div>
                    ) : (
                      <div className="evidence-list">
                        {selected.notes.map((n) => (
                          <div key={n.note_id} className="evidence-row">
                            <div className="evidence-head">
                              <strong>{n.author_name}</strong>
                              {n.internal && <span className="badge badge-warning">Internal</span>}
                            </div>
                            <div>{n.content}</div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {canWorkSelected && (
                    <div className="panel-box" style={{ background: 'var(--surface-soft)' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                        <div className="section-subhead" style={{ marginBottom: 0 }}>AI Assist (Engineer Review)</div>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => void handleLoadAIAssist()}
                          disabled={aiLoading}
                        >
                          {aiLoading ? 'Generating...' : 'Get AI Assist'}
                        </button>
                      </div>
                      {aiAssist && (
                        <div style={{ marginTop: 10, display: 'flex', flexDirection: 'column', gap: 8 }}>
                          <div style={{ fontSize: 13 }}>
                            <strong>Summary:</strong> {aiAssist.summary}
                          </div>
                          {aiAssist.sources.length > 0 && (
                            <div className="composer-hint">
                              Sources: {aiAssist.sources.map((s) => `${s.title || s.filename} (${s.score.toFixed(2)})`).join(', ')}
                            </div>
                          )}
                          <label className="field-label" htmlFor="ai-draft-reply">
                            Editable suggested reply (not sent automatically)
                          </label>
                          <textarea
                            id="ai-draft-reply"
                            className="textarea-input"
                            rows={3}
                            value={aiDraftReply}
                            onChange={(e) => setAiDraftReply(e.target.value)}
                          />
                          <div style={{ display: 'flex', gap: 8 }}>
                            <button
                              type="button"
                              className="btn btn-primary btn-sm"
                              disabled={!aiDraftReply.trim()}
                              onClick={() => void handleSendAiDraftReply()}
                            >
                              Send reply to employee
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  <form onSubmit={handleUpdateSelected} style={{ borderTop: '1px solid var(--line)', paddingTop: 10 }}>
                    <div className="section-subhead">Update Ticket</div>
                    {canWorkSelected && (
                      <div className="filters-row" style={{ marginBottom: 8 }}>
                        <select
                          className="select-input"
                          value={nextStatus}
                          onChange={(e) => setNextStatus(e.target.value)}
                          aria-label="Next ticket status"
                        >
                          <option value="">Keep status ({selected.status})</option>
                          {allowedTransitions.map((st) => (
                            <option key={st} value={st}>{st}</option>
                          ))}
                        </select>
                        {isAdmin ? (
                          <select
                            className="select-input"
                            value={nextAssignee}
                            onChange={(e) => setNextAssignee(e.target.value)}
                            aria-label="Assign engineer"
                          >
                            <option value="">Assign engineer...</option>
                            {assignees.map((a) => (
                              <option key={a.user_id} value={a.user_id}>{a.full_name}</option>
                            ))}
                          </select>
                        ) : (
                          selected.assigned_to_id !== user.user_id && (
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => void handleTakeForSelf()}
                            >
                              Take for self
                            </button>
                          )
                        )}
                      </div>
                    )}
                    {canWorkSelected && nextStatus === 'Resolved' && (
                      <div className="field-group" style={{ marginBottom: 8 }}>
                        <label className="field-label" htmlFor="resolution-notes-input">
                          Resolution note (required)
                        </label>
                        <textarea
                          id="resolution-notes-input"
                          className="textarea-input"
                          rows={2}
                          required
                          placeholder="Explain how the issue was resolved for the employee..."
                          value={resolutionNotes}
                          onChange={(e) => setResolutionNotes(e.target.value)}
                        />
                      </div>
                    )}
                    {selected.requester_id === user.user_id && selected.status === 'Resolved' && (
                      <div style={{ display: 'flex', gap: 8, marginBottom: 8 }}>
                        <button
                          type="button"
                          className="btn btn-success btn-sm"
                          onClick={() => void handleQuickTicketStatus('Closed')}
                        >
                          Close ticket
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => void handleQuickTicketStatus('In Progress')}
                        >
                          Reopen ticket
                        </button>
                      </div>
                    )}
                    <textarea
                      className="textarea-input"
                      rows={2}
                      placeholder="Add a follow-up note..."
                      value={noteText}
                      onChange={(e) => setNoteText(e.target.value)}
                    />
                    {canWorkSelected && (
                      <label style={{ display: 'flex', alignItems: 'center', gap: 6, marginTop: 6, fontSize: 12 }}>
                        <input
                          type="checkbox"
                          checked={internalNote}
                          onChange={(e) => setInternalNote(e.target.checked)}
                        />
                        Internal engineer note (hidden from employee)
                      </label>
                    )}
                    <button type="submit" className="btn btn-primary btn-sm" style={{ marginTop: 8 }}>
                      Save update
                    </button>
                  </form>

                  <div>
                    <div className="section-subhead">History</div>
                    <div className="evidence-list">
                      {selected.history.map((h, idx) => (
                        <div key={idx} className="composer-hint">
                          <span className="tabular">{new Date(h.timestamp).toLocaleString()}</span>: {h.action}
                          {h.to_status ? ` (${h.to_status})` : ''}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
