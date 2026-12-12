# Data Leak and Accidental External Sharing Response Guide

**Category:** security | **Owner:** Security Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Handles accidental exposure of confidential Northstar data, customer PII, source code, or API keys via misconfigured cloud links, misaddressed emails, or unauthorized public repositories.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Employee accidentally emailed confidential spreadsheets or PII to the wrong external recipient.
- Internal document link was set to 'Anyone with the link' instead of Northstar-only.
- API key, secret token, or customer dataset was pushed to a public repo or pasted into an external tool.

**Common user phrasings:**
- "I accidentally sent a confidential file to the wrong external email!"
- "Someone shared an internal folder publicly by mistake."
- "I think there's a data leak or an API key got exposed."
- "I pasted company data into an unapproved site."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Open a P1/P2 Security Operations ticket immediately with containment guidance. Capture what data was exposed, where it was sent/posted, and whether secrets/PII were involved.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Revoke public link or halt further transmission immediately
If a cloud sharing link was misconfigured, immediately change sharing permissions back to restricted/private; never forward the leaked dataset again in chat.

**Expected result:** Stops ongoing public access immediately.

### Step 2: Do NOT paste leaked secrets or PII into support chat
Remind the user not to paste the exposed API keys, passwords, or customer PII into chat—describe the system/document name only.

**Expected result:** Prevents secondary exposure in chat/ticket logs.

### Step 3: Escalate immediately to Security Operations (P1/P2)
Open an escalated **P1** (active public secret/PII leak) or **P2** ticket in **Security Operations** so engineers can rotate exposed keys, audit access logs, and execute breach assessment.

**Expected result:** Ticket ID provided immediately for incident tracking.

## Diagnostic Evidence and Simulation Boundary
Security incidents are never downgraded below P2 and are never auto-remediated or merged into general support tickets. NEXAURA must immediately provide safe containment instructions grounded in approved Security Operations playbooks and open a dedicated escalated ticket in the Security Operations queue. Do not ask the user to wait for clarification before issuing containment steps or creating the Security Operations ticket.

## When to Escalate
Escalate to the **Security Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Always escalate immediately to Security Operations for any suspected data leak, public secret exposure, or misdirected confidential external email.

## Post-Resolution Verification Checklist
1. Confirm network isolation (Wi-Fi, Ethernet, VPN disconnected) for any suspected endpoint compromise or malware.
2. Confirm forensic preservation: no deleted files, no cleared browser logs, and no unapproved disk wipes.
3. Confirm credential hygiene: no passwords, PINs, or MFA codes entered on suspect devices or pasted into chat.
4. Verify the Security Operations ticket ID is displayed immediately to the employee along with next-step expectations.

## Priority Guidance
Assign **P1 Critical** for exposed production credentials, customer PII, or public repo leaks; **P2 High** for contained accidental internal/external sharing.

## Related Documents
- `Acceptable_Use_of_IT_Resources_Policy.md`
- `Security_Incident_Reporting_Standard.md`
- `Cloud_Drive_OneDrive_Sync_Troubleshooting.md`
