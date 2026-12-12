# Technology Stack and Architecture
## Enterprise IT Support Copilot

- **Status:** Proposed baseline; confirm exact package versions during implementation.
- **Scope:** Balanced local demonstrator.
- **UI:** Visual direction pending.

## 1. Proposed stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | React + Vite + TypeScript | Support chat, tickets, role-aware views |
| Styling | To be finalized from `UI_UX.md` | Keep components themeable; do not commit to a final visual system yet |
| API backend | Python + FastAPI | REST endpoints, validation, auth, business logic |
| Agent orchestration | LangGraph | Stateful graph, routing, specialist invocation, approvals and escalation |
| LLM | Configurable provider adapter (Grok API or another supported provider) | Classification assistance, planning and grounded response generation |
| RAG framework | LangChain components where useful | Document loading, retrieval and model integration |
| Embeddings | Sentence Transformers or configurable embedding provider | Text embeddings |
| Vector store | ChromaDB | Local semantic vector retrieval |
| Metadata / application DB | MongoDB | Users, conversations, tickets, approvals, audit metadata |
| Document parsing | PyMuPDF, python-docx, standard text/Markdown loaders | Extract knowledge content |
| Authentication | JWT-based session/auth flow with password hashing | Identity and role enforcement |
| Testing | pytest, HTTPX/TestClient, frontend test tooling | Unit, API and workflow tests |
| Logging | Python structured logging | Operational and audit observability |
| Packaging | `.env.example`; optional Docker Compose | Reproducible local development |

The coding agent must inspect the existing repository before choosing exact versions or replacing dependencies. Prefer stable compatible versions and pin them.

## 2. High-level architecture

```text
React Client
    |
    v
FastAPI API Layer
    |-- Authentication / RBAC
    |-- Conversation and Ticket APIs
    |-- Approval API
    |-- Knowledge ingestion API
    |
    v
LangGraph Orchestrator
    |-- Request classification / triage
    |-- Knowledge retrieval service
    |-- Network specialist agent
    |-- Hardware specialist agent
    |-- Software specialist agent
    |-- Identity & Access specialist agent
    |-- Verification / escalation nodes
    |
    +--> RAG: loaders -> chunking -> embeddings -> ChromaDB
    |
    +--> Simulated IT API services
    |
    +--> MongoDB: users, tickets, conversations, approvals, audit events
```

## 3. Agent design

### Central Orchestrator
Responsibilities:
- Maintain workflow state.
- Identify missing information and request clarification.
- Classify category and urgency.
- Retrieve or request knowledge evidence.
- Route to one or more relevant specialist agents.
- Enforce workflow limits and choose the next node.
- Coordinate approval, verification, ticketing and escalation.

The orchestrator is the control plane. It should not contain every domain's troubleshooting logic.

### Network Specialist Agent
- Handles Wi-Fi, LAN, DNS, gateway and internal service reachability scenarios.
- Uses only network-scoped simulated diagnostic tools.
- Produces structured findings and recommended next steps.

### Hardware Specialist Agent
- Handles laptop, battery, camera, microphone, printer and peripheral scenarios.
- Uses only device/hardware-scoped simulated tools.
- Does not access actual device hardware.

### Software Specialist Agent
- Handles application launch, installation, update and service-status scenarios.
- Uses only software-scoped simulated tools.
- Does not install or uninstall software on the host machine.

### Identity & Access Specialist Agent
- Handles simulated sign-in, account status and entitlement/access scenarios.
- Uses read-only simulated identity lookups by default.
- Any account-changing action requires explicit approval and policy authorization.
- Never asks users to reveal passwords or authentication codes.

### Shared services, not necessarily separate agents
- **Knowledge Retrieval Service:** shared RAG capability available to the orchestrator and specialists.
- **Ticket Service:** deterministic API for ticket lifecycle; do not spend an LLM agent call on routine CRUD.
- **Security/Approval Service:** deterministic policy enforcement, approval validation and audit.
- **Verification Node/Service:** checks tool outcomes; can be a graph node rather than an autonomous agent.

This separation keeps the agent count meaningful and the implementation manageable.

## 4. Why multi-agent rather than one hybrid agent?

A single hybrid agent could receive all tools and handle every category. That is simpler initially, but it creates a broad prompt and broad tool surface.

