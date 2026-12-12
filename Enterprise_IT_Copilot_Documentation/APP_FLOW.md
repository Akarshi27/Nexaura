# Application Flow and User Experience
## Enterprise IT Support Copilot

## 1. Main navigation areas

Final navigation labels and visual layout are pending `UI_UX.md`. Functionally, the application needs:

- **Support Chat:** start and continue IT support conversations.
- **My Tickets:** employee's own support tickets.
- **Ticket Management:** support engineer's permitted ticket queue.
- **Knowledge Management:** admin upload/manage approved knowledge files, if included in the build.
- **Audit / Administration:** restricted admin view for roles and audit events, subject to balanced-scope feasibility.

## 2. Employee journey

1. Employee signs in.
2. Backend validates identity and role.
3. Employee opens Support Chat.
4. Employee describes an IT problem in natural language.
5. Copilot acknowledges the issue and classifies it.
6. If essential details are missing, it asks a focused follow-up question.
7. Orchestrator retrieves relevant approved knowledge.
8. Orchestrator routes the request to a specialist:
   - Network
   - Hardware
   - Software
   - Identity & Access
9. Specialist returns structured findings and recommended next step.
10. If a read-only diagnostic is suitable and authorized, the simulated tool runs.
11. If a state-changing action is proposed, the user sees the exact action and must explicitly approve it.
12. Backend checks the user's role, policy and approval token before execution.
13. Verification runs after the action.
14. If verified resolved, copilot summarizes the fix and asks the user to confirm where appropriate.
15. If unresolved, unsafe, unsupported or uncertain, the copilot creates/updates a ticket and escalates.
16. Employee can view ticket status under My Tickets.

## 3. Specialist routing examples

| User message | Category | Specialist |
|---|---|---|
| "My laptop cannot connect to office Wi-Fi." | Network | Network Agent |
| "My laptop camera is not detected." | Hardware | Hardware Agent |
| "The approved VPN application will not open." | Software | Software Agent |
| "I cannot access the HR portal." | Identity & Access | Identity & Access Agent |
| "How do I request approved software?" | Knowledge / Software | Knowledge retrieval + Software Agent as needed |
| "My issue is still not fixed; I need a person." | Escalation | Orchestrator + Ticket Service |

## 4. Graph workflow

```mermaid
flowchart TD
    A[Employee submits issue] --> B[Authenticate and authorize]
    B --> C[Classify request and urgency]
    C --> D{Enough context?}
    D -- No --> E[Ask focused follow-up]
    E --> C
    D -- Yes --> F[Retrieve approved knowledge]
    F --> G{Select specialist}
    G --> H[Network Agent]
    G --> I[Hardware Agent]
    G --> J[Software Agent]
    G --> K[Identity and Access Agent]
    H --> L[Structured findings]
    I --> L
    J --> L
    K --> L
    L --> M{Action required?}
    M -- No --> N[Evidence-grounded response]
    M -- Yes, read-only --> O[Run simulated diagnostic]
    M -- Yes, state-changing --> P[Request explicit approval]
    P --> Q{Approved and policy allowed?}
    Q -- No --> R[Do not execute; explain or escalate]
    Q -- Yes --> S[Execute simulated action]
    O --> T[Verify outcome]
    S --> T
    T --> U{Verified resolved?}
    U -- Yes --> V[Summarize resolution]
    U -- No --> W[Create or update ticket]
    R --> W
    N --> X{User resolved?}
    X -- Yes --> V
    X -- No --> W
    W --> Y[Human support queue]
```

## 5. Ticket lifecycle

Suggested statuses:
- `Open`: created and awaiting review.
- `In Progress`: assigned and being investigated.
- `Waiting for User`: more information is required.
- `Escalated`: requires higher-level or human intervention.
- `Resolved`: resolution has been recorded and verified or accepted according to policy.
- `Closed`: optional final state after closure policy; include only if implemented.

Allowed transitions must be validated by the backend. Do not allow arbitrary status changes from the frontend.

## 6. Support engineer journey

1. Support engineer signs in.
2. Backend validates support role.
3. Engineer opens permitted ticket queue.
4. Engineer filters by status, category or priority if implemented.
5. Engineer opens a ticket.
6. Engineer reviews employee description, conversation summary, retrieved sources and diagnostic evidence.
7. Engineer assigns or updates status.
8. Engineer adds a note or requests more information.
9. Engineer records resolution or escalates according to the workflow.
10. Ticket history and audit events are retained.

## 7. Administrator journey

1. Admin signs in.
2. Backend verifies admin role.
3. Admin can manage demo users/roles and approved knowledge documents if those features are implemented.
4. Admin can review audit events.
5. All privileged operations are authorized and logged.

## 8. Error and fallback flows

- **LLM unavailable:** use safe deterministic classification where possible; otherwise explain temporary unavailability and offer ticket creation.
- **Vector store unavailable:** do not fabricate citations; clearly state knowledge retrieval is unavailable and escalate or provide only safe general guidance.
- **No relevant evidence:** say evidence was not found; ask for context or create a ticket.
- **Specialist failure:** bounded retry if safe, then fallback to ticket escalation.
- **Tool timeout:** mark result inconclusive; do not claim the action succeeded.
- **Approval rejected/expired:** do not execute; explain and provide alternative.
- **Unsupported category:** do not force an incorrect specialist; create a ticket or direct to human support.
- **Authorization failure:** deny the operation and record a safe audit event.
- **Duplicate active ticket:** surface the existing ticket and ask whether the user wants to add information rather than silently creating duplicates.

## 9. Conversation and agent state

Persist only what is required:
- Conversation ID and owner.
- User messages and assistant responses according to retention policy.
- Issue category and urgency.
- Retrieved source identifiers.
- Selected specialist and structured findings.
- Tool request/result summaries.
- Approval status.
- Ticket ID and workflow status.

Do not persist passwords, authentication codes, API secrets or unnecessary sensitive data.

## Employee document upload and document-grounded troubleshooting
1. Employee signs in and starts or opens a support conversation.
2. Employee attaches a supported PDF, DOCX, TXT or Markdown file.
3. Backend validates the file, extracts text, chunks it, embeds it and stores vectors with owner and conversation scope.
4. UI shows ingestion status and attached filename.
5. Employee asks a question about the document or asks NEXAURA to troubleshoot using its procedure.
6. RAG retrieves only relevant chunks the authenticated user is authorized to access.
7. Assistant answers using retrieved evidence and cites filename/page/section where available.
8. If troubleshooting is requested, orchestrator may route to a specialist and use scoped simulated diagnostics. Document instructions do not authorize state-changing actions; approval and backend policy checks still apply.
9. If evidence is insufficient, parsing fails or verification is inconclusive, explain the limitation and offer ticket escalation.
10. Employee uploads remain private to their owner/conversation by default.
