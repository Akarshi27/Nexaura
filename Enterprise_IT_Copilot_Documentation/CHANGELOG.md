# Implementation Changelog and Agent Work Tracker

> This file is an implementation record. The coding agent must append factual entries as work is completed. Do not mark planned work as completed.

## Project baseline

- **Project:** Enterprise IT Support Copilot
- **Architecture:** LangGraph orchestrator + Network, Hardware, Software, Identity & Access specialist agents
- **Scope:** Balanced
- **Integrations:** Simulated enterprise IT APIs only for the initial release
- **UI/UX:** Pending user-provided references

## Status legend

- `Not started` — no implementation work completed.
- `In progress` — currently being implemented.
- `Implemented` — code exists; tests may still be pending.
- `Verified` — implementation and relevant tests have passed.
- `Blocked` — work cannot proceed without a decision or dependency.

## Phase tracker

| Phase | Workstream | Status | Evidence / notes |
|---|---|---|---|
| 0 | Repository inspection and planning | Verified | Repository inspected; documentation and sample KB mapped |
| 1 | Project foundation | Verified | FastAPI skeleton, React+Vite+TS scaffold, `.env.example`, `/api/health`, CORS, structured logging |
| 2 | Data models, authentication and RBAC | Verified | Pydantic schemas, bcrypt+JWT auth, `employee`/`support_engineer`/`admin` RBAC, demo seed users |
| 3 | Simulated IT services | Verified | Scoped simulated tools for Network, Hardware, Software, Identity & Access with timeouts & `SIM-` IDs |
| 4 | Knowledge ingestion and RAG | Verified | PDF/DOCX/TXT/MD parsing, ChromaDB storage, shared + private conversation scopes, cross-user isolation |
| 5 | Agent orchestration and specialist agents | Verified | LangGraph `StateGraph` orchestrator, 4 scoped specialists, LLM adapter + deterministic fallback |
| 6 | Approval, action and verification | Verified | SHA-256 parameter binding, expiry/replay checks, mandatory post-action verification, escalation on failure |
| 7 | Ticket management and escalation | Verified | Ticket CRUD, validated transitions, duplicate active ticket merging, ownership & engineer queue RBAC |
| 8 | Frontend integration | Verified | Custom SVG mascot & icons, IBM Plex Sans, 3-region desktop workspace, chat/tickets/engineer/admin views |
| 9 | Testing, evaluation and hardening | Verified | 18 backend pytest cases, 2 frontend vitest cases, ruff lint, FR-12 evaluation script |
| 10 | Documentation and handoff | Verified | `README.md`, `.env.example`, API summary, setup & demo guide |

## Implementation entries

### 2026-12-13 — Direct Employee Self-Signup With Pre-Existing Unused EMP-###### IDs
- **Status:** Verified
- **Summary:** Updated `POST /api/auth/signup` (`backend/app/api/auth.py`) so employees with a pre-existing, unique 6-digit company ID (`EMP-\d{6}`) can sign up directly without an administrator having to pre-issue that `EMP-` ID beforehand. Once registered, the `EMP-######` ID is recorded hashed (`status = active`, `issued_by = self_signup`) in `id_numbers` so it cannot be registered a second time and is still enforced on every login. Privileged roles (`SUP-`, `ADM-`, `SA-` + 6 digits) continue to require an unused admin/super-admin-issued ID record. Updated placeholder copy in `frontend/src/features/auth/LoginView.tsx`, `README.md`, and `backend/tests/test_auth_rbac.py`.
- **Files modified:** `README.md`, `backend/app/api/auth.py`, `backend/tests/test_auth_rbac.py`, `frontend/src/features/auth/LoginView.tsx`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (`All checks passed!`), `pytest -v` (`44 passed` in 167.27s), `npm test` (`9 passed` across 2 files), `npm run build` (`tsc -b && vite build` 0 errors).

### 2026-12-13 — Strict No-Access Device Escalation, Hardware Safety Emergencies & Temporary-Password Removal
- **Status:** Verified
- **Summary:**
  1. **Strict Agent Answers & Clear Human Escalation:** Added `HARDWARE_EMERGENCY_RE` (`on fire`, `smoke`, `sparks`, `swollen battery`, `burning smell`, etc.) and `HARDWARE_PHYSICAL_RE` (`liquid spill`, `cracked screen`, `broken`, `dropped laptop`) in `backend/app/orchestration/graph.py` and `backend/app/agents/specialists.py` so safety emergencies escalate immediately to a `P1` human ticket (`End User Computing`) with immediate physical safety containment steps and zero fake telemetry checks. Preserved urgent `P1`/`P2` priority and context across short follow-up turns (`backend/app/api/conversations.py`). Guarded simulated hardware/network/software tools via `is_known_simulated_device` / `is_known_simulated_printer` (`backend/app/tools/base.py`, `hardware.py`, `network.py`, `software.py`) so unverified/arbitrary device IDs like `laptop-09` return `inconclusive` ("NEXAURA does not have live agent access to inspect that device directly") and escalate to human support instead of reporting fabricated `passed` / `89%` telemetry. Tightened `_synthesize_final_reply` prompt rules accordingly.
  2. **Simplified ID-Only Sign Up (Removed Temporary Password):** Removed `temporary_password` and `temp_password_hash` across `schemas.py`, `id_numbers.py`, `auth.py`, `admin.py`, `LoginView.tsx`, `AdminView.tsx`, `services/api.ts`, `types/api.ts`, and `README.md`. Any pre-issued user signs up with `Full name`, `Work email`, chosen `Password`, and their admin-issued `ID number`.
