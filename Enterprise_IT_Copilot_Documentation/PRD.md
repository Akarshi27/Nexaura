# Product Requirements Document (PRD)
## Enterprise IT Support Copilot

- **Version:** 1.0
- **Status:** Approved project direction; UI/UX pending
- **Product category:** Agentic AI, RAG, enterprise IT service support
- **Target implementation:** Balanced, demonstrable academic project

## 1. Product summary

The Enterprise IT Support Copilot is an AI-powered helpdesk application that helps employees diagnose and resolve common workplace IT issues. It combines retrieval-augmented generation (RAG), a central agent orchestrator, domain-specialized agents, simulated enterprise IT tools, ticket management, and controlled human approval.

The product extends a conventional IT chatbot into a workflow system: understand the issue, retrieve trusted knowledge, select a specialist, investigate using permitted tools, recommend or perform a simulated action, verify the outcome, and resolve or escalate the case.

## 2. Problem statement

Enterprise IT support teams commonly face:
- High volumes of repetitive support requests.
- Delays while employees wait for a support engineer.
- Technical instructions spread across manuals, FAQs, policies and previous tickets.
- Inconsistent troubleshooting steps.
- Poorly structured tickets with missing diagnostic context.
- Limited self-service support outside normal working hours.

## 3. Product vision and objectives

Deliver a secure, understandable and testable self-service IT support experience that:
1. Gives employees a single place to report IT problems.
2. Grounds technical guidance in approved knowledge sources.
3. Routes requests to the appropriate specialist agent.
4. Performs safe, simulated diagnostics and approved actions.
5. Verifies outcomes rather than assuming an action worked.
6. Creates useful support tickets and escalates unresolved cases.
7. Makes agent decisions, sources, actions and status visible for review.

## 4. Target users and roles

### Employee
- Starts a support conversation.
- Describes an issue and provides requested context.
- Reviews evidence-backed troubleshooting steps.
- Approves actions when required by policy.
- Views their own tickets and their status.

### IT Support Engineer
- Views and manages tickets within their permissions.
- Reviews conversation summaries and diagnostic evidence.
- Adds internal notes and changes ticket status.
- Takes over unresolved cases.

### Administrator
- Manages users, roles and access policy in the demo environment.
- Uploads or manages approved knowledge documents if this feature is enabled.
- Views audit events and system-level status.

Role-based access must be enforced by the backend, not only hidden in the frontend.

## 5. Core use cases

1. **Network issue:** Employee cannot connect to company Wi-Fi or an internal service.
2. **Hardware issue:** Laptop battery, camera, microphone, printer or peripheral is not working.
3. **Software issue:** An approved application fails to launch, install or update.
4. **Identity and access issue:** Employee cannot sign in or lacks access to a resource.
5. **Knowledge question:** Employee asks how to perform an approved IT procedure.
6. **Unresolved issue:** The copilot cannot safely resolve the problem and creates or updates a ticket for human support.
7. **Ticket follow-up:** Employee or engineer checks ticket status and history.

## 6. Functional requirements

### FR-01 — Authentication and roles
- Provide a demonstrable sign-in flow.
- Support at least `employee`, `support_engineer` and `admin` roles.
- Protect backend routes and enforce resource ownership.
- Use secure password hashing if local credentials are implemented.
- Do not hardcode secrets or credentials.

### FR-02 — IT support conversation
- Accept natural-language issue descriptions.
- Ask targeted follow-up questions when essential context is missing.
- Maintain conversation/session context.
- Show the current issue category, urgency and support status where useful.

### FR-03 — Classification and routing
- Classify requests into network, hardware, software, identity/access, knowledge/general or unknown.
- Estimate urgency using explicit rules plus model assistance.
- Route to the most relevant specialist agent.
- Use a safe fallback when confidence is low or the category is unsupported.

### FR-04 — Enterprise knowledge RAG
- Ingest approved PDF, DOCX and TXT/Markdown knowledge files, subject to implementation feasibility.
- Extract, clean, chunk and embed document text.
- Store searchable chunks with metadata such as source filename, page/section where available, category and access scope.
- Retrieve relevant evidence for answers and troubleshooting.
- Display source references for knowledge-grounded answers.
- State when evidence is insufficient; do not invent company policy.

### FR-05 — Specialist troubleshooting
Implement scoped specialist agents:
- **Network Agent:** simulated connectivity, DNS, gateway and service reachability checks.
- **Hardware Agent:** simulated device, peripheral, battery and hardware-status checks.
- **Software Agent:** simulated application status, version, installation and process checks.
- **Identity & Access Agent:** simulated account status, access entitlement and authentication checks.

Each specialist must have a defined system prompt, input/output contract, allowed tools and fallback behavior. Agents must not receive unrestricted access to every tool.

### FR-06 — Simulated IT tools and APIs
Provide deterministic mock services for supported diagnostics and actions. Examples:
- Connectivity diagnostic.
- DNS/service reachability check.
- Device health/peripheral status check.
- Application status check.
- Account/access status lookup.
- Simulated service restart or cache-clear action where safe.

Every tool must clearly identify itself as simulated. Return structured results, including success/failure, diagnostic details and a timestamp or request identifier. Do not run arbitrary shell commands or modify the host machine.

### FR-07 — Ticket management
- Create tickets with a unique ID.
- Store title, description, category, priority, requester, status, timestamps, conversation reference, diagnostic evidence and assigned queue/agent.
- Support status transitions such as `Open`, `In Progress`, `Waiting for User`, `Escalated` and `Resolved`.
- Allow permitted support engineers to add notes, assign and update tickets.
- Prevent employees from viewing other employees' tickets.
- Avoid duplicate tickets where a suitable active ticket already exists; ask or explain before creating another when appropriate.

