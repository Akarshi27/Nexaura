# Suspicious Sign-In and Account Takeover Response Guide

**Category:** security | **Owner:** Security Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Responds to unrecognized MFA push prompts, impossible-travel login alerts, unfamiliar inbox forwarding rules, or suspected corporate account takeover.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- User receives repeated unexpected MFA approval prompts while not signing in.
- Security alert reports a sign-in from an unfamiliar country, IP, or device.
- Sent folder shows emails the employee did not write, or unknown inbox rules appear.

**Common user phrasings:**
- "I keep getting MFA prompts that I didn't trigger!"
- "I got an email saying someone logged into my account from another country."
- "My email is sending spam messages I didn't write."
- "Someone else might be inside my work account."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Escalate immediately to Security Operations (P1/P2) with containment steps. Note whether any MFA prompt was accidentally approved.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Deny all unrecognized MFA prompts immediately
Instruct the user NEVER to approve unexpected MFA prompts (even if bombarded repeatedly—MFA fatigue attack) and not to share any codes.

**Expected result:** Blocks attacker session establishment.

### Step 2: Do not delete inbox rules or sent items yet
Advise leaving suspicious inbox rules or sent emails intact for forensic review while avoiding untrusted links.

**Expected result:** Preserves attack timeline for Security Operations.

### Step 3: Escalate immediately to Security Operations (P1/P2)
Create an escalated ticket in **Security Operations** immediately with the ticket ID so SecOps/IAM can revoke all active refresh tokens, reset credentials out-of-band, and audit mailbox forwarding.

**Expected result:** Active attacker sessions are terminated.

## Diagnostic Evidence and Simulation Boundary
Security incidents are never downgraded below P2 and are never auto-remediated or merged into general support tickets. NEXAURA must immediately provide safe containment instructions grounded in approved Security Operations playbooks and open a dedicated escalated ticket in the Security Operations queue. Do not ask the user to wait for clarification before issuing containment steps or creating the Security Operations ticket.

## When to Escalate
Escalate to the **Security Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Always escalate immediately to Security Operations whenever unauthorized sign-ins or MFA fatigue attacks occur.

## Post-Resolution Verification Checklist
1. Confirm network isolation (Wi-Fi, Ethernet, VPN disconnected) for any suspected endpoint compromise or malware.
2. Confirm forensic preservation: no deleted files, no cleared browser logs, and no unapproved disk wipes.
3. Confirm credential hygiene: no passwords, PINs, or MFA codes entered on suspect devices or pasted into chat.
4. Verify the Security Operations ticket ID is displayed immediately to the employee along with next-step expectations.

## Priority Guidance
Assign **P1 Critical** if the user approved an unrecognized MFA prompt or unauthorized emails/changes occurred; **P2 High** for blocked/unapproved suspicious sign-in attempts.

## Related Documents
- `Phishing_Email_and_Credential_Exposure.md`
- `MFA_Enrollment_and_Authenticator_Guide.md`
- `Locked_Account_Recovery_Runbook.md`
