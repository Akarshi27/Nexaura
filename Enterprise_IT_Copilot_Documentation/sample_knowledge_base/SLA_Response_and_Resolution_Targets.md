# SLA First Response and Resolution Targets

**Category:** knowledge_general | **Owner:** IT Service Desk | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Authoritative Service Level Agreement (SLA) first-response and resolution deadlines enforced across all Northstar IT queues for P1, P2, P3, and P4 tickets. Both NEXAURA automated triage and human support queues measure SLA countdowns from the moment a ticket is opened or escalated.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Questions about how quickly IT will respond to or resolve a ticket, or what happens when a ticket becomes overdue.

**Common user phrasings:**
- "What is the SLA for a P1 or P2 ticket?"
- "How fast does IT respond to support tickets?"
- "What happens if my ticket misses its SLA deadline?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Ask if the user is inquiring about general SLA policy or checking a specific ticket ID.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: P1 Critical SLA Targets
First response target: **15 minutes**. Resolution target: **4 hours**.

**Expected result:** Immediate admin and queue alert; highest queue ordering.

### Step 2: P2 High SLA Targets
First response target: **1 hour**. Resolution target: **8 hours**.

**Expected result:** Prioritized immediately behind P1.

### Step 3: P3 Normal SLA Targets
First response target: **4 hours**. Resolution target: **3 days**.

**Expected result:** Handled in standard queue order.

### Step 4: P4 Low SLA Targets
First response target: **1 day**. Resolution target: **5 days**.

**Expected result:** Handled during standard business operations.

### Step 5: Overdue Breach Handling
If an active ticket passes its first-response or resolution SLA deadline without action, it is flagged Overdue, escalated to administrators once, and recorded in ticket history.

**Expected result:** Staff dashboards highlight remaining time or Overdue status clearly.

## Diagnostic Evidence and Simulation Boundary
Service desk policy responses and operational answers are strictly grounded in approved Northstar documentation and user-owned conversation attachments. NEXAURA must never fabricate SLAs, priority rules, queue ownership, or support policies from general knowledge when retrieved documents do not cover the question.

## When to Escalate
Escalate to the **IT Service Desk** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Any ticket breaching SLA automatically escalates to administrators once.

## Post-Resolution Verification Checklist
1. Cite only verified Northstar document titles and relevance scores returned by hybrid retrieval.
2. Ensure SLA deadlines (P1: 15m/4h, P2: 1h/8h, P3: 4h/3d, P4: 1d/5d) match current service desk configuration.
3. Offer clear escalation to a human support engineer whenever policy nuance or edge-case exceptions apply.
4. Politely decline off-topic non-IT questions without creating unnecessary support tickets.

## Priority Guidance
Informational SLA inquiry: **P4 Low**.

## Related Documents
- `Incident_Priority_Matrix_P1_to_P4.md`
- `Ticket_Lifecycle_and_Status_Definitions.md`
- `Escalation_Matrix_and_Support_Queues.md`
