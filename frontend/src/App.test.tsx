import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

afterEach(cleanup);
import { AssistantMascot } from './components/AssistantMascot';
import { AdminView } from './features/admin/AdminView';
import { LoginView } from './features/auth/LoginView';
import { SupportChatView } from './features/chat/SupportChatView';
import { TicketsView } from './features/tickets/TicketsView';
import { api } from './services/api';
import type { ConversationDetail, TicketModel, UserPublic } from './types/api';

const demoUser: UserPublic = {
  user_id: 'usr-emp-alex',
  email: 'alex.rivera@northstar.example',
  full_name: 'Alex Rivera',
  department: 'Product Operations',
  role: 'employee',
  is_active: true,
  created_at: '2026-12-06T10:00:00Z',
};

const demoConversation: ConversationDetail = {
  conversation_id: 'CONV-1',
  owner_user_id: 'usr-emp-alex',
  title: 'VPN issue',
  category: 'network',
  urgency: 'P3',
  workflow_status: 'active',
  created_at: '2026-12-09T10:00:00Z',
  updated_at: '2026-12-09T10:01:00Z',
  attached_documents: [],
  latest_sources: [],
  latest_diagnostics: [],
  messages: [
    {
      message_id: 'M1',
      role: 'user',
      content: 'My VPN is stuck on Connecting.',
      created_at: '2026-12-09T10:00:00Z',
      activity_trace: [],
      sources: [
        {
          document_id: 'DOC-1',
          title: 'VPN Troubleshooting Runbook',
          filename: 'VPN_Troubleshooting_Runbook.md',
          scope: 'shared',
          score: 0.91,
        },
      ],
      diagnostics: [],
    },
    {
      message_id: 'M2',
      role: 'assistant',
      content: '**Checking** `reset_vpn_client_profile`\n- Step one\n### Next steps',
      created_at: '2026-12-09T10:01:00Z',
      selected_specialist: 'Network Specialist Agent',
      activity_trace: [],
      sources: [
        {
          document_id: 'DOC-1',
          title: 'VPN Troubleshooting Runbook',
          filename: 'VPN_Troubleshooting_Runbook.md',
          scope: 'shared',
          score: 0.91,
        },
      ],
      diagnostics: [],
    },
  ],
};