- **Files modified:** `README.md`, `backend/app/agents/specialists.py`, `backend/app/api/admin.py`, `backend/app/api/auth.py`, `backend/app/api/conversations.py`, `backend/app/auth/id_numbers.py`, `backend/app/models/schemas.py`, `backend/app/orchestration/graph.py`, `backend/app/tools/base.py`, `backend/app/tools/hardware.py`, `backend/app/tools/network.py`, `backend/app/tools/software.py`, `backend/tests/test_auth_rbac.py`, `backend/tests/test_orchestration_and_eval.py`, `frontend/src/App.test.tsx`, `frontend/src/features/admin/AdminView.tsx`, `frontend/src/features/auth/LoginView.tsx`, `frontend/src/services/api.ts`, `frontend/src/types/api.ts`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (`All checks passed!`), `pytest -v` (`44 passed` in 169.97s), `npm test` (`9 passed` across 2 files), `npm run build` (`tsc -b && vite build` 0 errors).

### 2026-12-13 — Rate-Limit-Aware Gemini Text-Out Model Fallback Chain
- **Status:** Verified
- **Summary:** Added automatic cooldown tracking and rate-limit/timeout/404 rotation across verified Gemini text-out models (`gemini-3.8-flash` -> `gemini-3.5-flash-lite` -> `gemini-3.1-flash-lite` -> `gemini-3.7-flash` -> `gemini-3.6-flash` -> `gemini-4-hydrogen` -> `gemini-3-flash-preview` -> `gemini-3.5-flash` -> `gemini-2.5-flash-lite`, configurable via `GEMINI_FALLBACK_MODELS`) in `backend/app/agents/llm.py` and `backend/app/rag/vision.py`. Exposed `llm_active_model` in `/api/admin/system-status`.
- **Files modified:** `backend/app/agents/llm.py`, `backend/app/api/admin.py`, `backend/app/core/config.py`, `backend/app/rag/vision.py`, `backend/tests/test_orchestration_and_eval.py`, `render.yaml`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (`All checks passed!`), `pytest -v` (`43 passed` in 159.48s), plus live Gemini smoke test confirming `gemini-3.8-flash` rate-limit rotated cleanly to `gemini-3.5-flash-lite` (`fb=False`).

### 2026-12-13 — Temporary-Password ID Invite Flow & Fast Greeting / LLM Triage Fix
- **Status:** Verified
- **Summary:**
  1. **Pre-Issued ID + Temporary Password Signup:** Updated `issue_id_number` (`POST /api/admin/id-numbers`) and Admin UI (`AdminView.tsx`) so admins issue both an ID number and a temporary password (optional custom or auto-generated strong password shown once) bound to the new user's email (`temp_password_hash` stored hashed in `id_numbers` and cleared upon signup). Updated `POST /api/auth/signup` and `LoginView.tsx` so new users sign up with `full_name`, `email`, `id_number`, `temporary_password`, and their new permanent `password`.
  2. **Greetings & Live Gemini Triage Fix:** Expanded casual greeting/smalltalk detection (`"hi bruv"`, `"hey bro"`, `"yo"`, etc.) with fast-path routing in `backend/app/orchestration/graph.py` so greetings reply cleanly without 20s+ LLM timeouts or `P3`/`Offline mode` fallbacks. Normalized non-enum Gemini triage JSON fields (`"General"`, `"Low"`, etc.) without dropping valid `intent` classifications, bumped default `llm_timeout_seconds` to `30`, and added automatic `gemini-3.5-flash-lite` fallback in `backend/app/agents/llm.py` when `gemini-3.8-flash` hits `404`/`429`/timeout.
- **Files modified:** `README.md`, `backend/app/agents/llm.py`, `backend/app/api/admin.py`, `backend/app/api/auth.py`, `backend/app/auth/id_numbers.py`, `backend/app/core/config.py`, `backend/app/models/schemas.py`, `backend/app/orchestration/graph.py`, `backend/tests/test_auth_rbac.py`, `backend/tests/test_orchestration_and_eval.py`, `backend/tests/test_phase6_and_acceptance.py`, `frontend/src/App.test.tsx`, `frontend/src/features/admin/AdminView.tsx`, `frontend/src/features/auth/LoginView.tsx`, `frontend/src/services/api.ts`, `frontend/src/types/api.ts`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (`All checks passed!`), `pytest -v` (`42 passed` in 157.39s), `npm test` (`9 passed` across 2 files), `npm run build` (`tsc -b && vite build` 0 errors).

