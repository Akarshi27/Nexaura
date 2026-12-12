# Security Incident Reporting Standard

**Category:** security | **Owner:** Security Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Defines what constitutes a reportable security incident at Northstar, mandatory immediate containment principles, zero-blame reporting expectations, and how Security Operations triages P1/P2 escalations.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Suspected hacking, malware, ransomware, credential phishing, lost/stolen devices, data leaks, or suspicious account sign-ins.
- Employee is unsure whether an odd system behavior should be reported to Security.

**Common user phrasings:**
- "How do I report a security incident at Northstar?"
- "I noticed something suspicious on my laptop, should I report it?"
- "Who handles cybersecurity incidents here?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. If an active security event is reported, never delay containment or ticket creation. Immediately provide containment guidance, create a Security Operations ticket, and capture what happened and when.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Report immediately without fear of blame
Northstar enforces a zero-blame security reporting culture. Early reporting of accidental phishing clicks or lost devices drastically limits organizational impact.

**Expected result:** Employees report incidents promptly.

### Step 2: Follow the three golden containment rules
1. Isolate from the network (Wi-Fi/Ethernet/VPN) if device compromise is suspected. 2. Preserve all evidence (do not delete files, emails, or logs). 3. Do not enter passwords or MFA codes on a suspect device.

**Expected result:** Evidence is preserved and lateral spread is blocked.

### Step 3: Route automatically to Security Operations at P1 or P2
All security incidents receive priority P1 or P2 (never downgraded below P2), are never merged into unrelated tickets, and are escalated immediately to human Security Operations engineers.

**Expected result:** Ticket ID is issued immediately with Security Operations ownership.

## Diagnostic Evidence and Simulation Boundary
Security incidents are never downgraded below P2 and are never auto-remediated or merged into general support tickets. NEXAURA must immediately provide safe containment instructions grounded in approved Security Operations playbooks and open a dedicated escalated ticket in the Security Operations queue. Do not ask the user to wait for clarification before issuing containment steps or creating the Security Operations ticket.

## When to Escalate
Escalate to the **Security Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Every suspected or confirmed security incident escalates immediately to Security Operations.

## Post-Resolution Verification Checklist
1. Confirm network isolation (Wi-Fi, Ethernet, VPN disconnected) for any suspected endpoint compromise or malware.
2. Confirm forensic preservation: no deleted files, no cleared browser logs, and no unapproved disk wipes.
3. Confirm credential hygiene: no passwords, PINs, or MFA codes entered on suspect devices or pasted into chat.
4. Verify the Security Operations ticket ID is displayed immediately to the employee along with next-step expectations.

## Priority Guidance
Minimum **P2 High** for isolated incidents; **P1 Critical** for ransomware, active data exfiltration, lost unlocked devices, or multi-user compromises.

## Related Documents
- `Compromised_or_Hacked_Device_Runbook.md`
- `Phishing_Email_and_Credential_Exposure.md`
- `Incident_Priority_Matrix_P1_to_P4.md`
