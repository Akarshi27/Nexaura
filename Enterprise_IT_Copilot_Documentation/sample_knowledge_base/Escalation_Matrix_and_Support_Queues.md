# Escalation Matrix and Support Queue Routing Guide

**Category:** knowledge_general | **Owner:** IT Service Desk | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Maps every issue category to its owning Northstar engineering queue (`Network Operations`, `End User Computing`, `Enterprise Applications`, `Identity & Access Management`, `Security Operations`, and `IT Service Desk`) and explains when NEXAURA escalates automatically versus when employees explicitly request human support. Support engineers only handle queues assigned to their role.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Questions about which specialist engineering team handles network, hardware, software, identity, or security tickets.
- Employee asks why their ticket landed in a specific queue or how to speak directly with a human support engineer.

**Common user phrasings:**
- "Which team handles VPN or Wi-Fi tickets?"
- "Who receives security incident tickets?"
- "How do I talk to a human support engineer?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Ask if the user wants to escalate an active issue right now.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Queue Ownership Mapping
- `network` -> **Network Operations**
- `hardware` -> **End User Computing**
- `software` -> **Enterprise Applications**
- `identity_access` -> **Identity & Access Management**
- `security` -> **Security Operations**
- `knowledge_general` / `unknown` -> **IT Service Desk**

**Expected result:** Each support engineer works escalated and assigned tickets within their assigned queues.

### Step 2: Automatic Escalation Triggers
NEXAURA escalates automatically for all security incidents, locked accounts, unapproved software requests, hardware controller faults, failed post-action verification, or when the user explicitly requests human support ('talk to a human').

**Expected result:** Full diagnostic evidence, cited source titles, and handoff summary attach to the ticket.

## Diagnostic Evidence and Simulation Boundary
Service desk policy responses and operational answers are strictly grounded in approved Northstar documentation and user-owned conversation attachments. NEXAURA must never fabricate SLAs, priority rules, queue ownership, or support policies from general knowledge when retrieved documents do not cover the question.

## When to Escalate
Escalate to the **IT Service Desk** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Always escalate immediately if the user explicitly asks for a human engineer, if post-action verification fails, or if the issue falls into Security Operations.

## Post-Resolution Verification Checklist
1. Cite only verified Northstar document titles and relevance scores returned by hybrid retrieval.
2. Ensure SLA deadlines (P1: 15m/4h, P2: 1h/8h, P3: 4h/3d, P4: 1d/5d) match current service desk configuration.
3. Offer clear escalation to a human support engineer whenever policy nuance or edge-case exceptions apply.
4. Politely decline off-topic non-IT questions without creating unnecessary support tickets.

## Priority Guidance
Informational inquiry: **P4 Low**.

## Related Documents
- `Incident_Priority_Matrix_P1_to_P4.md`
- `Ticket_Lifecycle_and_Status_Definitions.md`
- `Security_Incident_Reporting_Standard.md`