### 2026-12-13 — 6-Digit Personal ID Numbers & Startup Super Admin Provisioning
- **Status:** Verified
- **Summary:**
  1. **Personal ID Numbers (replaces access codes):** Enforced unique 6-digit personal IDs matching `^(SA|ADM|SUP|EMP)-\d{6}$` across backend (`backend/app/auth/id_numbers.py`, `id_numbers` MongoDB collection, `id_number_hash` / `id_number_hint` on `users`), API routes (`/api/admin/id-numbers`, `/api/admin/users/{id}/reissue-id`, `/api/admin/id-numbers/backfill`), auth errors (`"This is not your ID number."` on right password + wrong ID), frontend (`LoginView.tsx`, `AdminView.tsx`, `services/api.ts`, `types/api.ts`), docs, and tests. Admins must specify a new user's email when issuing an ID; employees/engineers sign up once with that email and ID; admins can only issue/manage employees and engineers while `super_admin` issues/manages admins; existing users missing an ID receive one via `Issue ID` / `Reissue ID` / `Backfill missing IDs`.
  2. **Startup Super Admin (`SUPER_ADMIN_EMAIL`, `SUPER_ADMIN_PASSWORD`, `SUPER_ADMIN_ID`):** Added `ensure_startup_super_admin()` on application startup (`backend/app/main.py` & `backend/app/auth/seed.py`) to provision an initial `super_admin` only if none exists and all three values are valid (normal password rules + `SA-######`), never promoting an existing non-super-admin email (logs warning instead), never overwriting an existing super admin, never logging passwords or IDs, and starting cleanly when env vars are empty.
- **Files added:** `backend/app/auth/id_numbers.py`
- **Files removed:** `backend/app/auth/access_codes.py`
- **Files modified:** `.env.example`, `render.yaml`, `README.md`, `DEPLOYMENT.md`, `backend/app/core/config.py`, `backend/app/core/database.py`, `backend/app/core/logging.py`, `backend/app/models/schemas.py`, `backend/app/auth/security.py`, `backend/app/auth/seed.py`, `backend/app/api/auth.py`, `backend/app/api/admin.py`, `backend/app/main.py`, `backend/scripts/run_eval.py`, `backend/tests/conftest.py`, `backend/tests/test_auth_rbac.py`, `backend/tests/test_deployment_and_persistence.py`, `backend/tests/test_guardrails.py`, `frontend/src/types/api.ts`, `frontend/src/services/api.ts`, `frontend/src/features/auth/LoginView.tsx`, `frontend/src/features/admin/AdminView.tsx`, `frontend/src/App.test.tsx`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (`All checks passed!`), `pytest -v` (`42 passed` in 158.30s), `npm test` (`9 passed` across 2 files), `npm run build` (`tsc -b && vite build` 0 errors).

### 2026-12-12 — Phase 6: Notifications, SLA, Feedback & Gaps, Analytics, Engineer AI Assist, Screenshots & Prod Hardening
- **Status:** Verified
- **Summary:** Implemented all seven Phase 6 production features and automated acceptance checks:
  1. **Notifications:** Added in-app notifications (`notifications` collection, `/api/notifications/*`, topbar bell with unread count & popover) targeting requester employees, queue/assigned engineers, and admins (for P1/overdue), never leaking internal notes, plus optional non-blocking SMTP email dispatch.
  2. **SLA Deadlines & Overdue Escalation:** Added configurable SLA response/resolution targets per priority (`P1` 15m/4h, `P2` 1h/8h, `P3` 4h/3d, `P4` 1d/5d), atomic single-escalation overdue sweep (`check_and_escalate_overdue_tickets` on startup and ticket list load), and staff remaining-time / `"Overdue"` UI badges.
  3. **Feedback & Knowledge Gaps:** Added thumbs-up/down feedback (`POST /api/conversations/{id}/messages/{id}/feedback`), automatic gap recording for thumbs-down or no-KB-match queries with secret redaction and private-upload exclusion, grouped gap summary (`GET /api/admin/knowledge-gaps`), and `"Create KB doc"` author workflow in Admin UI.
  4. **Admin Analytics Charts:** Added real-DB ticket analytics (`GET /api/admin/analytics`) with date range filters, empty-state handling, and UI charts for volume over time, priority, category, status, average resolution hours, and SLA breaches.
  5. **Engineer AI Assist:** Added `POST /api/tickets/{id}/ai-assist` generating a grounded summary and editable suggested reply for staff without ever auto-sending or persisting a note unless the engineer submits it.
  6. **Error Screenshot Upload:** Enabled `.png`/`.jpg`/`.jpeg` uploads on conversation attachments with Gemini vision error-text extraction (`x-goog-api-key`), prompt-injection sanitization, secret redaction, and conversation-scoped indexing.
  7. **Live Site Protection:** Forced `/api/auth/demo-accounts` and `/api/auth/demo-accounts/reveal` to return `404` in `APP_ENV=production`, removed all hardcoded demo passwords and PINs from code and docs (via env vars + `DEV_DEMO_REVEAL_PIN`), added startup legacy demo account rotation in production, and updated `.env.example`, `render.yaml`, `README.md`, and `DEPLOYMENT.md`.
- **Files added:** `backend/app/services/notifications.py`, `backend/app/api/notifications.py`, `backend/app/tickets/sla.py`, `backend/app/services/feedback_and_gaps.py`, `backend/app/rag/vision.py`, `backend/app/tickets/ai_assist.py`, `backend/tests/test_phase6_and_acceptance.py`
- **Files modified:** `.env.example`, `render.yaml`, `README.md`, `DEPLOYMENT.md`, `backend/app/core/config.py`, `backend/app/core/database.py`, `backend/app/models/schemas.py`, `backend/app/auth/seed.py`, `backend/app/api/auth.py`, `backend/app/api/admin.py`, `backend/app/api/conversations.py`, `backend/app/api/tickets.py`, `backend/app/tickets/service.py`, `backend/app/rag/store.py`, `backend/app/orchestration/graph.py`, `backend/app/main.py`, `backend/scripts/run_eval.py`, `backend/tests/conftest.py`, `backend/tests/test_auth_rbac.py`, `backend/tests/test_deployment_and_persistence.py`, `frontend/src/types/api.ts`, `frontend/src/services/api.ts`, `frontend/src/components/Icons.tsx`, `frontend/src/App.tsx`, `frontend/src/features/chat/SupportChatView.tsx`, `frontend/src/features/tickets/TicketsView.tsx`, `frontend/src/features/admin/AdminView.tsx`, `frontend/src/App.test.tsx`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (`All checks passed!`), `pytest -v` (`41 passed` in 149.36s including 30-question retrieval benchmark >= 90%), `npm test` (`9 passed` across 2 files), `npm run build` (`tsc -b && vite build` 0 errors).

