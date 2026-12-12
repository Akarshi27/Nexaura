import type {
  AdminAnalytics,
  ApprovalRequestModel,
  AssigneeOption,
  AuditEvent,
  ConversationDetail,
  ConversationSummary,
  DemoAccountHint,
  DocumentRecord,
  IdNumberIssuedResponse,
  IdNumberSummary,
  IssueCategory,
  KnowledgeGapEntry,
  NotificationModel,
  Priority,
  Role,
  SystemStatus,
  TicketAIAssistResponse,
  TicketModel,
  TicketStatus,
  TokenResponse,
  UserPublic,
} from '../types/api';

const TOKEN_STORAGE_KEY = 'nexaura_access_token';
const RAW_API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').trim();
export const API_BASE_URL = RAW_API_BASE_URL.replace(/\/+$/, '');

export function buildApiUrl(path: string): string {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  if (!API_BASE_URL) {
    return normalizedPath;
  }
  if (API_BASE_URL.endsWith('/api') && normalizedPath.startsWith('/api/')) {
    return `${API_BASE_URL}${normalizedPath.slice(4)}`;
  }
  return `${API_BASE_URL}${normalizedPath}`;
}

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(buildApiUrl(path), { ...options, headers });
  if (!response.ok) {
    let code = `HTTP_${response.status}`;
    let message = response.statusText || 'Request failed';
    try {
      const errBody = await response.json();
      code = errBody.code || code;
      message = errBody.message || errBody.detail || message;
    } catch {
      // ignore non-json error body
    }
    throw new ApiError(response.status, code, message);
  }
  return response.json() as Promise<T>;
}

