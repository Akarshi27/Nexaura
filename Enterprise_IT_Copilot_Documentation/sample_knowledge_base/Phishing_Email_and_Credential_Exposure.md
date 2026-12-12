# Phishing Email and Credential Exposure Response Guide

**Category:** security | **Owner:** Security Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Guides immediate containment when an employee receives a suspicious email, clicks a phishing link, downloads a malicious attachment, or enters corporate credentials on a fake login page.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Employee entered their Northstar username, password, or MFA code on an unverified lookalike site.
- User clicked a link or opened an unexpected macro attachment in an urgent invoice/HR email.
- Suspicious email spoofing an executive requests gift cards, wire transfers, or MFA approvals.

**Common user phrasings:**
- "I clicked a phishing link and entered my password!"
- "I think I fell for a fake Microsoft login page."
- "I received a suspicious email asking for my MFA code."
- "I opened an attachment from an unknown sender and now I'm worried."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Deliver containment steps and open a Security Operations ticket immediately if a link was clicked or credentials were entered. Then capture the sender address, subject line, and time.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Contain credential exposure immediately
If credentials or MFA were entered, instruct the user to stop entering codes, disconnect the affected browser/device if an attachment ran, and do not forward the suspicious attachment.

**Expected result:** Stops further credential replay and payload execution.

### Step 2: Preserve the phishing email headers
Instruct the user not to permanently delete the email from Trash so Security Operations can analyze headers and block the sender domain across the tenant.

**Expected result:** SecOps retains indicators of compromise to protect other employees.

### Step 3: Escalate to Security Operations (P1/P2)
Open a high-priority ticket in **Security Operations** immediately so engineers can revoke active SSO sessions, force a verified password/MFA reset via out-of-band verification, and sweep mailboxes.

**Expected result:** Ticket ID provided immediately; session revocation begins.

## Diagnostic Evidence and Simulation Boundary
Security incidents are never downgraded below P2 and are never auto-remediated or merged into general support tickets. NEXAURA must immediately provide safe containment instructions grounded in approved Security Operations playbooks and open a dedicated escalated ticket in the Security Operations queue. Do not ask the user to wait for clarification before issuing containment steps or creating the Security Operations ticket.

## When to Escalate
Escalate to the **Security Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Always escalate immediately at P2 (or P1 if multiple staff received/clicked a targeted campaign) whenever a user clicked a phishing link, opened an attachment, or entered credentials.

## Post-Resolution Verification Checklist
1. Confirm network isolation (Wi-Fi, Ethernet, VPN disconnected) for any suspected endpoint compromise or malware.
2. Confirm forensic preservation: no deleted files, no cleared browser logs, and no unapproved disk wipes.
3. Confirm credential hygiene: no passwords, PINs, or MFA codes entered on suspect devices or pasted into chat.
4. Verify the Security Operations ticket ID is displayed immediately to the employee along with next-step expectations.

## Priority Guidance
Assign **P2 High** minimum whenever credentials were entered or a malicious attachment was opened; raise to **P1 Critical** for executive/admin compromise or active tenant-wide campaign.

## Related Documents
- `Suspicious_Sign_In_and_Account_Takeover.md`
- `Compromised_or_Hacked_Device_Runbook.md`
- `Security_Incident_Reporting_Standard.md`