### 2026-12-12 — Phase 5: Four-Role RBAC, Personal Access Codes, KB Update & Dashboards
- **Status:** Verified
- **Summary:** Added the `super_admin` role and enforced the full 4-role RBAC matrix on every backend route: employees/engineers cannot view, search, or download shared KB documents (`403`); engineers only view/resolve/close tickets within their assigned queues and can only assign to themselves (`take for self`); admins can manage employee/engineer roles and access codes only, while `super_admin` manages everyone including admins. Implemented hashed personal access codes (`EMP-`, `SUP-`, `ADM-`, `SA-`) required for both signup (deciding role/queues from unused admin-issued invite codes) and login (`"This is not your access code."` on mismatch/wrong owner/wrong role, generic error on wrong email/password), with single-reveal issuance, reissue, and legacy backfill endpoints. Added shared KB UPDATE (`PUT /api/knowledge/shared/{id}`) with ChromaDB re-indexing and `rag.add_shared`/`rag.update_shared`/`rag.delete_shared` audit logs. Added admin queue KPI counts (Open, Escalated, P1), priority-then-age sorting, engineer queue landing view, required resolution notes, and employee `Close ticket` / `Reopen ticket` controls.
- **Files added:** `backend/app/auth/access_codes.py`
- **Files modified:** `.env.example`, `render.yaml`, `backend/app/core/config.py`, `backend/app/core/database.py`, `backend/app/models/schemas.py`, `backend/app/auth/security.py`, `backend/app/auth/seed.py`, `backend/app/api/auth.py`, `backend/app/api/admin.py`, `backend/app/api/documents.py`, `backend/app/api/tickets.py`, `backend/app/api/approvals.py`, `backend/app/rag/store.py`, `backend/app/tickets/service.py`, `backend/app/security/approvals.py`, `backend/app/orchestration/graph.py`, `backend/scripts/run_eval.py`, `backend/tests/conftest.py`, `backend/tests/test_auth_rbac.py`, `backend/tests/test_deployment_and_persistence.py`, `backend/tests/test_guardrails.py`, `backend/tests/test_rag_and_uploads.py`, `frontend/src/types/api.ts`, `frontend/src/services/api.ts`, `frontend/src/App.tsx`, `frontend/src/features/auth/LoginView.tsx`, `frontend/src/features/tickets/TicketsView.tsx`, `frontend/src/features/admin/AdminView.tsx`, `frontend/src/App.test.tsx`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (0 errors), `pytest -v` (`33 passed` in 80.37s), `npm test` (`7/7 passed`), `npm run build` (`0` errors).
- **Decisions:** Stored SHA-256 hashes (`code_hash`) and masked hints (`EMP-****AB`) for personal access codes so mismatches produce `"This is not your access code."` without exposing plaintext codes in MongoDB.
- **Next:** Phase 6 — Notifications, SLA deadlines & single overdue escalation, feedback & knowledge gaps, admin analytics charts, AI help for engineers, error screenshot upload (PNG/JPG), and production hardening.

### 2026-12-12 — Phase 4: Multi-Layer Guardrails, Secret/PII Redaction & Rate Limits
- **Status:** Verified
- **Summary:** Created `backend/app/security/guardrails.py` and wired 6 defense-in-depth guardrail layers across auth, chat, RAG ingestion, specialist tools, approvals, and ticket persistence: (1) prompt injection pattern + LLM intent detection and `<untrusted_reference_data>` framing for user messages, uploaded files, and retrieved passages; (2) password, OTP/MFA code, token/JWT/API key, SSN, and Luhn-validated credit/debit card redaction before DB storage, LLM calls, logging, or ticket creation; (3) workplace IT scope enforcement; (4) output safety checks preventing system prompt/key leaks, cross-user email leakage, and unsafe/destructive commands; (5) backend enforcement preventing employees from checking or approving entitlement syncs for other users; (6) configurable message-length limit (`MAX_CHAT_MESSAGE_CHARS`) and sliding-window rate limits (`CHAT_RATE_LIMIT_PER_MINUTE`, `LOGIN_RATE_LIMIT_PER_MINUTE`) with audit logging.
- **Files added:** `backend/app/security/guardrails.py`, `backend/tests/test_guardrails.py`
- **Files modified:** `backend/app/core/config.py`, `backend/app/core/logging.py`, `backend/app/api/auth.py`, `backend/app/api/conversations.py`, `backend/app/rag/store.py`, `backend/app/orchestration/graph.py`, `backend/app/agents/specialists.py`, `backend/app/security/approvals.py`, `backend/app/tickets/service.py`, `backend/tests/conftest.py`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (0 errors), `pytest -v` (`32 passed` in 70.73s), `npm test` (`7/7 passed`), `npm run build` (`0` errors).
- **Decisions:** Redacted user messages via `sanitize_and_detect_secrets()` in `conversations.py` before both persistence and `run_copilot_turn()` while passing `sensitive_detected=True` so the user receives a security notice without the raw secret ever reaching MongoDB, tickets, or Gemini.
- **Next:** Phase 5 — Four roles (`super_admin`), strict RBAC table, knowledge UPDATE endpoint, personal access codes (`EMP-`, `SUP-`, `ADM-`, `SA-`), and role-tailored dashboards.