export const api = {
  login(email: string, password: string, idNumber: string): Promise<TokenResponse> {
    return request<TokenResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password, id_number: idNumber }),
    });
  },

  signup(
    fullName: string,
    email: string,
    temporaryPassword: string,
    password: string,
    idNumber: string,
  ): Promise<TokenResponse> {
    return request<TokenResponse>('/api/auth/signup', {
      method: 'POST',
      body: JSON.stringify({
        full_name: fullName,
        email,
        temporary_password: temporaryPassword,
        password,
        id_number: idNumber,
      }),
    });
  },

  getMe(): Promise<UserPublic> {
    return request<UserPublic>('/api/auth/me');
  },

  getDemoAccounts(): Promise<DemoAccountHint[]> {
    return request<DemoAccountHint[]>('/api/auth/demo-accounts');
  },

  revealDemoPassword(email: string, pin: string): Promise<{ email: string; password: string; id_number: string }> {
    return request<{ email: string; password: string; id_number: string }>('/api/auth/demo-accounts/reveal', {
      method: 'POST',
      body: JSON.stringify({ email, pin }),
    });
  },

  listConversations(q?: string): Promise<ConversationSummary[]> {
    const params = q ? `?q=${encodeURIComponent(q)}` : '';
    return request<ConversationSummary[]>(`/api/conversations${params}`);
  },

  createConversation(title?: string): Promise<ConversationDetail> {
    return request<ConversationDetail>('/api/conversations', {
      method: 'POST',
      body: JSON.stringify({ title: title || null }),
    });
  },

  getConversation(conversationId: string): Promise<ConversationDetail> {
    return request<ConversationDetail>(`/api/conversations/${conversationId}`);
  },

  deleteConversation(conversationId: string): Promise<{ deleted: boolean; conversation_id: string }> {
    return request<{ deleted: boolean; conversation_id: string }>(`/api/conversations/${conversationId}`, {
      method: 'DELETE',
    });
  },

  sendMessage(conversationId: string, message: string): Promise<ConversationDetail> {
    return request<ConversationDetail>(`/api/conversations/${conversationId}/messages`, {
      method: 'POST',
      body: JSON.stringify({ message }),
    });
  },

  uploadConversationDocument(conversationId: string, file: File): Promise<DocumentRecord> {
    const form = new FormData();
    form.append('file', file);
    return request<DocumentRecord>(`/api/conversations/${conversationId}/documents`, {
      method: 'POST',
      body: form,
    });
  },

  confirmConversationResolved(conversationId: string, resolved: boolean): Promise<ConversationDetail> {
    return request<ConversationDetail>(`/api/conversations/${conversationId}/confirm-resolved`, {
      method: 'POST',
      body: JSON.stringify({ resolved }),
    });
  },

  decideApproval(
    approvalId: string,
    decision: 'approve' | 'reject',
    expectedActionName: string,
    expectedParameters: Record<string, unknown>,
  ): Promise<ApprovalRequestModel> {
    return request<ApprovalRequestModel>(`/api/approvals/${approvalId}/decide`, {
      method: 'POST',
      body: JSON.stringify({
        decision,
        expected_action_name: expectedActionName,
        expected_parameters: expectedParameters,
      }),
    });
  },

  async downloadDocument(documentId: string, filename: string): Promise<void> {
    const token = getStoredToken();
    const res = await fetch(buildApiUrl(`/api/documents/${documentId}/download`), {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new ApiError(res.status, 'DOWNLOAD_FAILED', 'Unable to download document.');
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  listTickets(filters?: { status?: string; category?: string; priority?: string }): Promise<TicketModel[]> {
    const params = new URLSearchParams();
    if (filters?.status) params.set('status', filters.status);
    if (filters?.category) params.set('category', filters.category);
    if (filters?.priority) params.set('priority', filters.priority);
    const qs = params.toString();
    return request<TicketModel[]>(`/api/tickets${qs ? `?${qs}` : ''}`);
  },

  createTicket(payload: {
    title: string;
    description: string;
    category: IssueCategory;
    priority: Priority;
    conversation_id?: string;
    force_new?: boolean;
  }): Promise<{ ticket: TicketModel; created_new: boolean }> {
    return request('/api/tickets', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getTicket(ticketId: string): Promise<TicketModel> {
    return request<TicketModel>(`/api/tickets/${ticketId}`);
  },

  updateTicket(
    ticketId: string,
    payload: {
      status?: TicketStatus;
      assigned_to_id?: string;
      priority?: Priority;
      note?: string;
      internal_note?: boolean;
      resolution_notes?: string;
      escalation_reason?: string;
    },
  ): Promise<TicketModel> {
    return request<TicketModel>(`/api/tickets/${ticketId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  listAssignees(): Promise<AssigneeOption[]> {
    return request<AssigneeOption[]>('/api/tickets/assignees/list');
  },

  listSharedKnowledge(): Promise<DocumentRecord[]> {
    return request<DocumentRecord[]>('/api/knowledge/shared');
  },

  uploadSharedKnowledge(file: File, category: string): Promise<DocumentRecord> {
    const form = new FormData();
    form.append('file', file);
    form.append('category', category);
    return request<DocumentRecord>('/api/knowledge/shared', {
      method: 'POST',
      body: form,
    });
  },

  getSharedKnowledgeContent(documentId: string): Promise<{
    document_id: string;
    title: string;
    filename: string;
    category: string;
    content: string;
  }> {
    return request(`/api/knowledge/shared/${documentId}/content`);
  },

  updateSharedKnowledge(
    documentId: string,
    payload: { file?: File; content?: string; category?: string; title?: string },
  ): Promise<DocumentRecord> {
    const form = new FormData();
    if (payload.file) form.append('file', payload.file);
    if (payload.content !== undefined) form.append('content', payload.content);
    if (payload.category) form.append('category', payload.category);
    if (payload.title) form.append('title', payload.title);
    return request<DocumentRecord>(`/api/knowledge/shared/${documentId}`, {
      method: 'PUT',
      body: form,
    });
  },

  deleteSharedKnowledge(documentId: string): Promise<{ deleted: boolean }> {
    return request<{ deleted: boolean }>(`/api/knowledge/shared/${documentId}`, {
      method: 'DELETE',
    });
  },

  listUsers(): Promise<UserPublic[]> {
    return request<UserPublic[]>('/api/admin/users');
  },

  updateUserRole(userId: string, role: Role, assignedQueues?: string[]): Promise<UserPublic> {
    return request<UserPublic>(`/api/admin/users/${userId}/role`, {
      method: 'PATCH',
      body: JSON.stringify({ role, assigned_queues: assignedQueues }),
    });
  },

  listIdNumbers(): Promise<IdNumberSummary[]> {
    return request<IdNumberSummary[]>('/api/admin/id-numbers');
  },

  issueIdNumber(payload: {
    role: Role;
    assigned_email: string;
    assigned_queues?: string[];
    temporary_password?: string;
  }): Promise<IdNumberIssuedResponse> {
    return request<IdNumberIssuedResponse>('/api/admin/id-numbers', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  reissueUserIdNumber(userId: string): Promise<IdNumberIssuedResponse> {
    return request<IdNumberIssuedResponse>(`/api/admin/users/${userId}/reissue-id`, {
      method: 'POST',
    });
  },

  backfillIdNumbers(): Promise<IdNumberIssuedResponse[]> {
    return request<IdNumberIssuedResponse[]>('/api/admin/id-numbers/backfill', {
      method: 'POST',
    });
  },

  listAuditEvents(eventType?: string): Promise<AuditEvent[]> {
    const qs = eventType ? `?event_type=${encodeURIComponent(eventType)}` : '';
    return request<AuditEvent[]>(`/api/admin/audit-events${qs}`);
  },

  getSystemStatus(): Promise<SystemStatus> {
    return request<SystemStatus>('/api/admin/system-status');
  },

  submitMessageFeedback(
    conversationId: string,
    messageId: string,
    rating: 'up' | 'down',
    comment?: string,
  ): Promise<{ message_id: string; rating: string; comment?: string | null }> {
    return request(`/api/conversations/${conversationId}/messages/${messageId}/feedback`, {
      method: 'POST',
      body: JSON.stringify({ rating, comment: comment || null }),
    });
  },

  listNotifications(): Promise<NotificationModel[]> {
    return request<NotificationModel[]>('/api/notifications');
  },

  getUnreadNotificationCount(): Promise<{ unread_count: number }> {
    return request<{ unread_count: number }>('/api/notifications/unread-count');
  },

  markNotificationRead(notificationId: string): Promise<NotificationModel> {
    return request<NotificationModel>(`/api/notifications/${notificationId}/read`, { method: 'POST' });
  },

  markAllNotificationsRead(): Promise<{ marked_read: number }> {
    return request<{ marked_read: number }>('/api/notifications/read-all', { method: 'POST' });
  },

  getKnowledgeGaps(): Promise<KnowledgeGapEntry[]> {
    return request<KnowledgeGapEntry[]>('/api/admin/knowledge-gaps');
  },

  getAdminAnalytics(startDate?: string, endDate?: string): Promise<AdminAnalytics> {
    const params = new URLSearchParams();
    if (startDate) params.set('start_date', startDate);
    if (endDate) params.set('end_date', endDate);
    const qs = params.toString();
    return request<AdminAnalytics>(`/api/admin/analytics${qs ? `?${qs}` : ''}`);
  },

  getTicketAIAssist(ticketId: string): Promise<TicketAIAssistResponse> {
    return request<TicketAIAssistResponse>(`/api/tickets/${ticketId}/ai-assist`, { method: 'POST' });
  },
};