describe('NEXAURA UI components', () => {
  it('renders custom SVG assistant mascot with accessible label', () => {
    render(<AssistantMascot />);
    expect(screen.getByRole('img', { name: /NEXAURA IT Assistant/i })).toBeTruthy();
  });

  it('renders welcome state with suggested prompts and security notice', () => {
    render(
      <SupportChatView
        user={demoUser}
        conversation={null}
        onConversationUpdated={vi.fn()}
        onStartNewWithPrompt={vi.fn()}
        onOpenTicket={vi.fn()}
      />,
    );
    expect(screen.getByText(/Hi Alex, how can I help you today\?/i)).toBeTruthy();
    expect(screen.getByText(/Do not enter passwords or MFA codes/i)).toBeTruthy();
    expect(screen.getByText(/Attach file/i)).toBeTruthy();
  });

  it('starts on Sign Up with constraints and switches cleanly to Sign In without explanatory subtitle', () => {
    render(<LoginView onLoginSuccess={vi.fn()} />);
    expect(screen.getByText(/Create your account/i)).toBeTruthy();
    expect(screen.getByText(/8\+ chars/i)).toBeTruthy();
    expect(screen.getByLabelText(/ID number/i)).toBeTruthy();
    expect(screen.queryByLabelText(/Issued temporary password/i)).toBeNull();
    expect(screen.getByText(/Already have an account\?/i)).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: /Sign in/i }));
    expect(screen.getByText(/Sign in to your workspace/i)).toBeTruthy();
    expect(screen.queryByText(/Report IT issues, review evidence-backed troubleshooting/i)).toBeNull();
  });

  it('renders user and assistant profile avatars in active chat thread', () => {
    render(
      <SupportChatView
        user={demoUser}
        conversation={demoConversation}
        onConversationUpdated={vi.fn()}
        onStartNewWithPrompt={vi.fn()}
        onOpenTicket={vi.fn()}
      />,
    );
    expect(screen.getByLabelText(/Alex Rivera profile/i)).toBeTruthy();
    expect(screen.getByLabelText(/NEXAURA Assistant profile/i)).toBeTruthy();
    expect(screen.getByText(/My VPN is stuck on Connecting./i)).toBeTruthy();
    expect(screen.getByText(/Checking reset vpn client profile/i)).toBeTruthy();
    expect(screen.getByText(/VPN Troubleshooting Runbook/i)).toBeTruthy();
    expect(screen.getByText('0.91')).toBeTruthy();
    expect(screen.queryByText(/\*\*/)).toBeNull();

    // Open full-chat context overlay and close via top <- Hide details button
    fireEvent.click(screen.getByRole('button', { name: /Context/i }));
    expect(screen.getByLabelText(/Contextual workflow details/i)).toBeTruthy();
    const hideButtons = screen.getAllByRole('button', { name: /Hide details/i });
    fireEvent.click(hideButtons[hideButtons.length - 1]);
    expect(screen.queryByLabelText(/Contextual workflow details/i)).toBeNull();

    // Thumbs up / down feedback buttons present and open comment input
    expect(screen.getByRole('button', { name: /^Helpful answer$/i })).toBeTruthy();
    const downBtn = screen.getByRole('button', { name: /^Unhelpful answer$/i });
    vi.spyOn(api, 'submitMessageFeedback').mockResolvedValueOnce({ message_id: 'M2', rating: 'down' });
    fireEvent.click(downBtn);
    expect(screen.getByPlaceholderText(/Optional feedback comment/i)).toBeTruthy();
  });

  it('renders SLA Overdue badge and AI Assist review panel for support engineers', async () => {
    const engUser: UserPublic = {
      user_id: 'usr-eng-jordan',
      email: 'jordan.chen@northstar.example',
      full_name: 'Jordan Chen',
      department: 'Enterprise IT Support',
      role: 'support_engineer',
      assigned_queues: ['Network Operations'],
      is_active: true,
      created_at: '2026-12-06T10:00:00Z',
    };
    const sampleTicket: TicketModel = {
      ticket_id: 'TKT-OVERDUE1',
      title: 'VPN Gateway Down',
      description: 'Stuck connecting to vpn.northstar.example',
      category: 'network',
      priority: 'P1',
      status: 'Escalated',
      requester_id: 'usr-emp-alex',
      requester_name: 'Alex Rivera',
      requester_email: 'alex.rivera@northstar.example',
      assigned_queue: 'Network Operations',
      assigned_to_id: 'usr-eng-jordan',
      assigned_to_name: 'Jordan Chen',
      source_references: [],
      diagnostic_evidence: [],
      notes: [],
      history: [],
      is_overdue: true,
      overdue_escalated: true,
      resolution_due_at: '2026-12-06T12:00:00Z',
      created_at: '2026-12-06T08:00:00Z',
      updated_at: '2026-12-06T12:05:00Z',
    };
    vi.spyOn(api, 'listTickets').mockResolvedValueOnce([sampleTicket]);
    vi.spyOn(api, 'listAssignees').mockResolvedValueOnce([]);
    vi.spyOn(api, 'getTicketAIAssist').mockResolvedValueOnce({
      ticket_id: 'TKT-OVERDUE1',
      summary: 'VPN issue detected on gateway.',
      suggested_reply: 'Hi Alex, please verify your tunnel client version.',
      sources: [],
      offline_mode: true,
    });

    render(<TicketsView user={engUser} mode="queue" initialTicketId="TKT-OVERDUE1" />);
    await waitFor(() => {
      expect(screen.getAllByText(/Overdue/i).length).toBeGreaterThanOrEqual(1);
    });
    const assistBtn = await screen.findByRole('button', { name: /Get AI Assist/i });
    fireEvent.click(assistBtn);
    await waitFor(() => {
      expect(screen.getByDisplayValue(/Hi Alex, please verify your tunnel client version./i)).toBeTruthy();
    });
    expect(screen.getByRole('button', { name: /Send reply to employee/i })).toBeTruthy();
  });

  it('renders admin analytics charts and Create KB doc button for knowledge gaps', async () => {
    const adminUser: UserPublic = {
      user_id: 'usr-adm-sam',
      email: 'sam.admin@northstar.example',
      full_name: 'Samira Al-Mansoor',
      department: 'IT Governance',
      role: 'admin',
      is_active: true,
      created_at: '2026-12-06T10:00:00Z',
    };
    vi.spyOn(api, 'listUsers').mockResolvedValueOnce([]);
    vi.spyOn(api, 'listAuditEvents').mockResolvedValueOnce([]);
    vi.spyOn(api, 'getSystemStatus').mockResolvedValueOnce({
      mongodb_connected: true,
      llm_provider: 'deterministic',
      llm_model: 'deterministic',
      counts: {
        users: 5,
        conversations: 2,
        tickets: 1,
        documents_shared: 53,
        documents_private: 0,
        approvals_pending: 0,
        audit_events: 10,
      },
    });
    vi.spyOn(api, 'listIdNumbers').mockResolvedValueOnce([]);
    vi.spyOn(api, 'getAdminAnalytics').mockResolvedValueOnce({
      total_tickets: 3,
      volume_over_time: [{ date: '2026-12-10', count: 3 }],
      by_priority: { P1: 1, P3: 2 },
      by_category: { network: 2, security: 1 },
      by_status: { Open: 2, Escalated: 1 },
      avg_resolution_hours: 1.5,
      sla_breaches: 1,
    });
    vi.spyOn(api, 'getKnowledgeGaps').mockResolvedValueOnce([
      {
        gap_id: 'GAP-1',
        group_key: 'linux vpn cert',
        topic: 'Linux VPN certificate trust error',
        reason: 'no_kb_match',
        count: 2,
        sample_queries: ['How to trust Linux VPN root cert?'],
        comments: ['Missing Linux steps'],
        latest_at: '2026-12-10T10:00:00Z',
      },
    ]);

    const onGapClick = vi.fn();
    render(<AdminView section="governance" currentUser={adminUser} onCreateKbFromGap={onGapClick} />);
    await waitFor(() => {
      expect(screen.getByText(/Total Tickets: 3/i)).toBeTruthy();
      expect(screen.getByText(/Linux VPN certificate trust error/i)).toBeTruthy();
    });
    fireEvent.click(screen.getByRole('button', { name: /Create KB doc/i }));
    expect(onGapClick).toHaveBeenCalledWith('Linux VPN certificate trust error');
  });

  it('renders detected, fallback, and failed language badges alongside trace and citations in chat', () => {
    const multilingualConv: ConversationDetail = {
      ...demoConversation,
      detected_language: 'es',
      detected_language_name: 'Spanish',
      language_status: 'fallback',
      language_fallback: true,
      messages: [
        demoConversation.messages[0],
        {
          ...demoConversation.messages[1],
          message_id: 'M2-DET',
          detected_language: 'es',
          detected_language_name: 'Spanish',
          language_status: 'detected',
          language_fallback: false,
          activity_trace: [
            { step: 'language_detection', label: 'Detected Spanish (es, llm, 0.96)', status: 'completed' },
            { step: 'retrieve', label: 'Searched IT knowledge (1 source matched)', status: 'completed' },
          ],
        },
        {
          ...demoConversation.messages[1],
          message_id: 'M2-FB',
          detected_language: 'es',
          detected_language_name: 'Spanish',
          language_status: 'fallback',
          language_fallback: true,
        },
        {
          ...demoConversation.messages[1],
          message_id: 'M2-FAIL',
          detected_language: 'en',
          detected_language_name: 'English',
          language_status: 'failed',
          language_fallback: true,
        },
      ],
    };

    render(
      <SupportChatView
        user={demoUser}
        conversation={multilingualConv}
        onConversationUpdated={vi.fn()}
        onStartNewWithPrompt={vi.fn()}
        onOpenTicket={vi.fn()}
      />,
    );

    expect(screen.getByText('Spanish')).toBeTruthy();
    expect(screen.getByText('Language unclear, replying in Spanish')).toBeTruthy();
    expect(screen.getByText('Language detection unavailable, replying in English')).toBeTruthy();
    expect(screen.getByText(/Detected Spanish \(es, llm, 0\.96\)/i)).toBeTruthy();
    expect(screen.getAllByText(/Retrieved Evidence \(1\)/i).length).toBeGreaterThanOrEqual(1);

    fireEvent.click(screen.getByRole('button', { name: /Context/i }));
    expect(screen.getByText('Spanish (fallback)')).toBeTruthy();
  });
});