### 2026-12-12 — Phase 3: 53-Document Northstar Knowledge Base & Smart Seeding
- **Status:** Verified
- **Summary:** Authored 53 detailed Markdown knowledge base documents (600–875 words each) under `Enterprise_IT_Copilot_Documentation/sample_knowledge_base/` covering Network (8), Hardware (11), Software (10), Identity & Access (8), Security (10), and Service Desk (6), each containing title, category, owner, version, symptoms with realistic user phrasings, clarifying questions, step-by-step resolution with expected results, escalation rules, priority guidance, and related documents. Upgraded `seed_sample_knowledge_base()` to parse category metadata dynamically from each file, detect edits via SHA-256 `content_hash` and re-index automatically, and persist admin deletions in `deleted_seed_documents` so deleted KB files never return after restart.
- **Files added:** 49 new Markdown runbooks/policies under `Enterprise_IT_Copilot_Documentation/sample_knowledge_base/`
- **Files modified:** `Enterprise_IT_Copilot_Documentation/sample_knowledge_base/VPN_Troubleshooting_Runbook.md`, `Device_and_Peripheral_Guide.md`, `Software_Installation_Policy.md`, `IT_Support_Quick_Guide.md`, `backend/app/core/database.py`, `backend/app/rag/store.py`, `backend/tests/test_rag_and_uploads.py`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (0 errors), `pytest -v` (`28 passed` in 76.14s), `npm test` (`7/7 passed`), `npm run build` (`0` errors).
- **Decisions:** Stored SHA-256 `content_hash` on `db.documents` and a tombstone record in `deleted_seed_documents` (removed only if an admin explicitly re-uploads the file) to keep restarts idempotent without resurrecting deleted docs.
- **Next:** Phase 4 — Multi-layer guardrails (prompt injection, secrets/PII redaction before storage/LLM/tickets, scope, output verification, cross-user authorization, and rate/length limits).

### 2026-12-12 — Phase 2: Hybrid Retrieval, Strict Grounding & GPT-Style Citations
- **Status:** Verified
- **Summary:** Implemented hybrid retrieval combining Gemini semantic embeddings (`gemini-embedding-2` via `x-goog-api-key`, with `local_deterministic` fallback) and pure-Python BM25 keyword search (`backend/app/rag/bm25.py`), merged with Reciprocal Rank Fusion (RRF), followed by LLM reranking of top-20 candidates down to top-5 and relevance thresholding (`RAG_MIN_RELEVANCE_SCORE`). Enforced access filtering (`shared` + owned `conversation` uploads) in both semantic and BM25 searches, derived embedding-specific ChromaDB collection names with automatic re-indexing when switching embeddings, removed `excerpt`/`section`/`page_number` from public `SourceReference` API responses and UI (showing deduplicated document title and relevance score only), and enforced strict no-hallucination responses when no approved guidance passes the threshold.
- **Files added:** `backend/app/rag/bm25.py`
- **Files modified:** `.env.example`, `render.yaml`, `backend/app/core/config.py`, `backend/app/models/schemas.py`, `backend/app/rag/embeddings.py`, `backend/app/rag/store.py`, `backend/app/agents/specialists.py`, `backend/app/orchestration/graph.py`, `backend/tests/test_rag_and_uploads.py`, `frontend/src/types/api.ts`, `frontend/src/features/chat/SupportChatView.tsx`, `frontend/src/features/tickets/TicketsView.tsx`, `frontend/src/App.test.tsx`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (0 errors), `pytest -v` (`27 passed` in 38.77s), `npm test` (`7/7 passed`), `npm run build` (`0` errors).
- **Decisions:** Separated internal `RetrievedPassage` (used for LLM grounding) from public `SourceReference` (deduplicated per document with title and score only) so excerpts never leak to API responses or UI.
- **Next:** Phase 3 — Author 52+ detailed Northstar knowledge base documents and upgrade seeding with dynamic category parsing, content-hash change detection, and admin-deletion persistence.

