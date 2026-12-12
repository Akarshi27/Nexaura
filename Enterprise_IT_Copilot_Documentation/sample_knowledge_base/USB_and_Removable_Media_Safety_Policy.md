# USB and Removable Media Safety Policy

**Category:** security | **Owner:** Security Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Establishes Northstar's safety rules prohibiting unknown or unencrypted USB flash drives, charging cables from untrusted public kiosks, and unauthorized external storage.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Employee found an unlabeled USB drive in the parking lot or lobby and asks whether to plug it in.
- User needs to transfer large files to an external partner and considers using a thumb drive.
- Endpoint policy blocks an unencrypted external hard drive.

**Common user phrasings:**
- "I found a USB stick outside the office, should I plug it in to see whose it is?"
- "Can I copy project files to my personal USB drive?"
- "Why is my external USB drive blocked on my work laptop?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Was the USB drive already plugged into a Northstar computer, or are you asking before plugging it in?
2. If you need to share large files legitimately, who is the authorized recipient?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Never plug in found or unknown USB devices
Instruct the user NEVER to insert found, gifted, or unverified USB drives or untrusted public USB charging cables into any corporate laptop (potential BadUSB or malware drop).

**Expected result:** Prevents hardware/malware injection.

### Step 2: Treat already-inserted unknown USBs as a security incident
If an unknown USB drive was already plugged in, immediately disconnect the laptop from Wi-Fi/VPN, leave the drive untouched for Security Operations, and escalate at P2.

**Expected result:** Potential infection is contained immediately.

### Step 3: Use approved encrypted cloud sharing instead of personal USBs
For legitimate file transfers, direct employees to approved corporate cloud drive sharing with authenticated external access rather than personal USB media.

**Expected result:** Data stays encrypted and audited.

## Diagnostic Evidence and Simulation Boundary
Security incidents are never downgraded below P2 and are never auto-remediated or merged into general support tickets. NEXAURA must immediately provide safe containment instructions grounded in approved Security Operations playbooks and open a dedicated escalated ticket in the Security Operations queue. Do not ask the user to wait for clarification before issuing containment steps or creating the Security Operations ticket.

## When to Escalate
Escalate to the **Security Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Any unknown or suspicious USB drive already inserted into a corporate device (escalate to Security Operations immediately).
- Business exception requiring an encrypted corporate-issued USB drive.

## Post-Resolution Verification Checklist
1. Confirm network isolation (Wi-Fi, Ethernet, VPN disconnected) for any suspected endpoint compromise or malware.
2. Confirm forensic preservation: no deleted files, no cleared browser logs, and no unapproved disk wipes.
3. Confirm credential hygiene: no passwords, PINs, or MFA codes entered on suspect devices or pasted into chat.
4. Verify the Security Operations ticket ID is displayed immediately to the employee along with next-step expectations.

## Priority Guidance
Assign **P4** for policy questions before plugging in; **P2 High (Security)** if an unknown/malicious USB was already inserted.

## Related Documents
- `USB_Devices_and_Port_Recognition.md`
- `Malware_and_Suspicious_Software_Response.md`
- `Acceptable_Use_of_IT_Resources_Policy.md`
