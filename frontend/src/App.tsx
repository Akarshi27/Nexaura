import { useEffect, useMemo, useRef, useState, type MouseEvent } from 'react';
import { AmbientBubbles } from './components/AmbientBubbles';
import {
  BrandMark,
  IconBell,
  IconChat,
  IconDocument,
  IconLogout,
  IconPlus,
  IconSearch,
  IconShield,
  IconTicket,
  IconTrash,
} from './components/Icons';
import { AdminView } from './features/admin/AdminView';
import { LoginView } from './features/auth/LoginView';
import { SupportChatView } from './features/chat/SupportChatView';
import { TicketsView } from './features/tickets/TicketsView';
import { api, getStoredToken, setStoredToken } from './services/api';
import type { ConversationDetail, ConversationSummary, NotificationModel, TokenResponse, UserPublic } from './types/api';

type NavTab = 'chat' | 'my_tickets' | 'ticket_queue' | 'knowledge' | 'governance';

function groupConversationsByDate(items: ConversationSummary[]) {
  const now = new Date();
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const oneDayMs = 86400000;
  const groups: Record<string, ConversationSummary[]> = {
    Today: [],
    Yesterday: [],
    'Previous 7 days': [],
    Older: [],
  };
  for (const item of items) {
    const ts = new Date(item.updated_at).getTime();
    if (ts >= startOfToday) {
      groups.Today.push(item);
    } else if (ts >= startOfToday - oneDayMs) {
      groups.Yesterday.push(item);
    } else if (ts >= startOfToday - 7 * oneDayMs) {
      groups['Previous 7 days'].push(item);
    } else {
      groups.Older.push(item);
    }
  }
  return groups;
}

