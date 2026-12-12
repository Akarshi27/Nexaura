import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

afterEach(cleanup);
import { AssistantMascot } from './components/AssistantMascot';
import { LoginView } from './features/auth/LoginView';
import { SupportChatView } from './features/chat/SupportChatView';
import type { ConversationDetail, UserPublic } from './types/api';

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
    expect(screen.getByLabelText(/Access code/i)).toBeTruthy();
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
  });
});