### FR-08 — Action approval and safety
- Classify tools as read-only diagnostics or state-changing actions.
- Read-only simulated diagnostics may run automatically when authorized.
- State-changing or sensitive actions require explicit user approval and a backend policy check.
- Approval must be tied to a specific action and its parameters.
- Reject expired, altered, duplicate or unauthorized approvals.
- Record approval and execution outcomes in the audit log.

### FR-09 — Verification
- After a simulated action, run a relevant verification check.
- Never report resolution solely because an action endpoint returned success.
- If verification fails or is inconclusive, explain the result and create/update a ticket or escalate.
- Preserve diagnostic evidence for the support engineer.

### FR-10 — Human escalation
- Escalate when confidence/evidence is insufficient, an action is disallowed, a diagnostic fails repeatedly, the issue is outside supported categories, or the user requests a human.
- Provide a concise handoff summary, steps already attempted, tool results, relevant sources and remaining questions.

### FR-11 — Audit and observability
- Record relevant events: login/security events, agent routing, retrieval references, tool requests, approval decisions, ticket changes and escalation.
- Do not log passwords, tokens, secrets or unnecessary sensitive content.
- Provide useful structured application logs and understandable error messages.

### FR-12 — Evaluation
Provide a small repeatable evaluation set covering:
- Classification and routing.
- Retrieval relevance and citation correctness.
- Tool selection and parameter validity.
- Approval enforcement.
- Verification and escalation.
- Ticket creation and access control.

Report measured results honestly. Do not invent performance metrics.

## 7. Non-functional requirements

### Security and privacy
- Least privilege and backend-enforced RBAC.
- Validate and sanitize inputs.
- Keep secrets in environment variables.
- Restrict file upload type and size.
- Prevent prompt injection in retrieved documents from overriding system rules.
- Apply access filtering before exposing retrieved chunks.
- Use safe error handling and avoid leaking internal stack traces to users.
- Use simulated APIs by default.

### Reliability
- Handle model/API timeouts and provider errors.
- Include bounded retries where safe.
- Use deterministic fallbacks for classification and mock tools.
- Prevent infinite agent loops with step limits and timeouts.
- Make ticket and action operations idempotent where practical.

### Usability
- Make the support status and next step understandable.
- Distinguish AI guidance, retrieved evidence, simulated tool output and human actions.
- Provide useful empty, loading, error and confirmation states.
- UI visual design remains pending the user's separate reference.

### Maintainability
- Separate frontend, API, orchestration, retrieval, tools, data models and configuration.
- Use typed schemas/contracts.
- Include tests, seed data and reproducible setup instructions.

## 8. Balanced implementation scope

### In scope
- Working React frontend and FastAPI backend.
- Demonstrable authentication and role-based access.
- Chat-based issue intake.
- Four specialist agents coordinated by LangGraph orchestrator.
- RAG over a small set of supplied/demo IT documents.
- Simulated diagnostic and action APIs.
- Approval gate for state-changing actions.
- Verification and escalation.
- Ticket creation, listing, detail and updates.
- Audit events, structured logs and core tests.
- Local setup and optional Docker support if it does not destabilize the core build.

### Out of scope for the first release
- Real ServiceNow/Jira/Active Directory/Entra ID/Intune/EDR/network integrations.
- Real password resets, account unlocks, device changes or production network modifications.
- Autonomous privileged actions.
- Production-grade enterprise SSO, multi-tenant deployment or high availability.
- Proactive monitoring of live infrastructure.
- Fine-tuning a foundation model.
- Complex analytics dashboards beyond useful basic operational summaries.
- Final visual styling before the UI reference is supplied.

## 9. Success criteria / acceptance criteria

The project is acceptable when:
1. A user can sign in and their role is enforced by backend APIs.
2. An employee can submit a natural-language IT issue.
3. The orchestrator classifies and routes supported issues to the appropriate specialist.
4. The knowledge layer retrieves relevant seeded documents and the answer exposes source references.
5. At least one working simulated diagnostic path exists for each specialist category.
6. A state-changing simulated action cannot execute without valid explicit approval.
7. The system performs a verification check after an action and does not falsely claim success.
8. An unresolved issue creates or updates a ticket with useful evidence.
9. Employees cannot access another employee's tickets.
10. Support engineers can view and update tickets within their role.
11. Audit events record key decisions and actions without storing secrets.
12. Automated tests cover core routing, retrieval, permission, approval, ticket and verification behavior.
13. A new developer can run the project by following the README.

## 10. Key product principles

- Evidence before assertion.
- Least privilege before convenience.
- Simulate before integrating with real enterprise systems.
- Verify before declaring resolution.
- Escalate rather than guess.
- Keep agents specialized and their tools scoped.
- Make important decisions traceable.

### FR-04A — Employee-uploaded conversation documents
- Employees can attach PDF, DOCX, TXT or Markdown documents directly inside a support conversation.
- Employees can ask specific questions about the uploaded document or request troubleshooting that follows its relevant instructions.
- Answers cite filename and page/section where available and distinguish user-uploaded evidence from shared company demo knowledge.
- Uploads are private to the authenticated owner and conversation by default; never publish them automatically to shared knowledge.
- Backend retrieval/download endpoints enforce owner/conversation authorization. If parsing or retrieval fails, explain this rather than inventing an answer.
