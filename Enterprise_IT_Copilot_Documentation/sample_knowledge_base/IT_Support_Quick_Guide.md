# Enterprise IT Support Quick Guide

**Category:** knowledge_general | **Owner:** IT Service Desk | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Primary orientation guide for Northstar employees using NEXAURA Enterprise IT Support Copilot. Explains what details to include when reporting issues, how simulated diagnostics and approvals work, and how tickets are handled.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Employee asks how to use NEXAURA, what information to include in a ticket, or how simulated diagnostics work.

**Common user phrasings:**
- "How do I report an IT issue here?"
- "What do the simulated diagnostic statuses mean?"
- "How does NEXAURA support workflow work?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Ask what IT problem or question the employee needs help with today.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Provide accurate context without secrets
Include the affected device ID (such as `laptop-042`), application or portal name, exact error message, and when the issue began. Never enter passwords, MFA codes, or recovery keys.

**Expected result:** NEXAURA routes directly to the right specialist without unnecessary follow-up.

### Step 2: Understand simulated diagnostics and approval gates
Read-only checks inspect simulated telemetry (`passed` = no problem found, `failed` = problem found, `inconclusive`/`timeout` = could not tell). State-changing actions require explicit user approval before running, followed by mandatory post-action verification.

**Expected result:** Nothing on the user's real device is inspected or modified.

### Step 3: Track tickets and confirm resolution
If self-service cannot resolve an issue or human support is requested, NEXAURA creates an escalated ticket. Once an engineer resolves it, review the resolution note and click Close ticket or Reopen if still broken.

**Expected result:** Full lifecycle traceability from chat to closure.

## Diagnostic Evidence and Simulation Boundary
Service desk policy responses and operational answers are strictly grounded in approved Northstar documentation and user-owned conversation attachments. NEXAURA must never fabricate SLAs, priority rules, queue ownership, or support policies from general knowledge when retrieved documents do not cover the question.

## When to Escalate
Escalate to the **IT Service Desk** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Employee explicitly asks to talk to a human engineer.
- Issue involves security, physical hardware failure, or unapproved software.

## Post-Resolution Verification Checklist
1. Cite only verified Northstar document titles and relevance scores returned by hybrid retrieval.
2. Ensure SLA deadlines (P1: 15m/4h, P2: 1h/8h, P3: 4h/3d, P4: 1d/5d) match current service desk configuration.
3. Offer clear escalation to a human support engineer whenever policy nuance or edge-case exceptions apply.
4. Politely decline off-topic non-IT questions without creating unnecessary support tickets.

## Priority Guidance
Refer to the Incident Priority Matrix (`P1` Critical through `P4` Low). Informational questions are **P4**.

## Related Documents
- `Incident_Priority_Matrix_P1_to_P4.md`
- `SLA_Response_and_Resolution_Targets.md`
- `NEXAURA_Supported_Scope_and_FAQ.md`