### 2026-12-12 — Phase 1: Gemini Provider, Intent-First Triage, Security Priority & Specialist Fixes
- **Status:** Verified
- **Summary:** Configured Gemini (`gemini-3.8-flash`, `gemini-embedding-2`, `GEMINI_API_KEY`, `LLM_PROVIDER=gemini`) as the default LLM provider using the `x-goog-api-key` header instead of URL query parameters, added `last_llm_error` tracking in `/api/admin/system-status` and `AdminView.tsx`, and added `offline_mode` labeling for staff when deterministic fallback is used. Replaced the orchestrator flow with intent-first LLM JSON triage (`greeting`, `smalltalk`, `it_issue`, `it_question`, `human_request`, `off_topic`, `malicious`) before retrieval, added the `security` category and `Security Operations` queue with priority-raising-only safety rules (`P1`/`P2` + immediate containment steps), fixed duplicate ticket merging to require same conversation and same issue while taking the higher priority and never merging security incidents, removed invented specialist defaults (`Northstar VPN`, `laptop-042`), added cross-user restriction in `IdentitySpecialistAgent`, and added the plain diagnostic explanation line in `SupportChatView.tsx`.
- **Files modified:** `.env.example`, `render.yaml`, `backend/app/core/config.py`, `backend/app/core/logging.py`, `backend/app/agents/llm.py`, `backend/app/agents/specialists.py`, `backend/app/models/schemas.py`, `backend/app/api/admin.py`, `backend/app/api/conversations.py`, `backend/app/tickets/service.py`, `backend/app/orchestration/graph.py`, `backend/tests/test_orchestration_and_eval.py`, `backend/scripts/run_eval.py`, `frontend/src/types/api.ts`, `frontend/src/App.tsx`, `frontend/src/features/chat/SupportChatView.tsx`, `frontend/src/features/tickets/TicketsView.tsx`, `frontend/src/features/admin/AdminView.tsx`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (0 errors), `pytest -v` (`26 passed` in 37.42s against local MongoDB with `LLM_PROVIDER=deterministic` and mocked Gemini HTTP test), `npm test` (`7/7 passed`), `npm run build` (`0` errors).
- **Decisions:** Used `responseMimeType: "application/json"` for Gemini triage so intent, category, priority, and `priority_reason` are parsed in 1 LLM call, with 1 final synthesis call per IT branch (max 2 calls/message).
- **Next:** Phase 2 — Hybrid Retrieval (Gemini semantic embeddings + BM25 + RRF + LLM rerank), strict grounding, and GPT-style citations without excerpts.

### 2026-12-12 — MongoDB Atlas Integration, Cloud Deployment Prep & Verification
- **Status:** Verified (local + MongoDB Atlas tests; Render/Vercel manual deployment & `.docx` report update pending)
- **Summary:** Added `pymongo[srv]` (`dnspython`) and `certifi` TLS support for MongoDB Atlas, `503 DATABASE_UNAVAILABLE` error handling on `PyMongoError`, MongoDB URI credential redaction in logs, production startup validation (`APP_ENV=production` enforces non-localhost `MONGODB_URI`, strong `JWT_SECRET_KEY`, and disables demo hints/seeding), Render blueprint (`render.yaml`), Vercel config (`frontend/vercel.json`, `frontend/.env.example`), `VITE_API_BASE_URL` support in `frontend/src/services/api.ts`, and GridFS + ChromaDB startup reconciliation for ephemeral cloud disks. Verified against MongoDB Atlas `Cluster0` (`nexaura_copilot`).
- **Files added:** `DEPLOYMENT.md`, `render.yaml`, `frontend/vercel.json`, `frontend/.env.example`, `frontend/src/vite-env.d.ts`, `frontend/src/services/api.test.ts`, `backend/tests/test_deployment_and_persistence.py`
- **Files modified:** `.env.example`, `README.md`, `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/core/database.py`, `backend/app/core/errors.py`, `backend/app/core/logging.py`, `backend/app/api/auth.py`, `backend/app/api/documents.py`, `backend/app/api/conversations.py`, `backend/app/rag/store.py`, `backend/app/main.py`, `frontend/src/services/api.ts`, `frontend/src/features/auth/LoginView.tsx`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (0 errors); `pytest -v` against MongoDB Atlas (`25/25 passed` in 73.53s); `scripts/run_eval.py` (`routing 5/5`, `retrieval 3/3`, `approval_and_verification 2/2`, `rbac_isolation 2/2`); live `uvicorn` probe (`/api/health` 200 `mongodb: connected`, `/api/auth/signup` 200, `/api/auth/login` 200, `/api/auth/me` 200, `/docs` 200); frontend `npm run build` (`0` errors) and `vitest run` (`7/7 passed`).

### 2026-12-10 — Full-Chat Context Overlay with Top Back (←) Hide Details Control
- **Status:** Verified
- **Summary:** Updated `.context-panel` in `app.css` and `SupportChatView.tsx` to open consistently as a full-area translucent overlay over the middle chat section across all conversations and viewport sizes, with a sticky top header featuring a `<- Hide details` button (`IconArrowLeft`).
- **Files modified:** `frontend/src/components/Icons.tsx`, `frontend/src/features/chat/SupportChatView.tsx`, `frontend/src/styles/app.css`, `frontend/src/App.test.tsx`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** Frontend `npm run build` and `vitest run` (4/4 passed).

