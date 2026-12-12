# Compromised or Hacked Device Immediate Containment Runbook

**Category:** security | **Owner:** Security Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Critical response runbook for suspected endpoint compromise, unauthorized remote control, unexpected mouse/keyboard activity, or active intrusion on a Northstar laptop or workstation.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Cursor moves on its own, unknown terminal windows flash, or unfamiliar software installs unprompted.
- Endpoint security tool alerts on active command-and-control or privilege escalation.
- Employee suspects their laptop or system has been hacked.

**Common user phrasings:**
- "My laptop got hacked!"
- "My system got hacked and weird windows are popping up."
- "Someone is controlling my computer remotely and I didn't allow it."
- "I think my workstation is compromised."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Do NOT wait for clarification before giving containment instructions. After delivering containment steps and opening the ticket, note device ID, time noticed, and whether any credentials were entered.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Disconnect from all networks immediately
Instruct the employee to immediately disconnect the device from Wi-Fi, unplug any Ethernet cable, and disconnect VPN so an attacker cannot exfiltrate data or spread laterally.

**Expected result:** Device is network-isolated within seconds.

### Step 2: Preserve evidence — do NOT delete or wipe anything
Instruct the employee NOT to delete suspicious files, clear browser history, uninstall unknown programs, or reboot/wipe the disk, as forensic logs are needed by Security Operations.

**Expected result:** Volatile and disk forensic artifacts remain intact.

### Step 3: Do NOT enter any passwords or MFA codes
Instruct the employee not to type passwords, PINs, or MFA codes on the suspected device, and to use a separate clean phone/device if calling Security Operations.

**Expected result:** Prevents keylogger/infostealer capture of fresh credentials.

### Step 4: Escalate immediately to Security Operations (P1/P2)
Always create an escalated ticket in the **Security Operations** queue with priority **P1** or **P2** immediately—never merge into another ticket and never only ask for clarification.

**Expected result:** Ticket ID is returned immediately alongside containment steps.

## Diagnostic Evidence and Simulation Boundary
Security incidents are never downgraded below P2 and are never auto-remediated or merged into general support tickets. NEXAURA must immediately provide safe containment instructions grounded in approved Security Operations playbooks and open a dedicated escalated ticket in the Security Operations queue. Do not ask the user to wait for clarification before issuing containment steps or creating the Security Operations ticket.

## When to Escalate
Escalate to the **Security Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Always escalate every suspected compromise immediately to Security Operations at P1 or P2.

## Post-Resolution Verification Checklist
1. Confirm network isolation (Wi-Fi, Ethernet, VPN disconnected) for any suspected endpoint compromise or malware.
2. Confirm forensic preservation: no deleted files, no cleared browser logs, and no unapproved disk wipes.
3. Confirm credential hygiene: no passwords, PINs, or MFA codes entered on suspect devices or pasted into chat.
4. Verify the Security Operations ticket ID is displayed immediately to the employee along with next-step expectations.

## Priority Guidance
Assign **P1 Critical** if active lateral spread, ransomware, or production/multi-user impact is suspected; **P2 High** minimum for any isolated suspected device compromise.

## Related Documents
- `Ransomware_Emergency_Containment_Playbook.md`
- `Malware_and_Suspicious_Software_Response.md`
- `Security_Incident_Reporting_Standard.md`
