# NEXAURA Enterprise IT Support Copilot — Complete Workflow & File-by-File Architecture Guide

NEXAURA is an Enterprise IT Support Copilot built as a full-stack multi-agent web application (**React + TypeScript + Vite** frontend, **FastAPI + LangGraph + ChromaDB + MongoDB** backend). It combines hybrid Retrieval-Augmented Generation (RAG), intent triage, domain-scoped specialist diagnostics (Network, Hardware, Software, Identity & Access), human-in-the-loop approval gates for state-changing simulated actions, security guardrails, SLA-tracked support ticketing, and role-based governance (`employee`, `support_engineer`, `admin`, `super_admin`).

> **Simulation Boundary:** All diagnostic and remediation tools are safe, deterministic **simulations** inside `backend/app/tools/`. For devices or printers not present in the simulated inventory, tools return `inconclusive` and escalate to human IT support rather than fabricating inspection results.

---

## Table of Contents
1. [Part 1: Complete End-to-End Application Workflow](#part-1-complete-end-to-end-application-workflow)
   - [1.1 High-Level System Architecture](#11-high-level-system-architecture)
   - [1.2 Backend Startup & Bootstrapping Sequence](#12-backend-startup--bootstrapping-sequence)
   - [1.3 Identity, Employee ID Numbers, Signup & RBAC](#13-identity-employee-id-numbers-signup--rbac)
   - [1.4 Frontend Workspace Shell & Navigation Flow](#14-frontend-workspace-shell--navigation-flow)
   - [1.5 Support Chat & LangGraph Orchestration Workflow](#15-support-chat--langgraph-orchestration-workflow)
   - [1.6 Hybrid RAG Retrieval, Private Uploads & Vision OCR](#16-hybrid-rag-retrieval-private-uploads--vision-ocr)
   - [1.7 Scoped Specialist Agents & Simulated Approval Gates](#17-scoped-specialist-agents--simulated-approval-gates)
   - [1.8 Ticket Lifecycle, SLA Escalation & Staff AI Assist](#18-ticket-lifecycle-sla-escalation--staff-ai-assist)
   - [1.9 Feedback, Knowledge Gaps & Admin Governance](#19-feedback-knowledge-gaps--admin-governance)
2. [Part 2: Folder-by-Folder & File-by-File Reference](#part-2-folder-by-folder--file-by-file-reference)
   - [Root Directory (`/`)](#root-directory)
   - [`backend/`](#backend)
   - [`backend/app/`](#backendapp)
   - [`backend/app/core/`](#backendappcore)
   - [`backend/app/models/`](#backendappmodels)
   - [`backend/app/auth/`](#backendappauth)
   - [`backend/app/api/`](#backendappapi)
   - [`backend/app/agents/`](#backendappagents)
   - [`backend/app/orchestration/`](#backendapporchestration)
   - [`backend/app/rag/`](#backendapprag)
   - [`backend/app/security/`](#backendappsecurity)
   - [`backend/app/services/`](#backendappservices)
   - [`backend/app/tickets/`](#backendapptickets)
   - [`backend/app/tools/`](#backendapptools)
   - [`backend/scripts/`](#backendscripts)
   - [`backend/tests/`](#backendtests)
   - [`frontend/`](#frontend)
   - [`frontend/public/`](#frontendpublic)
   - [`frontend/src/`](#frontendsrc)
   - [`frontend/src/components/`](#frontendsrccomponents)
   - [`frontend/src/features/auth/`](#frontendsrcfeaturesauth)
   - [`frontend/src/features/chat/`](#frontendsrcfeatureschat)
   - [`frontend/src/features/tickets/`](#frontendsrcfeaturestickets)
   - [`frontend/src/features/admin/`](#frontendsrcfeaturesadmin)
   - [`frontend/src/services/`](#frontendsrcservices)
   - [`frontend/src/styles/`](#frontendsrcstyles)
   - [`frontend/src/types/`](#frontendsrctypes)
   - [`Enterprise_IT_Copilot_Documentation/`](#enterprise_it_copilot_documentation)
   - [`Enterprise_IT_Copilot_Documentation/sample_knowledge_base/`](#enterprise_it_copilot_documentationsample_knowledge_base)
   - [Runtime & Build Directories (Git-Ignored)](#runtime--build-directories-git-ignored)

---

## Part 1: Complete End-to-End Application Workflow

### 1.1 High-Level System Architecture

```mermaid
flowchart LR
    UI["React + Vite SPA<br/>(LoginView, SupportChatView, TicketsView, AdminView)"]
    API["FastAPI Backend<br/>(/api/auth, /api/conversations, /api/knowledge, /api/approvals, /api/tickets, /api/notifications, /api/admin)"]
    SEC["Security & Guardrails<br/>(JWT, RBAC, Secret/PII Redaction, Prompt-Injection Filter, Rate Limit)"]
    LG["LangGraph Orchestrator<br/>(triage → retrieve → specialist/clarify/kb/escalate → approval_gate → respond)"]
    LLM["LLMAdapter<br/>(Gemini + Rate-Limit Fallback Chain / OpenAI-Compatible / Deterministic Fallback)"]
    RAG["Hybrid RAG Engine<br/>(ChromaDB Vectors + BM25 + RRF + Optional LLM Rerank)"]
    TOOLS["Scoped Simulated Tools<br/>(Network, Hardware, Software, Identity & Access)"]
    DB["MongoDB + GridFS<br/>(Users, IDs, Conversations, Tickets, Approvals, Audit, Notifications, Gaps)"]

    UI -->|HTTPS JSON / Bearer JWT| API
    API --> SEC
    SEC --> LG
    LG --> LLM
    LG --> RAG
    LG --> TOOLS
    API --> DB
    RAG --> DB
```

---

### 1.2 Backend Startup & Bootstrapping Sequence

When `uvicorn app.main:app` boots, `create_app()` in [`backend/app/main.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/main.py) configures CORS, registers centralized exception handlers (`register_exception_handlers`), mounts all seven API routers plus `/api/health`, and runs the FastAPI `lifespan` startup pipeline in exact order:

1. **Production configuration gate (`validate_production_settings()`):** When `APP_ENV=production`, rejects insecure placeholder `JWT_SECRET_KEY` values, empty/placeholder `MONGODB_URI`, empty `CORS_ORIGINS`, or wildcard `*` origins in production.
2. **Local storage directories:** Ensures upload (`backend/data/uploads` by default) and ChromaDB (`backend/data/chroma_db` by default) folders exist.
3. **MongoDB indexes (`ensure_indexes()`):** Creates unique and query indexes across `users`, `id_numbers`, `conversations`, `tickets`, `approvals`, `documents`, `deleted_seed_documents`, `audit_events`, `notifications`, `answer_feedback`, and `knowledge_gaps`.
4. **Startup Super Admin bootstrap (`ensure_startup_super_admin()`):** Reads `SUPER_ADMIN_EMAIL`, `SUPER_ADMIN_PASSWORD`, and `SUPER_ADMIN_ID`. If no `super_admin` exists and all three are valid (valid email, password rules, `SA-######` format), creates the `super_admin` account and claims/records its ID without ever overwriting an existing `super_admin` or logging credentials. If a non-super-admin account already uses that email, logs a warning and skips promotion.
5. **Production demo credential rotation (`rotate_unconfigured_demo_accounts_in_production()`):** Rotates unconfigured default demo account passwords in production if not intentionally configured.
6. **Optional demo user seeding (`seed_demo_users()`):** In development (or when `SEED_DEMO_USERS=true`), creates starter employee, support engineer, and admin accounts with `DEMO_USER_IDS`.
7. **Shared knowledge base seeding (`seed_sample_knowledge_base()`):** When `SEED_SAMPLE_KB=true`, ingests Markdown files from `Enterprise_IT_Copilot_Documentation/sample_knowledge_base/` into `documents` (with `scope="shared"`), GridFS, and ChromaDB—respecting `deleted_seed_documents` tombstones so admin-deleted seed files stay deleted across restarts.
8. **Ephemeral vector store reconciliation (`reconcile_chroma_from_storage()`):** Rebuilds missing ChromaDB embeddings from GridFS/local disk bytes if a container filesystem restarted cleanly.
9. **Initial SLA check (`check_and_escalate_overdue_tickets()`):** Flags overdue open tickets as SLA-breached, marks `is_overdue=True`, escalates status when overdue, and dispatches staff alerts.

---

### 1.3 Identity, Employee ID Numbers, Signup & RBAC

Authentication uses **Email + Password + ID Number** rather than standalone email/password or legacy access codes:

1. **ID Number Format & Storage (`backend/app/auth/id_numbers.py`):**
   - Regex: `^(SA|ADM|SUP|EMP)-\d{6}$`. Prefix encodes role:
     - `EMP-######` → `employee`
     - `SUP-######` → `support_engineer`
     - `ADM-######` → `admin`
     - `SA-######` → `super_admin`
   - Plaintext IDs are never stored long-term; MongoDB stores `id_number_hash` (SHA-256) and `id_number_hint` (e.g., `EMP-****42`).
2. **Signup Flow (`POST /api/auth/signup`):**
   - Validates name, email, and strong password (`is_valid_password`: ≥8 chars, uppercase, lowercase, digit, special character) and checks `id_number` format.
   - **Direct Employee Self-Signup:** Any `EMP-######` ID number not yet bound to an existing account or conflicting reservation can sign up directly without pre-issuance by an admin.
   - **Privileged Roles (`SUP-######`, `ADM-######`, `SA-######`):** Require an existing `issued` (unused) record in `id_numbers` issued for that email by an authorized admin (`admin` can issue `EMP`/`SUP`; only `super_admin` can issue `ADM`).
   - Marks the reservation `used` so an ID can only be registered once.
3. **Login Flow (`POST /api/auth/login`):**
   - Looks up user by email, verifies bcrypt password (`hash_password`/`verify_password` with 12 rounds), and runs `validate_id_for_login()`.
   - If the email and password are correct but the supplied ID number does not match the user's `id_number_hash`, returns HTTP `401` with exact message `"This is not your ID number."`.
   - Issues a signed HS256 JWT (`create_access_token`) with expiration (`JWT_EXPIRE_MINUTES`).
4. **Demo Hints & Role Enforcement:**
   - `/api/auth/demo-accounts` and `/api/auth/demo-accounts/reveal` work only outside `APP_ENV=production` when `ALLOW_DEMO_LOGIN_HINTS=true` (and optional `DEV_DEMO_REVEAL_PIN`).
   - Every protected route uses `get_current_user` or `require_roles(...)` from `backend/app/auth/security.py`.

---

### 1.4 Frontend Workspace Shell & Navigation Flow

1. [`frontend/src/main.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/main.tsx) mounts `<App />` with styles from [`frontend/src/styles/app.css`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/styles/app.css) and [`frontend/src/styles/tokens.css`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/styles/tokens.css).
2. [`frontend/src/App.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/App.tsx) reads any saved JWT from `localStorage` via [`frontend/src/services/api.ts`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/services/api.ts) and calls `GET /api/auth/me`.
   - Unauthenticated users see [`LoginView`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/features/auth/LoginView.tsx) (Sign In / Create Account toggle, real-time password strength chips, optional non-production demo quick-fill).
   - Authenticated users land on `chat` (`employee`) or `ticket_queue` (`support_engineer`, `admin`, `super_admin`).
3. The persistent left sidebar renders:
   - Brand header (`BrandMark`) + Notification bell popover (`GET /api/notifications`, unread counter badge, mark read/all read).
   - `"New conversation"` button and search box filtering conversation history grouped into `Today`, `Yesterday`, `Previous 7 days`, and `Older`.
   - Role-gated tabs:
     - **Support Chat** (all roles) → [`SupportChatView`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/features/chat/SupportChatView.tsx)
     - **My Tickets** (all roles) → [`TicketsView`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/features/tickets/TicketsView.tsx) (`mode="my"`)
     - **Ticket Queue** (`support_engineer`, `admin`, `super_admin`) → `TicketsView` (`mode="queue"`)
     - **Knowledge Base** & **Audit & Admin** (`admin`, `super_admin`) → [`AdminView`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/features/admin/AdminView.tsx)

---

### 1.5 Support Chat & LangGraph Orchestration Workflow

Every message sent in `SupportChatView` posts to `POST /api/conversations/{conversation_id}/messages`, which applies sliding-window rate limiting (`check_rate_limit`), redacts accidental passwords/OTPs/API keys/SSNs/cards (`sanitize_and_detect_secrets`), appends the redacted user message to MongoDB, and invokes `run_copilot_turn()` in [`backend/app/orchestration/graph.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/orchestration/graph.py):

```mermaid
flowchart TD
    START(["User Turn Input"]) --> TRIAGE["triage node<br/>(Guardrails, Safety Escalation, Smalltalk, Follow-up, LLM/Regex Classification)"]
    TRIAGE -->|greeting / smalltalk / off_topic / malicious / sensitive| NONISSUE["non_issue_respond<br/>(Direct safe reply, no RAG/tools/ticket)"]
    TRIAGE -->|it_issue / it_question / human_request| RETRIEVE["retrieve node<br/>(Scoped Hybrid RAG: ChromaDB + BM25 + RRF + Rerank)"]

    RETRIEVE -->|security / human_request / hardware emergency| ESCALATE["escalate<br/>(Create/Update IT Ticket + Staff Alert)"]
    RETRIEVE -->|network| SPEC_NET["specialist_network"]
    RETRIEVE -->|hardware| SPEC_HW["specialist_hardware"]
    RETRIEVE -->|software| SPEC_SW["specialist_software"]
    RETRIEVE -->|identity_access| SPEC_IAM["specialist_identity"]
    RETRIEVE -->|knowledge_general or grounded unknown| KB_RESP["knowledge_responder"]
    RETRIEVE -->|ambiguous/low-evidence unknown| CLARIFY["clarify"]

    SPEC_NET & SPEC_HW & SPEC_IAM & SPEC_SW -->|needs_clarification| CLARIFY
    SPEC_NET & SPEC_HW & SPEC_IAM & SPEC_SW -->|needs_escalation / no access| ESCALATE
    SPEC_NET & SPEC_HW & SPEC_IAM & SPEC_SW -->|proposed_action| APPR["approval_gate<br/>(Persist Pending Approval Card)"]
    SPEC_NET & SPEC_HW & SPEC_IAM & SPEC_SW -->|resolved / clean diagnostics| RESPOND["respond<br/>(Output Guardrail + Gap Logging)"]

    CLARIFY --> RESPOND
    KB_RESP -->|no strong evidence| ESCALATE
    KB_RESP -->|grounded answer| RESPOND
    APPR --> RESPOND
    ESCALATE --> RESPOND
    NONISSUE --> END(["Return Assistant Message"])
    RESPOND --> END
```

Key orchestration behaviors observed in `graph.py` & `llm.py`:
- **Safety & Emergency Rules:**
  - Prompts containing raw passwords/secrets/OTPs trigger a warning without echoing secrets.
  - Prompt injection (`detect_prompt_injection`) or destructive security bypass attempts are classified `malicious` and refused.
  - Hardware fire/smoke/sparks/burning smells (`HARDWARE_EMERGENCY_RE`) immediately escalate as **P1 (`P1`)** with safety instructions (unplug, evacuate/shut down, call facilities/emergency/IT) without running diagnostics.
  - Physical hardware damage/broken keys (`HARDWARE_PHYSICAL_RE`) clarify device ID or escalate for physical IT inspection.
  - Casual greetings (`hi`, `hello`, `hi bruv`, `good morning`) and thanks are handled smoothly in `non_issue_respond` (via LLM greeting prose with clean deterministic fallback) without asking for device diagnostics or searching the KB.
  - Short follow-ups (e.g., `"laptop-09"`, `"yes"`, `"vpn"`) within 2 turns preserve prior `category` and `urgency`.
- **LLM Rate-Limit Fallback Chain (`backend/app/agents/llm.py`):**
  - When `LLM_PROVIDER=gemini` with an API key, `LLMAdapter` selects candidates starting with `GEMINI_MODEL` (default `gemini-3.8-flash`) followed by `GEMINI_FALLBACK_MODELS` (`gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3.7-flash`, `gemini-3.6-flash`, `gemini-4-hydrogen`, `gemini-3-flash-preview`, `gemini-3.5-flash`, `gemini-2.5-flash-lite`).
  - HTTP `429`/quota errors or timeouts trigger per-model cooldown (`mark_gemini_model_cooldown`) and transparent failover to the next model; if all fail, deterministic fallback answers keep the chat functional (`used_fallback=True`, displayed in UI as `Offline mode`).

---

### 1.6 Hybrid RAG Retrieval, Private Uploads & Vision OCR

Handled in [`backend/app/rag/`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/rag/):
1. **Supported Formats & Validation (`parser.py`):** Accepts `.pdf` (PyMuPDF), `.docx` (`python-docx`), `.txt`, `.md` up to `MAX_UPLOAD_MB` (10 MB default), plus `.png`/`.jpg`/`.jpeg` screenshots in conversations.
2. **Vision Screenshot Parsing (`vision.py`):** Uploaded conversation images are inspected via Gemini multimodal `generateContent` (`extract_error_text_from_screenshot`), generating structured troubleshooting text (visible error codes, symptom summary, suggested domain) indexed cleanly into ChromaDB and attached to the conversation.
3. **Chunking & Persistence (`store.py`):** Extracts section-aware overlapping text chunks, stores source metadata in MongoDB `documents`, backs up raw bytes in MongoDB GridFS (when enabled), and indexes vectors using Gemini embeddings (`gemini-embedding-001` or `gemini-embedding-2-preview`)—or deterministic local hashed embeddings (`NexauraEmbeddingFunction`) if no Gemini key is configured—into ChromaDB collections keyed by provider/model/dimensions.
4. **Scoped Hybrid Search (`retrieve_relevant_passages`):**
   - Queries ChromaDB vector similarity AND in-memory BM25 keyword scores (`bm25.py`) ONLY across `scope="shared"` documents plus `scope="conversation"` documents matching both `owner_user_id == current_user.user_id` AND `conversation_id == active_conversation`.
   - Fuses semantic + lexical rankings using Reciprocal Rank Fusion (`reciprocal_rank_fusion`), applies `_is_authorized_meta()` defense-in-depth, sanitizes excerpts against indirect prompt injection (`sanitize_untrusted_excerpt`), and optionally runs `_llm_rerank_candidates()`.
   - Employees' private uploads are never leaked to other users or added to shared knowledge.

---

### 1.7 Scoped Specialist Agents & Simulated Approval Gates

Defined in [`backend/app/agents/specialists.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/agents/specialists.py) and [`backend/app/tools/`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tools/):
- **Strict Tool Scoping (`registry.py`):** Each domain (`network`, `hardware`, `software`, `identity_access`) has an explicit allowlist separating `READ_ONLY` checks from `STATE_CHANGING` actions.
- **No-Fabrication / No-Device-Access Rule:** Because simulated telemetry only covers seeded demo hostnames (`SIMULATED_DEVICE_TELEMETRY`) and printers (`SIMULATED_PRINTER_QUEUE`), passing an unknown real device ID (e.g., `laptop-09`) returns `status="inconclusive"` with `_device_access_unavailable_finding()`, automatically setting `needs_escalation=True` so a human IT engineer handles real device inspection.
- **Human-in-the-Loop Approval Gate (`backend/app/security/approvals.py`):**
  - When a specialist finds a fixable issue in a known simulated device/account (e.g., `reconnect_vpn_profile`, `reset_printer_spooler`, `clear_application_cache`, `restart_application_service`, `request_access_entitlement_sync`), `approval_gate` stores a `pending` approval document rather than mutating anything automatically.
  - The user sees an interactive **Approval Required** card in `SupportChatView` and clicks **Approve** or **Reject** (`POST /api/approvals/{approval_id}/decide`), verified for ownership and audit-logged (`execute_approved_action`).

---

### 1.8 Ticket Lifecycle, SLA Escalation & Staff AI Assist

Managed in [`backend/app/tickets/`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tickets/) and [`backend/app/api/tickets.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/api/tickets.py):
- **Deduplication (`create_or_update_ticket_for_issue`):** Prevents ticket spam by appending notes to an existing active (`Open`, `In Progress`, `Waiting for User`) ticket for the same requester and category unless `force_new=True`.
- **State Machine & RBAC (`service.py`):** Enforces `VALID_TRANSITIONS` across `Open`, `In Progress`, `Waiting for User`, `Escalated`, `Resolved`, and `Closed`. Employees can view only their own tickets and confirm closure or add comments; support engineers can update tickets in their assigned queues (`assigned_queues`); admins/super-admins manage all tickets and reassignments.
- **SLA Tracking (`sla.py`):** Computes deadlines from `SLA_P1_HOURS` (1h), `SLA_P2_HOURS` (4h), `SLA_P3_HOURS` (24h), and `SLA_P4_HOURS` (72h). Overdue active tickets trigger escalation, `is_overdue=True`, audit logs, in-app notifications, and optional SMTP emails (`notifications.py`).
- **Staff AI Assist (`ai_assist.py`):** Support engineers and admins can request `POST /api/tickets/{ticket_id}/ai-assist`, which summarizes the ticket and conversation context and produces an **editable** reply draft—never sent automatically.

---

### 1.9 Feedback, Knowledge Gaps & Admin Governance

- **Feedback & Knowledge Gaps (`backend/app/services/feedback_and_gaps.py`):** Users rate assistant messages (`up`/`down`) via `POST /api/conversations/{id}/messages/{message_id}/feedback`. Negative ratings and low/no-evidence turns insert redacted `knowledge_gaps` grouped by `group_key`.
- **Admin Governance (`backend/app/api/admin.py` & `AdminView.tsx`):**
  - Upload, view, edit, and delete `shared` knowledge documents (`POST/GET/PUT/DELETE /api/knowledge/shared`).
  - Issue one-time `EMP`/`SUP` IDs (and `ADM` for `super_admin`), reissue IDs, or backfill missing legacy IDs.
  - Update user roles (with super-admin protection preventing admins from modifying other admins or super admins).
  - Review immutable audit logs (`GET /api/admin/audit-events`), real ticket SLA analytics (`GET /api/admin/analytics`), system health (`GET /api/admin/system-status`), and grouped knowledge gaps (with one-click prefill into KB doc creation).

---

## Part 2: Folder-by-Folder & File-by-File Reference

---

### Root Directory

| File | Detailed Purpose |
|---|---|
| [`.env`](file:///c:/Users/Yash/Downloads/Nexaura/.env) | Local runtime environment variable overrides (database URI, JWT secret, LLM keys, startup super-admin credentials). Excluded from Git via `.gitignore`; **never share or commit**. |
| [`.env.example`](file:///c:/Users/Yash/Downloads/Nexaura/.env.example) | Safe template documenting every environment variable consumed by `backend/app/core/config.py`, including `APP_ENV`, `CORS_ORIGINS`, `MONGODB_URI`, `JWT_SECRET_KEY`, `LLM_PROVIDER`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODELS`, `EMBEDDING_PROVIDER`, `SLA_*`, `SMTP_*`, and `SUPER_ADMIN_*`. |
| [`.gitignore`](file:///c:/Users/Yash/Downloads/Nexaura/.gitignore) | Excludes Python caches/venvs, `frontend/node_modules/`, `frontend/dist/`, `.env` files, `backend/data/` vector/upload folders, SQLite files, and `.log` outputs from version control. |
| [`DEPLOYMENT.md`](file:///c:/Users/Yash/Downloads/Nexaura/DEPLOYMENT.md) | Step-by-step deployment guide for hosting the backend on Render (`render.yaml`), frontend on Vercel (`frontend/vercel.json`), MongoDB Atlas database, production secrets checklist, and smoke verification steps. |
| [`README.md`](file:///c:/Users/Yash/Downloads/Nexaura/README.md) | Project overview, capability highlights, local quick-start instructions for backend (`uvicorn`) and frontend (`npm run dev`), evaluation script command, and test suite usage. |
| [`render.yaml`](file:///c:/Users/Yash/Downloads/Nexaura/render.yaml) | Infrastructure-as-code Blueprint for Render Web Service deployment (`backend` rootDir, Python runtime, `pip install -r requirements.txt`, `uvicorn app.main:app`, `/api/health` healthcheck, and production env variable declarations). |
| [`ARCHITECTURE_AND_FILE_GUIDE.md`](file:///c:/Users/Yash/Downloads/Nexaura/ARCHITECTURE_AND_FILE_GUIDE.md) | This reference document describing end-to-end application workflows and per-folder/per-file responsibilities. |

---

### `backend/`

| File | Detailed Purpose |
|---|---|
| [`backend/requirements.txt`](file:///c:/Users/Yash/Downloads/Nexaura/backend/requirements.txt) | Pinned Python dependency manifest: FastAPI (`0.115.12`), Uvicorn, Pydantic/pydantic-settings, PyMongo `[srv]`, certifi, bcrypt, PyJWT, httpx, LangGraph (`0.3.29`), langchain-core, ChromaDB (`1.5.9`), PyMuPDF, python-docx, pytest, pytest-asyncio, and ruff. |

---

### `backend/app/`

| File | Detailed Purpose |
|---|---|
| [`backend/app/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/__init__.py) | Marks `app` as a Python package. |
| [`backend/app/main.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/main.py) | FastAPI application factory (`create_app`), ASGI entrypoint (`app`), CORS middleware, exception handler registration, router mounting (`/api/auth`, `/api/conversations`, `/api/knowledge`, `/api/approvals`, `/api/tickets`, `/api/notifications`, `/api/admin`), `/api/health` readiness endpoint, and `lifespan` startup/shutdown hook running DB indexing, super-admin bootstrap, demo seeding/rotation, KB seeding, Chroma reconciliation, and SLA overdue checks. |

---

### `backend/app/core/`

Foundational configuration, persistence connections, structured logging with secret/PII redaction, and error contracts.

| File | Detailed Purpose |
|---|---|
| [`backend/app/core/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/core/__init__.py) | Package initializer for `app.core`. |
| [`backend/app/core/config.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/core/config.py) | Defines `Settings(BaseSettings)` loaded from `.env`, cached `get_settings()`, helpers (`cors_origin_list`, `gemini_fallback_model_list`, `demo_hints_enabled`, `should_seed_demo_users`, `resolved_upload_path`, `resolved_chroma_path`), `resolve_llm_config()`, `resolve_embedding_config()`, and strict `validate_production_settings()` checks. |
| [`backend/app/core/database.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/core/database.py) | Singleton `MongoClient` connection manager supporting local MongoDB and Atlas SRV TLS (`certifi`), test database overrides (`set_database_override`), `check_mongo_health()`, and `ensure_indexes()` across all 11 collections. |
| [`backend/app/core/errors.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/core/errors.py) | Defines `ErrorResponse`, `AppError` domain exception, and `register_exception_handlers()` converting `AppError`, FastAPI `HTTPException`, `RequestValidationError` (422), `PyMongoError` (503), and unexpected errors (500) into consistent JSON envelopes without leaking stack traces. |
| [`backend/app/core/logging.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/core/logging.py) | Configures structured JSON logging (`StructuredJsonFormatter`, `configure_logging`, `get_logger`) and regex + Luhn redaction (`redact_text`, `redact_dict`) scrubbing passwords, OTPs, MFA codes, Bearer/JWT tokens, Google API keys, Mongo URI credentials, SSNs, and payment card numbers. |

---

### `backend/app/models/`

| File | Detailed Purpose |
|---|---|
| [`backend/app/models/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/models/__init__.py) | Package initializer for `app.models`. |
| [`backend/app/models/schemas.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/models/schemas.py) | All Pydantic domain enums (`Role`, `IssueCategory`, `IntentType`, `Priority`, `TicketStatus`, `ToolClassification`, `ApprovalStatus`, `DocumentScope`) and request/response models for auth, ID numbers, conversations, RAG sources, diagnostics, approvals, tickets, notifications, knowledge gaps, admin analytics, and health checks. |

---

### `backend/app/auth/`

Authentication, password hashing, ID number lifecycle, and startup/demo account seeding.

| File | Detailed Purpose |
|---|---|
| [`backend/app/auth/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/auth/__init__.py) | Package initializer for `app.auth`. |
| [`backend/app/auth/id_numbers.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/auth/id_numbers.py) | Implements role-prefixed ID validation (`SA-`, `ADM-`, `SUP-`, `EMP-` + 6 digits), SHA-256 hashing (`hash_id_number`), masked display hints (`make_id_hint`), unique ID generation, admin/super-admin issuance (`issue_id_number`), reissuance (`reissue_user_id_number`), backfill (`backfill_missing_id_numbers`), and login verification (`validate_id_for_login`). |
| [`backend/app/auth/security.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/auth/security.py) | Email/password policy validators (`is_valid_email`, `is_valid_password`), bcrypt password hashing/verification, HS256 JWT creation/decoding (`PyJWT`), Bearer token extraction, and FastAPI dependencies `get_current_user` and `require_roles`. |
| [`backend/app/auth/seed.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/auth/seed.py) | Handles startup `super_admin` provisioning from env vars (`ensure_startup_super_admin`), production rotation of unconfigured demo accounts (`rotate_unconfigured_demo_accounts_in_production`), and development demo user seeding (`seed_demo_users`, `DEMO_USER_IDS`). |

---

### `backend/app/api/`

HTTP REST router layer enforcing schema validation, rate limits, ownership, and RBAC before calling domain services.

| File | Detailed Purpose |
|---|---|
| [`backend/app/api/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/api/__init__.py) | Package initializer for `app.api`. |
| [`backend/app/api/admin.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/api/admin.py) | Admin-only endpoints (`/api/admin`): list users, update roles (with `super_admin` escalation protection), list/issue/reissue/backfill ID numbers, query audit events, inspect system status (`mongo`, `chroma`, `llm_provider`, `embedding_provider`), inspect grouped knowledge gaps, and compute ticket/SLA analytics. |
| [`backend/app/api/approvals.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/api/approvals.py) | Endpoints under `/api/approvals`: `GET /{approval_id}` to inspect a pending action proposal and `POST /{approval_id}/decide` for the conversation owner to approve or reject proposed simulated tool execution. |
| [`backend/app/api/auth.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/api/auth.py) | Auth routes under `/api/auth`: `POST /signup` (direct unused `EMP-######` self-signup or admin-issued ID signup), `POST /login` (email + password + ID number), `GET /me`, and non-production `/demo-accounts` & `/demo-accounts/reveal` helpers. |
| [`backend/app/api/conversations.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/api/conversations.py) | Routes under `/api/conversations`: list/search user conversations, create, fetch detail, delete (removing MongoDB doc, private files, GridFS objects, and ChromaDB chunks), send message (invoking LangGraph), upload private docs/screenshots, submit message feedback, list private uploads, and confirm resolution. |
| [`backend/app/api/documents.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/api/documents.py) | Routes under `/api`: admin-only shared knowledge management (`/knowledge/shared` list/upload/read-content/update/delete, `/knowledge/search` debugging) and authenticated/scoped file download (`GET /documents/{document_id}/download` with GridFS fallback). |
| [`backend/app/api/notifications.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/api/notifications.py) | Routes under `/api/notifications`: list recent user notifications, get unread count, mark single notification read, and mark all notifications read. |
| [`backend/app/api/tickets.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/api/tickets.py) | Routes under `/api/tickets`: list tickets (role-filtered), create/deduplicate ticket, list eligible staff assignees, get ticket detail, update status/assignee/notes, and generate staff-only editable `POST /{ticket_id}/ai-assist` drafts. |

---

### `backend/app/agents/`

LLM provider abstraction and domain specialist logic.

| File | Detailed Purpose |
|---|---|
| [`backend/app/agents/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/agents/__init__.py) | Package initializer for `app.agents`. |
| [`backend/app/agents/llm.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/agents/llm.py) | `LLMAdapter` unifying Gemini REST `generateContent` and OpenAI-compatible chat completions behind a clean interface, plus rate-limit/429 cooldown tracking (`_MODEL_COOLDOWN_UNTIL`), ordered fallback across `GEMINI_FALLBACK_MODELS`, `safe_json_extract()`, `clean_human_prose()`, and test hook `set_force_llm_failure()`. |
| [`backend/app/agents/specialists.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/agents/specialists.py) | Implements `SpecialistFinding` and the four scoped specialist agents (`NetworkSpecialistAgent`, `HardwareSpecialistAgent`, `SoftwareSpecialistAgent`, `IdentitySpecialistAgent` in `SPECIALIST_MAP`). Runs read-only domain tools, rejects cross-user employee IAM lookups, detects physical/emergency hardware faults, handles unknown devices via `_device_access_unavailable_finding()`, and proposes explicit-approval actions where safe. |

---

### `backend/app/orchestration/`

| File | Detailed Purpose |
|---|---|
| [`backend/app/orchestration/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/orchestration/__init__.py) | Package initializer for `app.orchestration`. |
| [`backend/app/orchestration/graph.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/orchestration/graph.py) | Core **LangGraph `StateGraph`** workflow (`CopilotState`, `build_copilot_graph`, `run_copilot_turn`). Implements regex + LLM intent triage (`triage`), greeting/smalltalk/off-topic/security refusal handling (`non_issue_respond`), hybrid RAG (`retrieve`), specialist routing, clarification (`clarify`), KB question answering (`knowledge_responder`), approval gate creation (`approval_gate`), ticket creation/escalation (`escalate`), and output guardrail sanitization (`respond`). |

---

### `backend/app/rag/`

Hybrid ingestion, chunking, embeddings, OCR, and scoped retrieval pipeline.

| File | Detailed Purpose |
|---|---|
| [`backend/app/rag/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/rag/__init__.py) | Package initializer for `app.rag`. |
| [`backend/app/rag/bm25.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/rag/bm25.py) | Pure-Python BM25 lexical search (`tokenize_keywords`, `bm25_search`) and Reciprocal Rank Fusion (`reciprocal_rank_fusion`) combining dense vector ranks with sparse keyword ranks. |
| [`backend/app/rag/embeddings.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/rag/embeddings.py) | ChromaDB-compatible `NexauraEmbeddingFunction` calling Gemini `embedContent`/`batchEmbedContents` with deterministic normalized hashing fallback when `EMBEDDING_PROVIDER=local` or offline, plus dimension-aware collection naming (`get_embedding_collection_name`). |
| [`backend/app/rag/parser.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/rag/parser.py) | Upload security validation (`sanitize_filename`, `validate_upload`, extension & byte size limits) and document chunk extraction (`ExtractedChunk`, `extract_and_chunk`) across `.pdf` (PyMuPDF), `.docx` (`python-docx`), `.txt`, and `.md` with heading/page tracking and overlap. |
| [`backend/app/rag/store.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/rag/store.py) | End-to-end ChromaDB + MongoDB + GridFS RAG manager: document/screenshot ingestion, shared KB updates/deletes, scoped access filtering (`_build_access_filter`, `_is_authorized_meta`), hybrid retrieval (`retrieve_relevant_passages`, `retrieve_relevant_chunks`), LLM reranking, sample KB seeding (`seed_sample_knowledge_base`), and cold-start Chroma reconciliation (`reconcile_chroma_from_storage`). |
| [`backend/app/rag/vision.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/rag/vision.py) | Multimodal screenshot analysis (`extract_error_text_from_screenshot`) calling Gemini vision models to transcribe error dialogs, UI symptoms, and suggested domains from PNG/JPEG uploads (with safe local fallback). |

---

### `backend/app/security/`

| File | Detailed Purpose |
|---|---|
| [`backend/app/security/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/security/__init__.py) | Package initializer for `app.security`. |
| [`backend/app/security/approvals.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/security/approvals.py) | Human-in-the-loop approval service (`create_approval_request`, `get_approval_for_user`, `decide_approval`) persisting `ApprovalRequest` records, verifying owner permissions, executing approved `STATE_CHANGING` simulated actions, updating conversation history/audit logs, and notifying on failure/rejection. |
| [`backend/app/security/guardrails.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/security/guardrails.py) | Runtime safety controls: in-memory 60-second sliding-window `check_rate_limit()`, `detect_prompt_injection()`, `sanitize_and_detect_secrets()`, and `validate_and_sanitize_output()` (blocking destructive commands, AV bypass advice, prompt leaks, and cross-user email disclosure to employees). |

---

### `backend/app/services/`

| File | Detailed Purpose |
|---|---|
| [`backend/app/services/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/services/__init__.py) | Package initializer for `app.services`. |
| [`backend/app/services/audit.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/services/audit.py) | Writes redacted, timestamped immutable audit events (`record_audit_event`) into `audit_events` for auth, RBAC, RAG access denials, approvals, tickets, and admin mutations, plus `list_audit_events()`. |
| [`backend/app/services/feedback_and_gaps.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/services/feedback_and_gaps.py) | Handles message ratings (`submit_message_feedback`), redacted knowledge gap logging (`record_knowledge_gap`), grouped gap aggregation (`list_grouped_knowledge_gaps`), and ticket/SLA analytics (`compute_admin_analytics`). |
| [`backend/app/services/notifications.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/services/notifications.py) | In-app notification persistence (`create_notification`, `notify_roles`, `list_notifications_for_user`, `get_unread_count`, `mark_notification_read`, `mark_all_notifications_read`) and optional SMTP email delivery (`send_email_notification`) when `SMTP_HOST` is configured. |

---

### `backend/app/tickets/`

| File | Detailed Purpose |
|---|---|
| [`backend/app/tickets/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tickets/__init__.py) | Package initializer for `app.tickets`. |
| [`backend/app/tickets/ai_assist.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tickets/ai_assist.py) | Staff-facing `generate_ticket_ai_assist()` combining ticket metadata, linked conversation history, and shared RAG citations via `LLMAdapter` to create an editable summary + draft reply (with deterministic fallback). |
| [`backend/app/tickets/service.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tickets/service.py) | Ticket CRUD and lifecycle governance: `create_or_update_ticket_for_issue()` (ID generation `IT-YYYY-NNNN`, queue mapping, duplicate merging), `list_tickets_for_user()`, `get_ticket_by_id()`, and `update_ticket()` enforcing `VALID_TRANSITIONS` and role permissions. |
| [`backend/app/tickets/sla.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tickets/sla.py) | SLA deadline calculation (`compute_sla_due_at`, `SLA_HOURS_BY_PRIORITY`) and `check_and_escalate_overdue_tickets()` scanning active tickets, flagging breaches, auto-escalating priority/status notifications, and firing audit events. |

---

### `backend/app/tools/`

Strict registry and safe **simulated** IT diagnostic/action tools.

| File | Detailed Purpose |
|---|---|
| [`backend/app/tools/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tools/__init__.py) | Package initializer for `app.tools`. |
| [`backend/app/tools/base.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tools/base.py) | Shared `SimulatedToolDefinition` contract and synthetic demo inventories (`SIMULATED_DEVICE_TELEMETRY`, `SIMULATED_PRINTER_QUEUE`, `SIMULATED_APPROVED_SOFTWARE`, `SIMULATED_ENTITLEMENTS`) plus `is_known_simulated_device()` and `is_known_simulated_printer()` guards preventing fabricated checks on unknown real assets. |
| [`backend/app/tools/hardware.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tools/hardware.py) | Hardware & printer simulated tools: read-only `check_device_health`, `check_battery_power_status`, `check_printer_queue_status` (returning `inconclusive` for unknown devices/printers), and state-changing `reset_printer_spooler`. |
| [`backend/app/tools/identity.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tools/identity.py) | Identity & Access simulated tools: read-only `lookup_account_status`, `check_mfa_enrollment_status`, `check_resource_entitlement`, and state-changing `request_access_entitlement_sync`. |
| [`backend/app/tools/network.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tools/network.py) | Network simulated tools: read-only `check_vpn_gateway_status`, `check_dns_resolution`, `check_wifi_profile_health`, and state-changing `reconnect_vpn_profile`. |
| [`backend/app/tools/registry.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tools/registry.py) | Central tool governance registry mapping each domain to permitted `READ_ONLY` and `STATE_CHANGING` tools, enforcing `execute_readonly_tool()` and `execute_approved_action()` boundaries (rejecting unapproved or cross-domain calls). |
| [`backend/app/tools/software.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/app/tools/software.py) | Software simulated tools: read-only `check_software_catalogue_approval`, `check_application_status`, `check_application_logs`, and state-changing `clear_application_cache`, `restart_application_service`. |

---

### `backend/scripts/`

| File | Detailed Purpose |
|---|---|
| [`backend/scripts/run_eval.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/scripts/run_eval.py) | Automated end-to-end evaluation harness running golden scenarios through the isolated test stack (`conftest` Mongo/Chroma isolation) to measure classification accuracy, P1 emergency escalation, security refusal, grounding/citations, approval gating, and greeting handling. |

---

### `backend/tests/`

Pytest integration and unit test suite covering security, RBAC, persistence, RAG isolation, tools, and orchestration.

| File | Detailed Purpose |
|---|---|
| [`backend/tests/__init__.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/tests/__init__.py) | Package initializer for `tests`. |
| [`backend/tests/conftest.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/tests/conftest.py) | Session/per-test fixtures providing isolated MongoDB test databases, temporary ChromaDB & upload folders, seeded KB/users, JWT header fixtures (`employee_alex_headers`, `employee_maya_headers`, `engineer_headers`, `admin_headers`, `super_admin_headers`), and rate-limit resets. |
| [`backend/tests/test_auth_rbac.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/tests/test_auth_rbac.py) | Verifies direct employee `EMP-######` self-signup, admin-issued `SUP`/`ADM` signup, single-use IDs, `"This is not your ID number."` login error, startup `super_admin` bootstrap/conflict handling, role update restrictions, and cross-role access blocks. |
| [`backend/tests/test_deployment_and_persistence.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/tests/test_deployment_and_persistence.py) | Tests `validate_production_settings()`, demo account hiding/rotation in production, GridFS document storage, deleted-seed tombstone tracking, and ChromaDB index reconciliation after empty vector store restart. |
| [`backend/tests/test_guardrails.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/tests/test_guardrails.py) | Validates secret/PII redaction (`redact_text`, Luhn card checks), prompt-injection detection, unsafe command blocking, cross-user email redaction in outputs, and sliding-window rate limits (429). |
| [`backend/tests/test_health.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/tests/test_health.py) | Smoke test verifying `GET /api/health` contract (`status`, `service`, `mongodb`, `llm_mode`, `timestamp`). |
| [`backend/tests/test_orchestration_and_eval.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/tests/test_orchestration_and_eval.py) | Tests casual greetings/smalltalk, Gemini fallback chain & cooldown failover (`429` handling), P1 hardware fire emergency escalation, short follow-up urgency/category preservation, no-device-access inconclusive escalation (`laptop-09`), security escalation, and `run_eval` scenarios. |
| [`backend/tests/test_phase6_and_acceptance.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/tests/test_phase6_and_acceptance.py) | Verifies end-to-end acceptance workflows: ticket lifecycle transitions, SLA breach escalation, staff AI assist drafts, thumbs-up/down feedback, grouped knowledge gaps, notifications, and admin analytics. |
| [`backend/tests/test_rag_and_uploads.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/tests/test_rag_and_uploads.py) | Tests shared KB seeding, admin upload/update/delete re-indexing, employee PDF/DOCX/TXT/PNG upload & screenshot vision handling, private conversation isolation, and 403 enforcement against cross-user downloads. |
| [`backend/tests/test_tools_and_scope.py`](file:///c:/Users/Yash/Downloads/Nexaura/backend/tests/test_tools_and_scope.py) | Verifies per-domain tool scoping, read-only vs state-changing split, explicit approval gate workflow (`Approve`/`Reject`), and employee cross-user IAM lookup blocking. |

---

### `frontend/`

Single-page React 19 + TypeScript + Vite 6 client application.

| File | Detailed Purpose |
|---|---|
| [`frontend/.env.example`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/.env.example) | Documents `VITE_API_BASE_URL` for pointing Vercel/production builds at the deployed Render backend (left empty locally so Vite proxies `/api`). |
| [`frontend/index.html`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/index.html) | HTML document shell loading Google Fonts (`Plus Jakarta Sans`, `JetBrains Mono`) and mounting `#root` via `/src/main.tsx`. |
| [`frontend/package.json`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/package.json) | Declares scripts (`dev`, `build`, `test`) and dependencies (`react`, `react-dom`, `vite`, `@vitejs/plugin-react`, `vitest`, `@testing-library/react`, `jsdom`, `typescript`). |
| [`frontend/package-lock.json`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/package-lock.json) | Deterministic npm lockfile pinning exact frontend dependency versions. |
| [`frontend/tsconfig.json`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/tsconfig.json) | Strict TypeScript compiler configuration targeting `ES2022` with `react-jsx` and `noEmit`. |
| [`frontend/tsconfig.tsbuildinfo`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/tsconfig.tsbuildinfo) | Incremental TypeScript build cache file generated by `tsc`. |
| [`frontend/vercel.json`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/vercel.json) | Vercel SPA rewrite rule routing all client paths (`/(.*)`) to `/index.html`. |
| [`frontend/vite.config.ts`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/vite.config.ts) | Vite dev server config (port `5173`, `/api` reverse proxy to `http://127.0.0.1:8000`) and Vitest `jsdom` test setup. |

---

### `frontend/public/`

| File | Detailed Purpose |
|---|---|
| [`frontend/public/auth-bg.jpg`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/public/auth-bg.jpg) | Alternate high-resolution atmospheric sky/cloud background asset for the auth experience. |
| [`frontend/public/auth-bg2.png`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/public/auth-bg2.png) | Active full-bleed background artwork referenced by `.auth-shell` in `app.css` behind the frosted-glass sign-in/sign-up card. |

---

### `frontend/src/`

| File | Detailed Purpose |
|---|---|
| [`frontend/src/App.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/App.tsx) | Root workspace shell managing auth session restoration, navigation state (`chat`, `my_tickets`, `ticket_queue`, `knowledge`, `governance`), date-grouped conversation sidebar, notifications popover, cursor-reactive `AmbientBubbles`, and view routing. |
| [`frontend/src/App.test.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/App.test.tsx) | Vitest + Testing Library component tests verifying login/signup form behavior, authenticated navigation tabs, chat attachments/messages, and admin interactions with mocked `fetch`. |
| [`frontend/src/main.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/main.tsx) | React DOM entrypoint importing `styles/app.css` and mounting `<App />` in `<StrictMode>`. |
| [`frontend/src/vite-env.d.ts`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/vite-env.d.ts) | TypeScript ambient declarations for `ImportMetaEnv` (`VITE_API_BASE_URL`, `VITE_ENABLE_DEMO_HINTS`). |

---

### `frontend/src/components/`

| File | Detailed Purpose |
|---|---|
| [`frontend/src/components/AmbientBubbles.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/components/AmbientBubbles.tsx) | Renders subtle multi-layered pastel ambient orbs in the workspace background that parallax gently toward pointer coordinates (`cursor.x`, `cursor.y`). |
| [`frontend/src/components/AssistantMascot.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/components/AssistantMascot.tsx) | Custom inline SVG illustration of the NEXAURA glossy visor robot assistant mascot with cyan eyes, speech tail, and `+` badge. |
| [`frontend/src/components/Icons.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/components/Icons.tsx) | Self-contained SVG icon library (`BrandMark`, `IconPlus`, `IconChat`, `IconTicket`, `IconDocument`, `IconShield`, `IconPaperclip`, `IconSend`, `IconPanel`, `IconLogout`, `IconSearch`, `IconTrash`, `IconBell`, etc.). |

---

### `frontend/src/features/auth/`

| File | Detailed Purpose |
|---|---|
| [`frontend/src/features/auth/LoginView.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/features/auth/LoginView.tsx) | Frosted-glass Sign In / Create Account experience requiring Full Name (signup), Work Email, Password (with live 5-rule strength pills), and ID Number (`EMP-`/`SUP-`/`ADM-`/`SA-######`), plus optional non-production demo account autofill. |

---

### `frontend/src/features/chat/`

| File | Detailed Purpose |
|---|---|
| [`frontend/src/features/chat/SupportChatView.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/features/chat/SupportChatView.tsx) | Primary conversational IT workspace: hero welcome prompt chips, message stream with specialist & priority pills, inline approval cards (`Approve` / `Reject`), collapsible evidence citations (`Retrieved Evidence`), collapsible `Simulated Diagnostic Output`, thumbs-up/down feedback + optional comments, resolution confirmation bar, composer with multi-format attachment upload (PDF/DOCX/TXT/MD/PNG/JPG), and right-hand Context & Details drawer. |

---

### `frontend/src/features/tickets/`

| File | Detailed Purpose |
|---|---|
| [`frontend/src/features/tickets/TicketsView.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/features/tickets/TicketsView.tsx) | Dual-mode ticket workspace (`mode="my"` for employee's own tickets, `mode="queue"` for staff queue) with status/priority/category filters, SLA badges (`SLA Breached` vs `SLA Due`), manual ticket creation modal, staff status/assignee/note editor, and AI Assist panel generating editable summary & draft replies. |

---

### `frontend/src/features/admin/`

| File | Detailed Purpose |
|---|---|
| [`frontend/src/features/admin/AdminView.tsx`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/features/admin/AdminView.tsx) | Role-gated Admin & Super Admin console split into `knowledge` (Shared Knowledge Base upload, inline Markdown editor, delete, and search tester) and `governance` (User Role management, ID Number issuance/reissuance/backfill, Audit Event stream, System Status telemetry, Analytics summary cards, and Grouped Knowledge Gaps with "Create KB Doc" shortcut). |

---

### `frontend/src/services/`

| File | Detailed Purpose |
|---|---|
| [`frontend/src/services/api.ts`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/services/api.ts) | Typed HTTP client (`request<T>`) handling JWT bearer injection (`localStorage` token storage), `buildApiUrl()` normalization for `VITE_API_BASE_URL`, `ApiRequestError` parsing, and methods for auth, conversations, uploads, feedback, knowledge base, approvals, tickets, notifications, and admin endpoints. |
| [`frontend/src/services/api.test.ts`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/services/api.test.ts) | Unit tests verifying `buildApiUrl()` behavior with empty, domain-root, and `/api`-suffixed `VITE_API_BASE_URL` values. |

---

### `frontend/src/styles/`

| File | Detailed Purpose |
|---|---|
| [`frontend/src/styles/tokens.css`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/styles/tokens.css) | CSS custom properties defining the light canvas, frosted glass surfaces, navy/blue/cyan brand accents, semantic priority/status colors, borders, radii, shadows, and typography stacks. |
| [`frontend/src/styles/app.css`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/styles/app.css) | Complete stylesheet covering `.auth-shell`, `.workspace-shell`, sidebar navigation, ambient bubbles, chat stream & specialist cards, collapsible diagnostics, context drawer, ticket tables/split panes, and admin governance panels. |

---

### `frontend/src/types/`

| File | Detailed Purpose |
|---|---|
| [`frontend/src/types/api.ts`](file:///c:/Users/Yash/Downloads/Nexaura/frontend/src/types/api.ts) | Frontend TypeScript interfaces mirroring backend Pydantic schemas (`Role`, `IssueCategory`, `Priority`, `TicketStatus`, `UserPublic`, `TokenResponse`, `IdNumberSummary`, `ConversationDetail`, `ConversationMessage`, `SourceReference`, `DiagnosticResult`, `TicketModel`, `TicketAIAssistResponse`, `NotificationModel`, `KnowledgeGapEntry`, `AdminAnalytics`, `SystemStatusResponse`). |

---

### `Enterprise_IT_Copilot_Documentation/`

Planning specifications, architectural rules, design references, and historical build log.

| File | Detailed Purpose |
|---|---|
| [`Enterprise_IT_Copilot_Documentation/README.md`](file:///c:/Users/Yash/Downloads/Nexaura/Enterprise_IT_Copilot_Documentation/README.md) | Documentation directory index and recommended reading order. |
| [`Enterprise_IT_Copilot_Documentation/PROJECT_PROMPT.md`](file:///c:/Users/Yash/Downloads/Nexaura/Enterprise_IT_Copilot_Documentation/PROJECT_PROMPT.md) | Master build brief defining the multi-agent IT Support Copilot scope and workflow requirements. |
| [`Enterprise_IT_Copilot_Documentation/PRD.md`](file:///c:/Users/Yash/Downloads/Nexaura/Enterprise_IT_Copilot_Documentation/PRD.md) | Product Requirements Document covering user personas, functional/non-functional requirements, guardrails, and acceptance criteria. |
| [`Enterprise_IT_Copilot_Documentation/TECH_STACK.md`](file:///c:/Users/Yash/Downloads/Nexaura/Enterprise_IT_Copilot_Documentation/TECH_STACK.md) | Technology stack decisions and architectural boundaries across React, FastAPI, LangGraph, ChromaDB, and MongoDB. |
| [`Enterprise_IT_Copilot_Documentation/APP_FLOW.md`](file:///c:/Users/Yash/Downloads/Nexaura/Enterprise_IT_Copilot_Documentation/APP_FLOW.md) | Functional user journeys for employees, support engineers, and admins across chat, RAG, approvals, and tickets. |
| [`Enterprise_IT_Copilot_Documentation/UI_UX.md`](file:///c:/Users/Yash/Downloads/Nexaura/Enterprise_IT_Copilot_Documentation/UI_UX.md) | Visual design direction blending calm light enterprise workspace minimalism with airy pastels and the custom assistant mascot. |
| [`Enterprise_IT_Copilot_Documentation/IMPLEMENTATION_PLAN.md`](file:///c:/Users/Yash/Downloads/Nexaura/Enterprise_IT_Copilot_Documentation/IMPLEMENTATION_PLAN.md) | Phased milestone plan (Phases 0–10) with exit criteria. |
| [`Enterprise_IT_Copilot_Documentation/AGENT_RULES.md`](file:///c:/Users/Yash/Downloads/Nexaura/Enterprise_IT_Copilot_Documentation/AGENT_RULES.md) | Mandatory engineering constraints (bounded graph execution, scoped tools, deterministic services, security rules). |
| [`Enterprise_IT_Copilot_Documentation/CHANGELOG.md`](file:///c:/Users/Yash/Downloads/Nexaura/Enterprise_IT_Copilot_Documentation/CHANGELOG.md) | Chronological log recording implemented phases, feature additions, test counts, and post-launch refinements. |

---

### `Enterprise_IT_Copilot_Documentation/sample_knowledge_base/`

Contains [`README.md`](file:///c:/Users/Yash/Downloads/Nexaura/Enterprise_IT_Copilot_Documentation/sample_knowledge_base/README.md) plus **53 synthetic Markdown runbooks and policies** automatically seeded into the shared RAG knowledge base on startup:

- **Network (8 files):** `Corporate_Proxy_and_PAC_Configuration.md`, `DNS_Resolution_and_Internal_Domains.md`, `Firewall_Blocks_and_Port_Allowlists.md`, `Office_Network_Outage_Response.md`, `Remote_Work_Home_Network_Setup.md`, `Slow_Network_and_Packet_Loss_Runbook.md`, `VPN_Troubleshooting_Runbook.md`, `WiFi_Connection_and_Authentication_Guide.md`
- **Hardware (11 files):** `Audio_Headset_and_Speaker_Issues.md`, `Battery_Drain_and_Charger_Issues.md`, `Blue_Screen_BSOD_and_Kernel_Panic_Guide.md`, `Device_and_Peripheral_Guide.md`, `Enterprise_Printer_and_Spooler_Guide.md`, `External_Display_and_Docking_Station_Guide.md`, `Keyboard_and_Touchpad_Troubleshooting.md`, `Laptop_Not_Starting_and_Boot_Failure.md`, `Laptop_Overheating_and_Fan_Noise.md`, `Slow_Laptop_Performance_and_Memory.md`, `USB_Devices_and_Port_Recognition.md`
- **Software (10 files):** `Application_Crashes_and_Cache_Corruption.md`, `Camera_and_Microphone_Permissions_Guide.md`, `Cloud_Drive_OneDrive_Sync_Troubleshooting.md`, `Enterprise_Browsers_Chrome_and_Edge_Guide.md`, `Microsoft_Teams_Meetings_and_Login.md`, `OS_and_Application_Updates_Policy.md`, `Outlook_Email_and_Calendar_Troubleshooting.md`, `Slack_Workspace_and_Notifications.md`, `Software_Installation_Policy.md`, `VS_Code_Extensions_and_Remote_Dev.md`
- **Identity & Access (7 files):** `Access_Requests_and_Entitlement_Approval.md`, `Employee_Offboarding_and_Access_Revocation.md`, `Enterprise_Portal_Access_Troubleshooting.md`, `Locked_Account_Recovery_Runbook.md`, `MFA_Enrollment_and_Authenticator_Guide.md`, `Password_Reset_and_Self_Service_Policy.md`, `Single_Sign_On_SSO_Login_Errors.md`
- **Security (10 files):** `Acceptable_Use_of_IT_Resources_Policy.md`, `Compromised_or_Hacked_Device_Runbook.md`, `Data_Leak_and_Accidental_Sharing_Response.md`, `Lost_or_Stolen_Device_Procedure.md`, `Malware_and_Suspicious_Software_Response.md`, `Phishing_Email_and_Credential_Exposure.md`, `Ransomware_Emergency_Containment_Playbook.md`, `Security_Incident_Reporting_Standard.md`, `Suspicious_Sign_In_and_Account_Takeover.md`, `USB_and_Removable_Media_Safety_Policy.md`
- **IT Service Desk / General (7 files):** `Escalation_Matrix_and_Support_Queues.md`, `Incident_Priority_Matrix_P1_to_P4.md`, `IT_Support_Quick_Guide.md`, `New_Hire_IT_Onboarding_Checklist.md`, `NEXAURA_Supported_Scope_and_FAQ.md`, `SLA_Response_and_Resolution_Targets.md`, `Ticket_Lifecycle_and_Status_Definitions.md`

---

### Runtime & Build Directories (Git-Ignored)

These directories exist locally during development/builds and are ignored by `.gitignore`:
- `backend/.venv/` — Local Python virtual environment.
- `backend/data/chroma_db/` — Persistent local ChromaDB SQLite/HNSW vector store.
- `backend/data/uploads/` — Local disk store for uploaded shared KB documents and private conversation attachments.
- `backend/.pytest_cache/`, `backend/.ruff_cache/`, `**/__pycache__/` — Python test/lint/bytecode caches.
- `frontend/node_modules/` — Installed npm packages.
- `frontend/dist/` — Compiled Vite production bundle.
- `.git/` — Git repository history.