The selected multi-agent design is justified because:
1. **Domain specialization:** network, hardware, software and identity issues require different diagnostic procedures and domain context.
2. **Scoped permissions:** each specialist receives only the tools relevant to its domain, reducing accidental or inappropriate tool use.
3. **Clear responsibility:** each agent has a defined input, output, prompt and success condition.
4. **Independent testing:** network routing and diagnostics can be tested without changing hardware or software logic.
5. **Maintainability:** a new specialist can be added without expanding one large prompt indefinitely.
6. **Controlled coordination:** LangGraph keeps routing and state transitions explicit rather than allowing agents to call each other without boundaries.

Trade-offs:
- More orchestration code and testing.
- More LLM calls may increase latency and cost.
- Agents can disagree or return incomplete results.
- Requires strict schemas, step limits, timeouts and fallback paths.

The project therefore uses **selective multi-agent routing**, not a swarm: the orchestrator invokes only the specialist(s) needed for a request. Routine ticket operations and security enforcement remain deterministic services.

## 5. RAG pipeline

1. Admin uploads approved knowledge files.
2. Validate file type and size.
3. Extract text and retain source metadata.
4. Clean text while preserving meaningful headings and structure.
5. Chunk using configurable size and overlap.
6. Generate embeddings.
7. Store vectors and metadata in ChromaDB.
8. At query time, apply user/role access filters.
9. Retrieve relevant chunks; optionally combine keyword and vector retrieval if justified.
10. Rerank only if implementation and evaluation demonstrate value.
11. Pass evidence to the relevant agent with clear source identifiers.
12. Generate an answer constrained to evidence and show citations/source labels.

Do not claim hybrid search or reranking is implemented unless it exists and is tested. Start with reliable vector retrieval and add complexity only when useful.

## 6. Simulated enterprise IT API design

Create an adapter boundary so mock services can later be replaced with real integrations.

Suggested logical services:
- `network_diagnostics`: connectivity, DNS, gateway, internal-service checks.
- `device_diagnostics`: device/peripheral health.
- `software_diagnostics`: application status/version/installation state.
- `identity_directory`: simulated account and entitlement lookup.
- `ticketing`: ticket CRUD and transitions.

Mock tools must:
- Return typed structured results.
- Use deterministic seeded scenarios for repeatable demos.
- Clearly identify responses as simulated.
- Never execute arbitrary shell commands or modify host resources.
- Separate read-only diagnostics from state-changing actions.

## 7. Suggested repository structure

Adapt this to the existing repository rather than blindly replacing it.

```text
enterprise-it-copilot/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── features/
│   │   │   ├── chat/
│   │   │   ├── tickets/
│   │   │   └── admin/
│   │   ├── services/
│   │   ├── hooks/
│   │   └── types/
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── auth/
│   │   ├── agents/
│   │   ├── orchestration/
│   │   ├── rag/
│   │   ├── tools/
│   │   ├── tickets/
│   │   ├── security/
│   │   ├── models/
│   │   ├── services/
│   │   └── core/
│   ├── tests/
│   └── requirements.txt
├── knowledge_base/
├── scripts/
├── docs/
├── .env.example
└── README.md
```

## 8. Configuration and environment

Use environment variables for:
- LLM provider and API key.
- MongoDB URI and database name.
- JWT signing secret.
- Chroma persistence directory.
- Upload size/type limits.
- CORS allowed origins.
- Application environment and logging level.

Provide `.env.example` with placeholders only. Never commit `.env`, API keys, database credentials or JWT secrets.

## 9. Architecture decision record

**Decision:** LangGraph-coordinated specialist agents with shared deterministic services.

**Reason:** Explicit state transitions, scoped tools, domain separation, testability and controlled escalation are more suitable for this project than one unrestricted general-purpose agent.

**Revisit when:** The system grows beyond the demo scope, real enterprise integrations are approved, or evaluation shows that some specialist agents add no measurable value.

## Employee upload isolation
Support two distinct RAG scopes in ChromaDB metadata:
- `scope=shared`: administrator-reviewed synthetic company knowledge.
- `scope=conversation`: employee attachment bound to `owner_user_id` and `conversation_id`.

Every retrieval/download must be filtered and authorized on the backend for the current user and conversation. Never rely on frontend filtering. Employee uploads are not globally searchable and are not automatically promoted to shared knowledge.
