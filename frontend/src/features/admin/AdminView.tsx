import { useEffect, useState, type FormEvent } from 'react';
import { ApiError, api } from '../../services/api';
import type {
  AccessCodeIssuedResponse,
  AccessCodeSummary,
  AuditEvent,
  DocumentRecord,
  Role,
  SystemStatus,
  UserPublic,
} from '../../types/api';

interface AdminViewProps {
  section: 'knowledge' | 'governance';
  currentUser: UserPublic;
}

export function AdminView({ section, currentUser }: AdminViewProps) {
  const [docs, setDocs] = useState<DocumentRecord[]>([]);
  const [users, setUsers] = useState<UserPublic[]>([]);
  const [accessCodes, setAccessCodes] = useState<AccessCodeSummary[]>([]);
  const [audits, setAudits] = useState<AuditEvent[]>([]);
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [category, setCategory] = useState('general');
  const [eventFilter, setEventFilter] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  // Knowledge edit state
  const [editingDoc, setEditingDoc] = useState<{
    document_id: string;
    title: string;
    category: string;
    content: string;
  } | null>(null);
  const [replaceFile, setReplaceFile] = useState<File | null>(null);

  // Access code issue state
  const [issueRole, setIssueRole] = useState<Role>('employee');
  const [issueEmail, setIssueEmail] = useState('');
  const [issueQueues, setIssueQueues] = useState('');
  const [issuedSecretOnce, setIssuedSecretOnce] = useState<AccessCodeIssuedResponse | null>(null);

  const isSuperAdmin = currentUser.role === 'super_admin';

  async function loadKnowledge() {
    try {
      const list = await api.listSharedKnowledge();
      setDocs(list);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load shared knowledge.');
    }
  }

  async function loadGovernance() {
    try {
      const [u, a, s, c] = await Promise.all([
        api.listUsers(),
        api.listAuditEvents(eventFilter || undefined),
        api.getSystemStatus(),
        api.listAccessCodes(),
      ]);
      setUsers(u);
      setAudits(a);
      setStatus(s);
      setAccessCodes(c);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load governance data.');
    }
  }

  useEffect(() => {
    setError(null);
    if (section === 'knowledge') {
      void loadKnowledge();
    } else {
      void loadGovernance();
    }
  }, [section, eventFilter]);

  async function handleUpload(e: FormEvent) {
    e.preventDefault();
    if (!uploadFile) return;
    setError(null);
    setMessage(null);
    try {
      const rec = await api.uploadSharedKnowledge(uploadFile, category);
      setMessage(`Indexed shared document '${rec.filename}' (${rec.chunk_count} chunks).`);
      setUploadFile(null);
      await loadKnowledge();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Knowledge upload failed.');
    }
  }

  async function handleOpenEditDoc(docId: string) {
    setError(null);
    try {
      const data = await api.getSharedKnowledgeContent(docId);
      setEditingDoc({
        document_id: data.document_id,
        title: data.title,
        category: data.category,
        content: data.content,
      });
      setReplaceFile(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to load document content.');
    }
  }

  async function handleSaveEditDoc(e: FormEvent) {
    e.preventDefault();
    if (!editingDoc) return;
    setError(null);
    setMessage(null);
    try {
      const rec = await api.updateSharedKnowledge(editingDoc.document_id, {
        file: replaceFile || undefined,
        content: replaceFile ? undefined : editingDoc.content,
        category: editingDoc.category,
        title: editingDoc.title,
      });
      setMessage(`Updated and re-indexed '${rec.title || rec.filename}' (${rec.chunk_count} chunks).`);
      setEditingDoc(null);
      setReplaceFile(null);
      await loadKnowledge();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Knowledge update failed.');
    }
  }

  async function handleDeleteDoc(docId: string) {
    setError(null);
    try {
      await api.deleteSharedKnowledge(docId);
      setMessage(`Removed shared document ${docId}.`);
      await loadKnowledge();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Delete failed.');
    }
  }

  async function handleRoleChange(userId: string, role: Role) {
    setError(null);
    try {
      await api.updateUserRole(userId, role);
      setMessage(`Updated role for ${userId} to ${role}.`);
      await loadGovernance();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Role update failed.');
    }
  }

  async function handleIssueAccessCode(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setIssuedSecretOnce(null);
    try {
      const queues = issueQueues
        .split(',')
        .map((q) => q.trim())
        .filter(Boolean);
      const issued = await api.issueAccessCode({
        role: issueRole,
        assigned_email: issueEmail.trim() || undefined,
        assigned_queues: queues,
      });
      setIssuedSecretOnce(issued);
      setIssueEmail('');
      setIssueQueues('');
      await loadGovernance();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to issue access code.');
    }
  }

  async function handleReissueCode(userId: string) {
    setError(null);
    setIssuedSecretOnce(null);
    try {
      const issued = await api.reissueUserAccessCode(userId);
      setIssuedSecretOnce(issued);
      await loadGovernance();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to reissue access code.');
    }
  }

  function canManageUser(target: UserPublic): boolean {
    if (isSuperAdmin) return true;
    return target.role === 'employee' || target.role === 'support_engineer';
  }

  return (
    <section className="main-stage">
      <header className="stage-header">
        <div className="stage-title-wrap">
          <h2 className="stage-title">
            {section === 'knowledge' ? 'Approved Knowledge Base' : 'Administration & Audit Log'}
          </h2>
          <span className="badge badge-navy">{currentUser.role.replace(/_/g, ' ')}</span>
        </div>
      </header>

      <div className="page-scroll">
        <div className="page-inner">
          {error && <div className="alert alert-danger">{error}</div>}
          {message && <div className="alert alert-success">{message}</div>}

          {section === 'knowledge' ? (
            <>
              <form className="panel-box" onSubmit={handleUpload}>
                <div className="section-subhead">Upload Approved Shared Knowledge Document</div>
                <div className="filters-row">
                  <input
                    type="file"
                    accept=".pdf,.docx,.txt,.md"
                    onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                  />
                  <select className="select-input" style={{ width: 170 }} value={category} onChange={(e) => setCategory(e.target.value)}>
                    <option value="knowledge_general">General / Service Desk</option>
                    <option value="network">Network</option>
                    <option value="hardware">Hardware</option>
                    <option value="software">Software</option>
                    <option value="identity_access">Identity & Access</option>
                    <option value="security">Security</option>
                  </select>
                  <button type="submit" className="btn btn-primary btn-sm" disabled={!uploadFile}>
                    Upload & index
                  </button>
                </div>
              </form>

              {editingDoc && (
                <form className="panel-box" onSubmit={handleSaveEditDoc}>
                  <div className="section-subhead">Edit Shared Knowledge Document ({editingDoc.document_id})</div>
                  <div className="filters-row" style={{ marginBottom: 10 }}>
                    <input
                      className="text-input"
                      value={editingDoc.title}
                      onChange={(e) => setEditingDoc({ ...editingDoc, title: e.target.value })}
                      placeholder="Document title"
                    />
                    <select
                      className="select-input"
                      style={{ width: 190 }}
                      value={editingDoc.category}
                      onChange={(e) => setEditingDoc({ ...editingDoc, category: e.target.value })}
                    >
                      <option value="knowledge_general">General / Service Desk</option>
                      <option value="network">Network</option>
                      <option value="hardware">Hardware</option>
                      <option value="software">Software</option>
                      <option value="identity_access">Identity & Access</option>
                      <option value="security">Security</option>
                    </select>
                  </div>
                  <div className="field-group">
                    <label className="field-label" htmlFor="kb-edit-content">Markdown / text content</label>
                    <textarea
                      id="kb-edit-content"
                      className="textarea-input"
                      rows={8}
                      value={editingDoc.content}
                      onChange={(e) => setEditingDoc({ ...editingDoc, content: e.target.value })}
                    />
                  </div>
                  <div className="filters-row" style={{ marginTop: 8 }}>
                    <input
                      type="file"
                      accept=".pdf,.docx,.txt,.md"
                      onChange={(e) => setReplaceFile(e.target.files?.[0] || null)}
                    />
                    <button type="submit" className="btn btn-primary btn-sm">Save & re-index</button>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => setEditingDoc(null)}>
                      Cancel
                    </button>
                  </div>
                </form>
              )}

              <div className="panel-box" style={{ padding: 0, overflow: 'hidden' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Document</th>
                      <th>Category</th>
                      <th>Chunks</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {docs.map((d) => (
                      <tr key={d.document_id}>
                        <td>
                          <strong>{d.title || d.filename}</strong>
                          <div className="composer-hint tabular">{d.filename} | {d.document_id}</div>
                        </td>
                        <td>{d.category}</td>
                        <td className="tabular">{d.chunk_count}</td>
                        <td><span className="badge badge-success">{d.ingestion_status}</span></td>
                        <td>
                          <div style={{ display: 'flex', gap: 6 }}>
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => void handleOpenEditDoc(d.document_id)}
                            >
                              Edit
                            </button>
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => void api.downloadDocument(d.document_id, d.filename)}
                            >
                              Download
                            </button>
                            <button
                              type="button"
                              className="btn btn-danger btn-sm"
                              onClick={() => void handleDeleteDoc(d.document_id)}
                            >
                              Delete
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <>
              {status && (
                <div className="panel-box">
                  <div className="section-subhead">System Operational Summary</div>
                  <div className="badge-row">
                    <span className="badge badge-success">
                      MongoDB: {status.mongodb_connected ? 'Connected' : 'Unavailable'}
                    </span>
                    <span className="badge">
                      LLM Provider: {status.llm_provider} ({status.llm_model})
                    </span>
                    <span className="badge tabular">Users: {status.counts.users}</span>
                    <span className="badge tabular">Conversations: {status.counts.conversations}</span>
                    <span className="badge tabular">Tickets: {status.counts.tickets}</span>
                    <span className="badge tabular">Shared Docs: {status.counts.documents_shared}</span>
                    <span className="badge tabular">Private Uploads: {status.counts.documents_private}</span>
                  </div>
                  {status.llm_last_error && (
                    <div className="alert alert-warning" style={{ marginTop: 10, marginBottom: 0 }}>
                      <strong>Last LLM Error{status.llm_last_error_at ? ` (${new Date(status.llm_last_error_at).toLocaleString()})` : ''}:</strong>{' '}
                      {status.llm_last_error}
                    </div>
                  )}
                </div>
              )}

              {issuedSecretOnce && (
                <div className="alert alert-warning" role="status">
                  <strong>Save this personal access code now (shown once only):</strong>{' '}
                  <span className="tabular">{issuedSecretOnce.plaintext_code}</span> ({issuedSecretOnce.role.replace(/_/g, ' ')})
                </div>
              )}

              <form className="panel-box" onSubmit={handleIssueAccessCode}>
                <div className="section-subhead">Issue New Access Code (Signup Invite)</div>
                <div className="filters-row">
                  <select
                    className="select-input"
                    style={{ width: 170 }}
                    value={issueRole}
                    onChange={(e) => setIssueRole(e.target.value as Role)}
                  >
                    <option value="employee">employee (EMP-)</option>
                    <option value="support_engineer">support_engineer (SUP-)</option>
                    {isSuperAdmin && <option value="admin">admin (ADM-)</option>}
                    {isSuperAdmin && <option value="super_admin">super_admin (SA-)</option>}
                  </select>
                  <input
                    type="email"
                    className="text-input"
                    style={{ width: 220 }}
                    placeholder="Optional bound email"
                    value={issueEmail}
                    onChange={(e) => setIssueEmail(e.target.value)}
                  />
                  {issueRole === 'support_engineer' && (
                    <input
                      type="text"
                      className="text-input"
                      style={{ flex: 1 }}
                      placeholder="Queues (comma-separated, e.g. Network Operations)"
                      value={issueQueues}
                      onChange={(e) => setIssueQueues(e.target.value)}
                    />
                  )}
                  <button type="submit" className="btn btn-primary btn-sm">Issue code</button>
                </div>
              </form>

              <div className="panel-box" style={{ padding: 0, overflow: 'hidden' }}>
                <div style={{ padding: '12px 16px', borderBottom: '1px solid var(--line)' }}>
                  <div className="section-subhead" style={{ marginBottom: 0 }}>Users, Roles &amp; Access Codes</div>
                </div>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Email</th>
                      <th>Code Hint</th>
                      <th>Role</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {users.map((u) => {
                      const manageable = canManageUser(u);
                      return (
                        <tr key={u.user_id}>
                          <td>
                            <strong>{u.full_name}</strong>
                            {u.assigned_queues && u.assigned_queues.length > 0 && (
                              <div className="composer-hint">{u.assigned_queues.join(', ')}</div>
                            )}
                          </td>
                          <td>{u.email}</td>
                          <td className="tabular">{u.access_code_hint || 'None'}</td>
                          <td>
                            <select
                              className="select-input"
                              style={{ width: 170 }}
                              value={u.role}
                              disabled={!manageable}
                              onChange={(e) => void handleRoleChange(u.user_id, e.target.value as Role)}
                            >
                              <option value="employee">employee</option>
                              <option value="support_engineer">support_engineer</option>
                              {isSuperAdmin && <option value="admin">admin</option>}
                              {isSuperAdmin && <option value="super_admin">super_admin</option>}
                              {!isSuperAdmin && (u.role === 'admin' || u.role === 'super_admin') && (
                                <option value={u.role}>{u.role}</option>
                              )}
                            </select>
                          </td>
                          <td>
                            {manageable ? (
                              <button
                                type="button"
                                className="btn btn-secondary btn-sm"
                                onClick={() => void handleReissueCode(u.user_id)}
                              >
                                Reissue code
                              </button>
                            ) : (
                              <span className="composer-hint">Super Admin only</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className="panel-box" style={{ padding: 0, overflow: 'hidden' }}>
                <div style={{ padding: '12px 16px', borderBottom: '1px solid var(--line)' }}>
                  <div className="section-subhead" style={{ marginBottom: 0 }}>Issued Access Codes ({accessCodes.length})</div>
                </div>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Hint</th>
                      <th>Role</th>
                      <th>Status</th>
                      <th>Assigned Email</th>
                    </tr>
                  </thead>
                  <tbody>
                    {accessCodes.map((c) => (
                      <tr key={c.code_id}>
                        <td className="tabular"><strong>{c.code_hint}</strong></td>
                        <td>{c.role}</td>
                        <td><span className="badge">{c.status}</span></td>
                        <td>{c.assigned_email || 'Any matching user'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="panel-box" style={{ padding: 0, overflow: 'hidden' }}>
                <div style={{ padding: '12px 16px', borderBottom: '1px solid var(--line)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div className="section-subhead" style={{ marginBottom: 0 }}>Audit Events (Secrets Redacted)</div>
                  <select className="select-input" style={{ width: 220 }} value={eventFilter} onChange={(e) => setEventFilter(e.target.value)}>
                    <option value="">All event types</option>
                    <option value="auth.login">auth.login</option>
                    <option value="auth.login_denied">auth.login_denied</option>
                    <option value="auth.denied">auth.denied</option>
                    <option value="guardrail.blocked">guardrail.blocked</option>
                    <option value="guardrail.rate_limited">guardrail.rate_limited</option>
                    <option value="rag.add_shared">rag.add_shared</option>
                    <option value="rag.update_shared">rag.update_shared</option>
                    <option value="rag.delete_shared">rag.delete_shared</option>
                    <option value="rag.upload">rag.upload</option>
                    <option value="rag.retrieve">rag.retrieve</option>
                    <option value="agent.route">agent.route</option>
                    <option value="approval.requested">approval.requested</option>
                    <option value="approval.approved">approval.approved</option>
                    <option value="verification.completed">verification.completed</option>
                    <option value="ticket.created">ticket.created</option>
                    <option value="ticket.escalated">ticket.escalated</option>
                  </select>
                </div>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Timestamp</th>
                      <th>Event</th>
                      <th>Actor</th>
                      <th>Outcome</th>
                      <th>Details</th>
                    </tr>
                  </thead>
                  <tbody>
                    {audits.map((ev) => (
                      <tr key={ev.event_id}>
                        <td className="tabular composer-hint">{new Date(ev.timestamp).toLocaleString()}</td>
                        <td className="tabular"><strong>{ev.event_type}</strong></td>
                        <td className="tabular">{ev.actor_user_id || 'system'}</td>
                        <td><span className="badge">{ev.outcome}</span></td>
                        <td className="tabular composer-hint">{JSON.stringify(ev.details)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      </div>
    </section>
  );
}