export function App() {
  const [user, setUser] = useState<UserPublic | null>(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [activeTab, setActiveTab] = useState<NavTab>('chat');
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeConversation, setActiveConversation] = useState<ConversationDetail | null>(null);
  const [historyQuery, setHistoryQuery] = useState('');
  const [focusedTicketId, setFocusedTicketId] = useState<string | null>(null);
  const [kbDraftTopic, setKbDraftTopic] = useState<string | null>(null);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationModel[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [cursor, setCursor] = useState<{ x: number; y: number; active: boolean }>({
    x: 0.5,
    y: 0.5,
    active: false,
  });
  const shellRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setAuthChecking(false);
      return;
    }
    api
      .getMe()
      .then((me) => {
        setUser(me);
        setActiveTab(me.role === 'employee' ? 'chat' : 'ticket_queue');
      })
      .catch(() => {
        setStoredToken(null);
      })
      .finally(() => setAuthChecking(false));
  }, []);

  async function refreshConversations(q?: string) {
    const list = await api.listConversations(q);
    setConversations(list);
  }

  async function refreshNotifications() {
    try {
      const [list, countRes] = await Promise.all([
        api.listNotifications(),
        api.getUnreadNotificationCount(),
      ]);
      setNotifications(list);
      setUnreadCount(countRes.unread_count);
    } catch {
      // ignore transient notification polling errors
    }
  }

  useEffect(() => {
    if (!user) return;
    void refreshConversations(historyQuery);
    void refreshNotifications();
  }, [user, historyQuery]);

  function handleLoginSuccess(res: TokenResponse) {
    setStoredToken(res.access_token);
    setUser(res.user);
    setActiveTab(res.user.role === 'employee' ? 'chat' : 'ticket_queue');
    setActiveConversation(null);
  }

  function handleLogout() {
    setStoredToken(null);
    setUser(null);
    setConversations([]);
    setActiveConversation(null);
  }

  async function handleSelectConversation(convId: string) {
    setActiveTab('chat');
    const detail = await api.getConversation(convId);
    setActiveConversation(detail);
  }

  async function handleDeleteConversation(convId: string) {
    await api.deleteConversation(convId);
    if (activeConversation?.conversation_id === convId) {
      setActiveConversation(null);
    }
    await refreshConversations(historyQuery);
  }

  async function handleNewConversation() {
    setActiveTab('chat');
    setActiveConversation(null);
  }

  async function handleStartNewWithPrompt(prompt: string) {
    const created = await api.createConversation();
    const updated = await api.sendMessage(created.conversation_id, prompt);
    setActiveConversation(updated);
    await refreshConversations(historyQuery);
  }

  function handleConversationUpdated(conv: ConversationDetail) {
    setActiveConversation(conv);
    void refreshConversations(historyQuery);
  }

  function handleOpenTicket(ticketId: string) {
    setFocusedTicketId(ticketId);
    setActiveTab(user?.role === 'employee' ? 'my_tickets' : 'ticket_queue');
  }

  const groupedHistory = useMemo(() => groupConversationsByDate(conversations), [conversations]);

  if (authChecking) {
    return (
      <div className="auth-shell">
        <div className="panel-box">Checking workspace session...</div>
      </div>
    );
  }

  if (!user) {
    return <LoginView onLoginSuccess={handleLoginSuccess} />;
  }

  const isStaff = user.role === 'support_engineer' || user.role === 'admin' || user.role === 'super_admin';
  const isAdmin = user.role === 'admin' || user.role === 'super_admin';

  function handleShellMouseMove(e: MouseEvent<HTMLDivElement>) {
    const el = shellRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const x = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const y = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    setCursor({ x, y, active: true });
  }

  function handleShellMouseLeave() {
    setCursor((prev) => ({ ...prev, active: false, x: 0.5, y: 0.5 }));
  }

  return (
    <div
      ref={shellRef}
      className="workspace-shell"
      onMouseMove={handleShellMouseMove}
      onMouseLeave={handleShellMouseLeave}
    >
      <AmbientBubbles cursor={cursor} />
      <aside className="sidebar">
        <div className="sidebar-header">
          <div className="brand-row">
            <div className="brand-identity">
              <BrandMark size={24} />
              <span className="brand-name">NEXAURA</span>
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              aria-label="Notifications"
              title="Notifications"
              onClick={() => {
                setNotificationsOpen((prev) => !prev);
                void refreshNotifications();
              }}
              style={{ position: 'relative', padding: '4px 8px' }}
            >
              <IconBell size={14} />
              {unreadCount > 0 && (
                <span className="badge badge-danger tabular" style={{ marginLeft: 4 }}>
                  {unreadCount}
                </span>
              )}
            </button>
          </div>
          {notificationsOpen && (
            <div className="panel-box" style={{ marginTop: 8, padding: 10, maxHeight: 260, overflowY: 'auto' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                <strong style={{ fontSize: 12 }}>Notifications</strong>
                {unreadCount > 0 && (
                  <button
                    type="button"
                    className="auth-link-btn"
                    style={{ fontSize: 11 }}
                    onClick={() => {
                      void api.markAllNotificationsRead().then(() => refreshNotifications());
                    }}
                  >
                    Mark all read
                  </button>
                )}
              </div>
              {notifications.length === 0 ? (
                <div className="composer-hint">No notifications yet.</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                  {notifications.slice(0, 12).map((n) => (
                    <button
                      key={n.notification_id}
                      type="button"
                      className="history-item"
                      style={{
                        textAlign: 'left',
                        background: n.read ? 'transparent' : 'var(--surface-blue)',
                        padding: 6,
                        borderRadius: 6,
                      }}
                      onClick={() => {
                        if (!n.read) {
                          void api.markNotificationRead(n.notification_id).then(() => refreshNotifications());
                        }
                        if (n.ticket_id) {
                          setNotificationsOpen(false);
                          handleOpenTicket(n.ticket_id);
                        }
                      }}
                    >
                      <div style={{ fontSize: 12, fontWeight: n.read ? 500 : 700 }}>{n.title}</div>
                      <div className="composer-hint" style={{ fontSize: 11 }}>{n.message}</div>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
          <button type="button" className="btn new-chat-btn" onClick={() => void handleNewConversation()}>
            <IconPlus size={15} />
            <span>New conversation</span>
          </button>
        </div>

        <nav className="sidebar-nav" aria-label="Workspace navigation">
          <button
            type="button"
            className={`nav-item ${activeTab === 'chat' ? 'active' : ''}`}
            onClick={() => setActiveTab('chat')}
          >
            <IconChat size={15} />
            <span>Support Chat</span>
          </button>
          <button
            type="button"
            className={`nav-item ${activeTab === 'my_tickets' ? 'active' : ''}`}
            onClick={() => {
              setFocusedTicketId(null);
              setActiveTab('my_tickets');
            }}
          >
            <IconTicket size={15} />
            <span>My Tickets</span>
          </button>
          {isStaff && (
            <button
              type="button"
              className={`nav-item ${activeTab === 'ticket_queue' ? 'active' : ''}`}
              onClick={() => {
                setFocusedTicketId(null);
                setActiveTab('ticket_queue');
              }}
            >
              <IconTicket size={15} />
              <span>Ticket Queue</span>
            </button>
          )}
          {isAdmin && (
            <>
              <button
                type="button"
                className={`nav-item ${activeTab === 'knowledge' ? 'active' : ''}`}
                onClick={() => setActiveTab('knowledge')}
              >
                <IconDocument size={15} />
                <span>Knowledge Base</span>
              </button>
              <button
                type="button"
                className={`nav-item ${activeTab === 'governance' ? 'active' : ''}`}
                onClick={() => setActiveTab('governance')}
              >
                <IconShield size={15} />
                <span>Audit & Admin</span>
              </button>
            </>
          )}
        </nav>

        <div className="history-search-wrap">
          <div className="search-box">
            <IconSearch size={14} />
            <input
              type="search"
              placeholder="Search conversations"
              value={historyQuery}
              onChange={(e) => setHistoryQuery(e.target.value)}
              aria-label="Search conversation history"
            />
          </div>
        </div>

        <div className="history-list" aria-label="Conversation history">
          {conversations.length === 0 ? (
            <div className="composer-hint" style={{ padding: '10px 6px' }}>
              No prior support conversations.
            </div>
          ) : (
            Object.entries(groupedHistory).map(([label, items]) =>
              items.length > 0 ? (
                <div key={label}>
                  <div className="history-group-label">{label}</div>
                  {items.map((item) => (
                    <div
                      key={item.conversation_id}
                      className={`history-row-wrap ${
                        activeTab === 'chat' && activeConversation?.conversation_id === item.conversation_id ? 'active' : ''
                      }`}
                    >
                      <button
                        type="button"
                        className="history-item"
                        onClick={() => void handleSelectConversation(item.conversation_id)}
                      >
                        <div className="history-item-title">{item.title}</div>
                        <div className="history-item-meta">
                          <span>{item.category.replace('_', ' ')}</span>
                          {item.urgency && <span className="tabular">{item.urgency}</span>}
                        </div>
                      </button>
                      <button
                        type="button"
                        className="history-delete-btn"
                        title="Delete conversation"
                        aria-label={`Delete conversation ${item.title}`}
                        onClick={() => void handleDeleteConversation(item.conversation_id)}
                      >
                        <IconTrash size={13} />
                      </button>
                    </div>
                  ))}
                </div>
              ) : null,
            )
          )}
        </div>

        <div className="sidebar-footer">
          <div>
            <div className="user-ident-name">{user.full_name}</div>
            <div className="user-ident-role">{user.role.replace('_', ' ')}</div>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={handleLogout}
            title="Sign out"
            aria-label="Sign out"
          >
            <IconLogout size={14} />
          </button>
        </div>
      </aside>

      {activeTab === 'chat' && (
        <SupportChatView
          user={user}
          conversation={activeConversation}
          onConversationUpdated={handleConversationUpdated}
          onStartNewWithPrompt={handleStartNewWithPrompt}
          onOpenTicket={handleOpenTicket}
        />
      )}
      {activeTab === 'my_tickets' && (
        <TicketsView user={user} mode="my" initialTicketId={focusedTicketId} />
      )}
      {activeTab === 'ticket_queue' && isStaff && (
        <TicketsView user={user} mode="queue" initialTicketId={focusedTicketId} />
      )}
      {activeTab === 'knowledge' && isAdmin && (
        <AdminView
          section="knowledge"
          currentUser={user}
          initialDraftTopic={kbDraftTopic}
          onClearDraftTopic={() => setKbDraftTopic(null)}
        />
      )}
      {activeTab === 'governance' && isAdmin && (
        <AdminView
          section="governance"
          currentUser={user}
          onCreateKbFromGap={(topic) => {
            setKbDraftTopic(topic);
            setActiveTab('knowledge');
          }}
        />
      )}
    </div>
  );
}

export default App;
