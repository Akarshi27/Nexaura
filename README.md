# NEXAURA — Enterprise IT Support Copilot

NEXAURA is an employee-facing Enterprise IT Support Copilot that combines a domain-specialized multi-agent helpdesk (**Network**, **Hardware**, **Software**, **Identity & Access**) with evidence-grounded RAG troubleshooting, explicit human approval gates, post-action verification, and ticket lifecycle management.

> **Important Simulation Boundary:** All enterprise IT diagnostics and state-changing actions in this release are deterministic simulated tools (`simulated: true`). NEXAURA never executes arbitrary host commands, never modifies real OS/network/device state, and never performs real password resets or account unlocks.

## Architecture

### Central LangGraph Orchestrator + 4 Specialist Agents
- **Central Orchestrator** (`backend/app/orchestration/graph.py`): Maintains bounded `CopilotState` (`GRAPH_MAX_STEPS`), detects accidental password/MFA input, classifies issue category and urgency (`P1`–`P4`), asks focused clarification questions when context is missing, triggers access-filtered RAG retrieval, selectively routes to the required specialist, gates state-changing actions behind explicit approval, and escalates unresolved cases.
- **Specialist Agents** (`backend/app/agents/specialists.py`):
  1. **Network Specialist Agent** (`network` tools only: internet reachability, DNS resolution, VPN gateway reachability, proposed `reset_vpn_client_profile`)
  2. **Hardware Specialist Agent** (`hardware` tools only: device health, camera/mic permissions, printer queue status, battery/power, proposed `reset_printer_spooler_queue`)
  3. **Software Specialist Agent** (`software` tools only: approved catalogue lookup, application process status, diagnostic logs, proposed `restart_application_service` / `clear_application_cache`)
  4. **Identity & Access Specialist Agent** (`identity_access` tools only: directory account status, MFA enrollment check, resource entitlement check, proposed `request_access_entitlement_sync`)
- **Shared Deterministic Services**:
  - **RAG Service** (`backend/app/rag/store.py`): ChromaDB vector retrieval with two strict scopes: `scope="shared"` (admin-managed synthetic company knowledge) and `scope="conversation"` (private employee uploads bound to `owner_user_id` and `conversation_id`).
  - **Approval & Verification Service** (`backend/app/security/approvals.py`): Binds pending approvals via SHA-256 hash to exact `action_name` and `parameters`, enforces ownership, expiry, and single-use execution, and runs an independent read-only post-action verification probe afterward.
  - **Ticket Service** (`backend/app/tickets/service.py`): Deterministic CRUD, backend-validated status transitions, employee ownership enforcement, duplicate active ticket merging, and engineer queue management.
  - **Audit Service** (`backend/app/services/audit.py`): Structured JSON logging and MongoDB `audit_events` persistence with automatic credential/token redaction.

### Why Multi-Agent Selective Routing?
IT domains require distinct troubleshooting procedures, evidence, and strict least-privilege tool boundaries. Separating specialists prevents one large prompt from holding unrestricted access to every domain tool and allows independent testing per domain, while keeping routine CRUD, RBAC, and approval verification deterministic without extra LLM calls.

## Prerequisites
- **Python 3.11+** (tested on Python 3.13.17)
- **Node.js 20+** and npm (tested on Node v24.22.1, npm 11.19.1)
- **MongoDB Server** running locally on `mongodb://localhost:27017`

## Setup & Running Locally

### 1. Environment configuration
Copy `.env.example` to `.env` at the repository root and adjust values as needed:
```bash
cp .env.example .env
```
By default (`LLM_PROVIDER=auto` with no API key set), NEXAURA runs in **deterministic offline mode** so every workflow, diagnostic, approval gate, RAG citation, and test works without external keys. To enable live LLM phrasing and classification assistance, set one of:
- `GROQ_API_KEY=<your-groq-key>` (with `LLM_PROVIDER=groq` or `auto`)
- `GROK_API_KEY=<your-xai-grok-key>` (with `LLM_PROVIDER=grok` or `auto`)
- `OPENAI_API_KEY=<your-openai-key>`
- `GEMINI_API_KEY=<your-gemini-key>`

### 2. Backend (FastAPI + LangGraph + ChromaDB + MongoDB)
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
On startup, the backend initializes MongoDB indexes, seeds local demo users, and indexes the synthetic documents from `Enterprise_IT_Copilot_Documentation/sample_knowledge_base/` into `scope="shared"`.

### 3. Frontend (React + Vite + TypeScript)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in a desktop browser. Vite proxies `/api` requests to `http://127.0.0.1:8000`.

## Local Demo Accounts (Development Only)

| Role | Email | Password |
|---|---|---|
| Employee (1) | `alex.rivera@northstar.example` | `DemoEmployee!2026` |
| Employee (2) | `maya.patel@northstar.example` | `DemoEmployee!2026` |
| Support Engineer | `jordan.chen@northstar.example` | `DemoEngineer!2026` |
| Administrator | `sam.admin@northstar.example` | `DemoAdmin!2026` |

## API Endpoints Summary

- **System:** `GET /api/health`
- **Auth:** `POST /api/auth/signup`, `POST /api/auth/login`, `GET /api/auth/me`, `GET /api/auth/demo-accounts` (dev only), `POST /api/auth/demo-accounts/reveal` (dev only, PIN-gated)
- **Conversations & Private Uploads:** `GET /api/conversations`, `POST /api/conversations`, `GET /api/conversations/{id}`, `DELETE /api/conversations/{id}`, `POST /api/conversations/{id}/messages`, `POST /api/conversations/{id}/documents`, `GET /api/conversations/{id}/documents`, `POST /api/conversations/{id}/confirm-resolved`
- **Knowledge & Downloads:** `GET /api/knowledge/shared`, `POST /api/knowledge/shared` (admin), `DELETE /api/knowledge/shared/{id}` (admin), `GET /api/knowledge/search`, `GET /api/documents/{id}/download`
- **Approvals:** `GET /api/approvals/{id}`, `POST /api/approvals/{id}/decide`
- **Tickets:** `GET /api/tickets`, `POST /api/tickets`, `GET /api/tickets/{id}`, `PATCH /api/tickets/{id}`, `GET /api/tickets/assignees/list` (engineer/admin)
- **Admin & Audit:** `GET /api/admin/users`, `PATCH /api/admin/users/{id}/role`, `GET /api/admin/audit-events`, `GET /api/admin/system-status`

## Cloud Deployment (MongoDB Atlas, Render, Vercel)

See [DEPLOYMENT.md](./DEPLOYMENT.md) for the complete step-by-step cloud deployment guide, environment variable reference, Render (`render.yaml`) and Vercel (`frontend/vercel.json`) configurations, and ChromaDB persistent storage strategy.

## Testing & Evaluation

### Backend tests (pytest)
```bash
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### FR-12 Evaluation suite
```bash
cd backend
$env:PYTHONPATH="."; .\.venv\Scripts\python.exe scripts\run_eval.py
```

### Frontend build & tests
```bash
cd frontend
npm run build
npm test
```

## Known Limitations
- Simulated IT APIs use deterministic in-memory state (`SIM_STATE`) per backend process rather than persistent external CMDB/directory infrastructure.
- Default embeddings use deterministic local 384-d subword hashing (`EMBEDDING_PROVIDER=local_deterministic`) so retrieval works offline without downloading large transformer weights; `sentence_transformers` can be enabled in `.env` when desired.
- Live LLM generation requires providing a valid `GROK_API_KEY`, `OPENAI_API_KEY`, or `GEMINI_API_KEY` in `.env`.
