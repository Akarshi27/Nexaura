# NEXAURA Supported Scope and Frequently Asked Questions

**Category:** knowledge_general | **Owner:** IT Service Desk | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Clarifies what topics NEXAURA supports (workplace IT troubleshooting, approved Northstar policies, private document Q&A, error screenshot triage, and security containment) versus out-of-scope requests (general news, sports, homework, personal tasks, or event catering).

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- User asks what NEXAURA can and cannot do, why an off-topic question was declined, or how private document uploads work.

**Common user phrasings:**
- "What can NEXAURA help me with?"
- "Why did you say you only support work IT questions?"
- "Can other employees see the PDF I uploaded in chat?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Ask what workplace IT question or issue you can assist with.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Supported Workplace IT Scope
NEXAURA supports corporate network, hardware, approved software, identity & access, security incident containment, IT Service Desk policies, and troubleshooting based on your private uploaded documents or error screenshots.

**Expected result:** Non-IT topics (news, sports, homework, catering) are politely declined without creating IT tickets.

### Step 2: Strict Privacy for Chat Uploads
Documents (PDF, DOCX, TXT, MD) and error screenshots (PNG, JPG) uploaded in a chat conversation are strictly scoped to the authenticated owner and that specific conversation. Other employees never see your uploads in search or answers.

**Expected result:** Enforces cross-user privacy isolation.

### Step 3: Strict Grounding Guarantee
NEXAURA answers only from approved knowledge documents, your private attachments, and simulated diagnostics. If no approved guidance exists, NEXAURA states so honestly instead of guessing.

**Expected result:** Prevents fabricated policies or unverified instructions.

## Diagnostic Evidence and Simulation Boundary
Service desk policy responses and operational answers are strictly grounded in approved Northstar documentation and user-owned conversation attachments. NEXAURA must never fabricate SLAs, priority rules, queue ownership, or support policies from general knowledge when retrieved documents do not cover the question.

## When to Escalate
Escalate to the **IT Service Desk** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- If a legitimate workplace IT topic is not yet covered in the knowledge base, escalate to IT Service Desk and flag the knowledge gap for admins.

## Post-Resolution Verification Checklist
1. Cite only verified Northstar document titles and relevance scores returned by hybrid retrieval.
2. Ensure SLA deadlines (P1: 15m/4h, P2: 1h/8h, P3: 4h/3d, P4: 1d/5d) match current service desk configuration.
3. Offer clear escalation to a human support engineer whenever policy nuance or edge-case exceptions apply.
4. Politely decline off-topic non-IT questions without creating unnecessary support tickets.

## Priority Guidance
Informational inquiry: **P4 Low**.

## Related Documents
- `IT_Support_Quick_Guide.md`
- `Escalation_Matrix_and_Support_Queues.md`
- `Acceptable_Use_of_IT_Resources_Policy.md`
