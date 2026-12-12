# Incident Priority Matrix (P1 to P4)

**Category:** knowledge_general | **Owner:** IT Service Desk | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Defines how Northstar IT Service Desk and NEXAURA classify ticket priority (`P1` through `P4`) based on business impact, user scope, urgency, and security risk.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Questions about what P1, P2, P3, and P4 mean or how ticket urgency is determined.

**Common user phrasings:**
- "What do the priority levels P1 to P4 mean?"
- "Why was my ticket marked P2 instead of P1?"
- "How does IT decide ticket priority?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Ask whether the user is checking policy or requesting a priority review for an existing ticket.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: P1 — Critical
Widespread outage affecting an entire office, department, or business-critical service (VPN gateway down for all users, production outage), OR critical active security incident (ransomware, active data leak, unlocked stolen device).

**Expected result:** 15-minute first response, 4-hour resolution target.

### Step 2: P2 — High
Single user or small team completely blocked from working with no viable workaround (laptop won't boot, account locked out), OR isolated suspected security incident (hacked laptop, phishing with credentials entered, malware).

**Expected result:** 1-hour first response, 8-hour resolution target.

### Step 3: P3 — Normal
Individual user experiencing an issue where a workaround exists (webmail works while Outlook is down, alternate floor printer available) or non-blocking peripheral defect.

**Expected result:** 4-hour first response, 3-day resolution target.

### Step 4: P4 — Low
General IT how-to questions, policy inquiries, standard software catalogue requests, or minor cosmetic issues with zero productivity impact.

**Expected result:** 1-day first response, 5-day resolution target.

## Diagnostic Evidence and Simulation Boundary
Service desk policy responses and operational answers are strictly grounded in approved Northstar documentation and user-owned conversation attachments. NEXAURA must never fabricate SLAs, priority rules, queue ownership, or support policies from general knowledge when retrieved documents do not cover the question.

## When to Escalate
Escalate to the **IT Service Desk** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- If an employee's business deadline escalates impact, an engineer or admin can raise ticket priority; safety rules never allow lowering a security incident below P2.

## Post-Resolution Verification Checklist
1. Cite only verified Northstar document titles and relevance scores returned by hybrid retrieval.
2. Ensure SLA deadlines (P1: 15m/4h, P2: 1h/8h, P3: 4h/3d, P4: 1d/5d) match current service desk configuration.
3. Offer clear escalation to a human support engineer whenever policy nuance or edge-case exceptions apply.
4. Politely decline off-topic non-IT questions without creating unnecessary support tickets.

## Priority Guidance
Informational policy inquiry: **P4 Low**.

## Related Documents
- `SLA_Response_and_Resolution_Targets.md`
- `Escalation_Matrix_and_Support_Queues.md`
- `Ticket_Lifecycle_and_Status_Definitions.md`