### 2026-12-10 — Plain Human-Readable Assistant Responses & Chat Scroll Fix
- **Status:** Verified
- **Summary:** Added `clean_human_prose` in `backend/app/agents/llm.py` and updated LLM prompts/fallback strings in `specialists.py`, `graph.py`, and `approvals.py` so assistant responses avoid markdown symbols (`*`, `-`, `#`, `` ` ``) and raw underscores (`_`). Added `formatHumanReadableText` and underscore-free labels in `SupportChatView.tsx` so both new and previously saved conversations render cleanly. Fixed CSS grid/flex height constraints (`height: 100vh`, `grid-template-rows: minmax(0, 1fr)`, `min-height: 0`) in `app.css` and `SupportChatView.tsx` so long prior conversations scroll smoothly.
- **Files modified:** `backend/app/agents/llm.py`, `backend/app/agents/specialists.py`, `backend/app/orchestration/graph.py`, `backend/app/security/approvals.py`, `frontend/src/features/chat/SupportChatView.tsx`, `frontend/src/styles/app.css`, `frontend/src/App.test.tsx`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** Backend `ruff check app` (0 errors) + `pytest -v` subset (9/9 passed); Frontend `npm run build` & `vitest run` (4/4 passed).

### 2026-12-09 — Delete Chat Feature & Real Priority Queue Ordering
- **Status:** Verified
- **Summary:** Added `DELETE /api/conversations/{conversation_id}` (owner-enforced, removes private conversation attachments from ChromaDB/disk/MongoDB, pending approvals, and conversation record with audit logging) and wired delete button in sidebar conversation history. Updated `list_tickets_for_user` in `backend/app/tickets/service.py` to sort active tickets (`Open`, `In Progress`, `Waiting for User`, `Escalated`) ahead of `Resolved`/`Closed` and order them by priority (`P1` -> `P2` -> `P3` -> `P4`). Added automated test `test_delete_conversation_and_priority_queue_ordering`.
- **Files modified:** `backend/app/api/conversations.py`, `backend/app/tickets/service.py`, `backend/tests/test_orchestration_and_eval.py`, `frontend/src/services/api.ts`, `frontend/src/components/Icons.tsx`, `frontend/src/App.tsx`, `frontend/src/styles/app.css`, `README.md`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** Backend `ruff check app` (0 errors) + `pytest -v`; Frontend `npm run build` & `vitest run`.

### 2026-12-09 — Extended Interactive Bubble Background & Translucent Panels to All Post-Login Views
- **Status:** Verified
- **Summary:** Updated `.main-stage`, `.stage-header`, `.context-panel`, `.panel-box`, and `.data-table` in `frontend/src/styles/app.css` so all post-login views (`Support Chat`, `My Tickets`, `Ticket Queue`, `Knowledge Base`, `Audit & Admin`, and the right context panel) share the interactive multi-color bubble backdrop and frosted translucent surfaces.
- **Files modified:** `frontend/src/styles/app.css`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** Frontend `npm run build` and `vitest run` (4/4 passed).

### 2026-12-09 — Workspace-Spanning Bubbles, Sky Bubble Reposition, Orange Bubble & Translucent Left Panel
- **Status:** Verified
- **Summary:** Preserved user-customized bubble colors in `app.css` while lifting `AmbientBubbles` into `.workspace-shell` (`App.tsx`) so bubbles span underneath the left sidebar strip; reduced `.sidebar` white background to translucent frosted glass (`rgba(255, 255, 255, 0.42)` + blur); moved `.bubble-sky` right (`right: 110px`); added `.bubble-orange` in the lower-middle area.
- **Files added:** `frontend/src/components/AmbientBubbles.tsx`
- **Files modified:** `frontend/src/App.tsx`, `frontend/src/features/chat/SupportChatView.tsx`, `frontend/src/styles/app.css`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** Frontend `npm run build` and `vitest run` (4/4 passed).

### 2026-12-09 — Post-Login Middle Chat Workspace Visual Update
- **Status:** Verified
- **Summary:** Updated the middle chat section (`SupportChatView.tsx`, `AssistantMascot.tsx`, `app.css`) while keeping the left panel and all existing NEXAURA text intact: added custom SVG robot mascot matching the luminous cyan-blue-violet visor and '+' badge reference; added white base with multi-color center-deep radial gradient bubbles (sky-cyan, warm peach, lavender, mint) that react smoothly to cursor hover/movement; added circular profile avatars and speech-cloud arrow bubbles for both user and assistant messages.
- **Files modified:** `frontend/src/components/AssistantMascot.tsx`, `frontend/src/features/chat/SupportChatView.tsx`, `frontend/src/styles/app.css`, `frontend/src/App.test.tsx`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** Frontend `npm run build` and `vitest run` (4/4 passed).

### 2026-12-06 — Auth Page Redesign (Sign Up First, Sky Background, Translucent Glass, PIN-Gated Demo Reveal)
- **Status:** Verified
- **Summary:** Updated only the Sign Up / Sign In page per user instructions: added `POST /api/auth/signup` with name/email/password constraints and `POST /api/auth/demo-accounts/reveal` gated by PIN `1554` in development mode; replaced auth background with the user-supplied sky image (`frontend/public/auth-bg.jpg`) and frosted glass card styling; removed explanatory subtitle under Sign In heading; added show/hide password eye toggle on auth inputs and per-account PIN-gated password reveal in Local Development Demo Accounts.
- **Files added:** `frontend/public/auth-bg.jpg`
- **Files modified:** `backend/app/models/schemas.py`, `backend/app/api/auth.py`, `backend/tests/test_auth_rbac.py`, `frontend/src/components/Icons.tsx`, `frontend/src/services/api.ts`, `frontend/src/features/auth/LoginView.tsx`, `frontend/src/styles/app.css`, `frontend/src/App.test.tsx`, `README.md`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (0 errors), `pytest -v tests/test_auth_rbac.py` (4/4 passed), frontend `npm run build` (0 errors) & `vitest run` (3/3 passed).

### 2026-12-06 — Live Groq LLM Provider Configured and Verified
- **Status:** Verified
- **Summary:** Added `groq` (`GROQ_API_KEY`, `https://api.groq.com/openai/v1`, model `openai/gpt-oss-20b`) support in `config.py`, `llm.py`, `.env.example`, `.env`, and `README.md`. Verified live Groq completion and full backend test suite with live LLM active.
- **Files modified:** `backend/app/core/config.py`, `backend/app/agents/llm.py`, `.env.example`, `.env`, `README.md`, `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Tests:** `ruff check app` (0 errors); `pytest -v` (18/18 passed in 27.87s with live Groq provider enabled).

### 2026-12-06 — Phases 1–10: End-to-end NEXAURA build, UI/UX implementation, testing, and handoff
- **Status:** Verified
- **Summary:** Implemented the complete NEXAURA Enterprise IT Support Copilot across backend (FastAPI, MongoDB, ChromaDB, LangGraph, 4 scoped specialists, simulated IT tools, approval & verification gate, ticketing, audit logging) and frontend (React + Vite + TypeScript following `UI_UX.md` and References A & B with custom SVG mascot, custom SVG icons, IBM Plex Sans typography, 3-region desktop workspace, private file attachments, ticket views, and admin governance).
- **Files added:** `.gitignore`, `.env.example`, `.env`, `README.md`, `backend/requirements.txt`, `backend/app/**`, `backend/scripts/run_eval.py`, `backend/tests/**`, `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/src/**`
- **Files modified:** `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Files deleted:** None
- **Tests:** Backend `pytest -v` (18/18 passed), FR-12 eval (`scripts/run_eval.py`: routing 5/5, retrieval 3/3, approval_and_verification 2/2, rbac_isolation 2/2), `ruff check app` (0 errors after final edit check), Frontend `npm run build` + `vitest run` (2/2 passed).
- **Decisions:** Used `chromadb==1.5.9` for prebuilt Python 3.13 wheel compatibility; implemented `local_deterministic` 384-d subword-hash embeddings so RAG runs offline without downloading weights; built configurable LLM adapter (Grok/OpenAI/Gemini) with deterministic fallback until user supplies an API key in `.env`.
- **Known issues:** Live LLM generation awaits an API key in `.env`; simulated tool state resets when the backend process restarts.
- **Next:** User may add an optional LLM API key in `.env` and launch backend + frontend for live interactive verification.

### 2026-12-06 — Phase 0: Repository inspection and planning
- **Status:** Verified
- **Summary:** Inspected workspace structure, documentation set, `UI_UX.md` visual specification (updated with References A and B), `sample_knowledge_base/`, and local runtime environment (Python 3.13.17, Node v24.22.1, npm 11.19.1, MongoDB Server running locally). Mapped all PRD, FR-01 through FR-12, FR-04A (employee document uploads), and UI/UX requirements to Phases 1–10.
- **Files added:** None
- **Files modified:** `Enterprise_IT_Copilot_Documentation/CHANGELOG.md`
- **Files deleted:** None
- **Tests:** Environment check only (`python --version`, `node --version`, `Get-Service MongoDB`).
- **Decisions:** Preserve `Enterprise_IT_Copilot_Documentation/` in place; scaffold `backend/`, `frontend/`, `.env.example`, and `README.md` at repository root; configure LLM adapter with provider support (Grok/OpenAI/Gemini) plus deterministic offline fallback so all workflows are testable without an API key until user supplies one.
- **Known issues:** No LLM API key configured yet in environment; user requested `.env` setup with prompt at end to add key.
- **Next:** Phase 1 — Project foundation (`.gitignore`, `.env.example`, `backend/` FastAPI skeleton, `frontend/` React+Vite+TS skeleton, health check, CORS).

### Planning baseline — 2026-12-06
- Finalized project direction: Idea 1's evidence-grounded troubleshooting and resolution workflow combined with Idea 3's category-specific multi-agent helpdesk.
- Selected central orchestrator with Network, Hardware, Software, and Identity & Access specialist agents.
- Defined shared RAG, ticket, approval/security and verification services; these do not need to be separate autonomous agents.
- Confirmed balanced scope and simulated enterprise IT APIs.
- Created initial documentation set. No application implementation is claimed by this entry.
- UI/UX remains pending.

## Required format for future entries

Append newest entries at the top:

```markdown
### YYYY-MM-DD — Phase N: Short title
- **Status:** In progress / Implemented / Verified / Blocked
- **Summary:** Actual changes made.
- **Files added:** `path/to/file`
- **Files modified:** `path/to/file`
- **Files deleted:** None, or explain why and who authorized it.
- **Tests:** Exact command and pass/fail/skip counts.
- **Decisions:** Important technical decisions and rationale.
- **Known issues:** Remaining defects or limitations.
- **Next:** Next concrete task.
```

## Current known pending items
- User to provide UI references and visual requirements.
- Coding agent to inspect the actual repository before implementation.
- Exact dependency versions and environment configuration to be confirmed during Phase 0.

### 2026-12-06 — Authentication and employee document RAG requirements clarified
- Confirmed authentication and backend-enforced RBAC (employee, support engineer, admin) are already required in the PRD and implementation plan.
- Clarified two RAG scopes: admin-managed shared synthetic knowledge and private employee-uploaded conversation documents.
- Added document-grounded Q&A/troubleshooting, source citations, backend access filtering and cross-user isolation requirements.
- Added `sample_knowledge_base/` with fictional IT support, VPN, software and device guides.
- Documentation/sample-content update only; application authentication, upload UI, ingestion and retrieval still need implementation and testing.
