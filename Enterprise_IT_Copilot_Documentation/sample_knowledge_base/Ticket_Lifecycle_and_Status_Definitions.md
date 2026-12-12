# Ticket Lifecycle and Status Definitions

**Category:** knowledge_general | **Owner:** IT Service Desk | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Explains every stage of a Northstar support ticket from initial creation through specialist queue assignment, engineer investigation, waiting for user input, mandatory resolution notes, and employee closure confirmation or reopening. Every transition is validated by backend RBAC.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Employee asks what 'Escalated', 'Waiting for User', 'Resolved', or 'Closed' means or how to reopen/close a ticket.

**Common user phrasings:**
- "What does Waiting for User mean on my ticket?"
- "My ticket says Resolved, how do I close or reopen it?"
- "How does the ticket workflow work?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Ask for the ticket ID if they are checking a specific ticket.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Open and Escalated
`Open` indicates a newly logged standard ticket. `Escalated` indicates NEXAURA or staff routed the issue to a specialist queue for human intervention.

**Expected result:** Ticket appears in the assigned specialist queue sorted by priority then age.

### Step 2: In Progress and Waiting for User
`In Progress` means an engineer has claimed and is actively working the ticket. `Waiting for User` means the engineer needs confirmation or extra details from the employee.

**Expected result:** Notifications alert the employee when updates occur (internal engineer notes remain hidden).

### Step 3: Resolved and Closed
When moving a ticket to `Resolved`, the engineer must provide a clear resolution note explaining what was fixed. The employee then reviews the resolution note and clicks **Close ticket** to mark it `Closed`, or reopens it (`In Progress`) if the issue persists.

**Expected result:** Prevents premature ticket closure without user confirmation.

## Diagnostic Evidence and Simulation Boundary
Service desk policy responses and operational answers are strictly grounded in approved Northstar documentation and user-owned conversation attachments. NEXAURA must never fabricate SLAs, priority rules, queue ownership, or support policies from general knowledge when retrieved documents do not cover the question.

## When to Escalate
Escalate to the **IT Service Desk** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- If an employee reopens a resolved ticket twice, an engineer/admin should review root cause.

## Post-Resolution Verification Checklist
1. Cite only verified Northstar document titles and relevance scores returned by hybrid retrieval.
2. Ensure SLA deadlines (P1: 15m/4h, P2: 1h/8h, P3: 4h/3d, P4: 1d/5d) match current service desk configuration.
3. Offer clear escalation to a human support engineer whenever policy nuance or edge-case exceptions apply.
4. Politely decline off-topic non-IT questions without creating unnecessary support tickets.

## Priority Guidance
Informational inquiry: **P4 Low**.

## Related Documents
- `SLA_Response_and_Resolution_Targets.md`
- `Escalation_Matrix_and_Support_Queues.md`
- `IT_Support_Quick_Guide.md`
