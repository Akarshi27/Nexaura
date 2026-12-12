# Acceptable Use of Corporate IT Resources Policy

**Category:** security | **Owner:** Security Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Summarizes Northstar's acceptable use rules for corporate laptops, directory accounts, corporate Wi-Fi and VPN networks, external generative AI tools, and confidential data privacy. Every employee and contractor agrees to these safeguards during onboarding and annual security awareness training.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Questions about installing personal software, sharing corporate credentials, using personal cloud storage, or pasting confidential data into external tools.

**Common user phrasings:**
- "Can I share my login with a teammate while I'm on vacation?"
- "Is it okay to upload work files to my personal Google Drive?"
- "Can I disable antivirus temporarily so my build runs faster?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Which specific tool, workflow, or data classification are you asking about?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Credential sharing is strictly prohibited
Never share passwords, MFA devices, or personal access codes (`EMP-`, `SUP-`, `ADM-`, `SA-`) with anyone, including managers or IT staff. Use formal access delegation tickets instead.

**Expected result:** Maintains individual accountability and auditability.

### Step 2: Never disable endpoint security controls
Disabling antivirus, EDR, disk encryption, or host firewalls is strictly prohibited. If a legitimate build tool has a false positive, open an IT/Security exclusion ticket.

**Expected result:** Endpoint protection stays continuously active.

### Step 3: Keep corporate data in approved repositories
Never transfer internal or customer files to personal email, personal cloud drives, or unapproved external services.

**Expected result:** Prevents accidental data leakage.

## Diagnostic Evidence and Simulation Boundary
Security incidents are never downgraded below P2 and are never auto-remediated or merged into general support tickets. NEXAURA must immediately provide safe containment instructions grounded in approved Security Operations playbooks and open a dedicated escalated ticket in the Security Operations queue. Do not ask the user to wait for clarification before issuing containment steps or creating the Security Operations ticket.

## When to Escalate
Escalate to the **Security Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Any request for a security exception or exclusion.
- Reports of observed credential sharing or policy bypass.

## Post-Resolution Verification Checklist
1. Confirm network isolation (Wi-Fi, Ethernet, VPN disconnected) for any suspected endpoint compromise or malware.
2. Confirm forensic preservation: no deleted files, no cleared browser logs, and no unapproved disk wipes.
3. Confirm credential hygiene: no passwords, PINs, or MFA codes entered on suspect devices or pasted into chat.
4. Verify the Security Operations ticket ID is displayed immediately to the employee along with next-step expectations.

## Priority Guidance
Assign **P4** for policy clarification; **P2** if an active policy violation exposed data or credentials.

## Related Documents
- `Data_Leak_and_Accidental_Sharing_Response.md`
- `Software_Installation_Policy.md`
- `Security_Incident_Reporting_Standard.md`
