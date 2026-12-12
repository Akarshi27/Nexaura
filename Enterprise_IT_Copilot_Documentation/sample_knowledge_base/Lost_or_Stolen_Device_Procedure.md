# Lost or Stolen Device Emergency Procedure

**Category:** security | **Owner:** Security Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Immediate response when a corporate laptop, smartphone, hardware security key, or office badge is lost, left unattended in public, or stolen.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Employee cannot locate their Northstar laptop, work phone, or YubiKey/MFA token.
- Device was stolen from a vehicle, bag, hotel, or airport.
- Office building access badge is missing.

**Common user phrasings:**
- "My work laptop was stolen!"
- "I lost my laptop on the train this morning."
- "Someone took my work phone and bag."
- "I can't find my corporate laptop anywhere."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Immediately escalate to Security Operations (P1/P2) and provide containment guidance. Then record device ID, last known location/time, and whether the device was locked/asleep or logged in.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Do not attempt personal recovery if stolen
Advise the employee's personal safety comes first; file a local police report if stolen and obtain the report number for Security Operations.

**Expected result:** Protects employee safety and documents theft.

### Step 2: Revoke sessions and initiate remote lock/wipe via Security Operations
Instruct the user not to share passwords; Security Operations and IAM will immediately revoke SSO/VPN tokens, disable the MFA factor on the missing device, and trigger MDM remote lock/wipe.

**Expected result:** Prevents unauthorized access to corporate data.

### Step 3: Escalate immediately to Security Operations (P1/P2)
Open a **P1** (if unlocked/unencrypted or privileged data) or **P2** ticket in **Security Operations** immediately with the ticket ID.

**Expected result:** Triggers rapid session revocation and MDM wipe.

## Diagnostic Evidence and Simulation Boundary
Security incidents are never downgraded below P2 and are never auto-remediated or merged into general support tickets. NEXAURA must immediately provide safe containment instructions grounded in approved Security Operations playbooks and open a dedicated escalated ticket in the Security Operations queue. Do not ask the user to wait for clarification before issuing containment steps or creating the Security Operations ticket.

## When to Escalate
Escalate to the **Security Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Always escalate immediately to Security Operations for any lost or stolen corporate device, phone, or security token.

## Post-Resolution Verification Checklist
1. Confirm network isolation (Wi-Fi, Ethernet, VPN disconnected) for any suspected endpoint compromise or malware.
2. Confirm forensic preservation: no deleted files, no cleared browser logs, and no unapproved disk wipes.
3. Confirm credential hygiene: no passwords, PINs, or MFA codes entered on suspect devices or pasted into chat.
4. Verify the Security Operations ticket ID is displayed immediately to the employee along with next-step expectations.

## Priority Guidance
Assign **P2 High** minimum for encrypted locked devices, and **P1 Critical** if the device was unlocked, unencrypted, or held sensitive customer/financial data.

## Related Documents
- `Employee_Offboarding_and_Access_Revocation.md`
- `Suspicious_Sign_In_and_Account_Takeover.md`
- `Security_Incident_Reporting_Standard.md`
