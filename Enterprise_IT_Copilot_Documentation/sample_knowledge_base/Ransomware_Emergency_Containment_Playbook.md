# Ransomware Emergency Containment Playbook

**Category:** security | **Owner:** Security Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
P1 Critical emergency playbook for suspected ransomware: encrypted files, ransom notes (`README_TO_DECRYPT.txt`), mass file renames, or shared cloud drive encryption spikes.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Files suddenly acquire strange extensions (`.locked`, `.enc`, random strings) and will not open.
- A ransom demand text file or wallpaper message appears on screen.
- Cloud drive sync reports thousands of rapid file modifications or deletions.

**Common user phrasings:**
- "All my files got encrypted and there's a ransom note!"
- "Everything on the shared drive has .locked at the end."
- "I think we have a ransomware attack!"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Do NOT delay containment to ask questions. Immediately deliver containment steps, open a P1 Security Operations ticket, and request device ID and affected shared folders.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Sever network and cloud sync connections immediately
Instruct the user to immediately unplug Ethernet, turn off Wi-Fi/airplane mode, and disconnect from VPN and any shared network drives to stop encryption propagation.

**Expected result:** Halt lateral and network-share encryption within seconds.

### Step 2: Do NOT power off forcefully unless instructed, and do NOT delete ransom notes
Leave the device isolated off-network and do not delete encrypted files or ransom notes; never pay a ransom or contact attackers.

**Expected result:** Preserves memory/disk artifacts and encryption indicators.

### Step 3: Alert team members not to open synced folders
Warn colleagues via phone/clean device not to interact with affected shared drives while Security Operations freezes cloud sync snapshots.

**Expected result:** Protects clean cloud backups from overwrite.

### Step 4: Escalate as P1 Critical to Security Operations
Open a **P1 Critical** ticket in **Security Operations** immediately and return the ticket ID.

**Expected result:** Triggers 15-minute SLA emergency incident response.

## Diagnostic Evidence and Simulation Boundary
Security incidents are never downgraded below P2 and are never auto-remediated or merged into general support tickets. NEXAURA must immediately provide safe containment instructions grounded in approved Security Operations playbooks and open a dedicated escalated ticket in the Security Operations queue. Do not ask the user to wait for clarification before issuing containment steps or creating the Security Operations ticket.

## When to Escalate
Escalate to the **Security Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Always escalate immediately as **P1 Critical** to Security Operations.

## Post-Resolution Verification Checklist
1. Confirm network isolation (Wi-Fi, Ethernet, VPN disconnected) for any suspected endpoint compromise or malware.
2. Confirm forensic preservation: no deleted files, no cleared browser logs, and no unapproved disk wipes.
3. Confirm credential hygiene: no passwords, PINs, or MFA codes entered on suspect devices or pasted into chat.
4. Verify the Security Operations ticket ID is displayed immediately to the employee along with next-step expectations.

## Priority Guidance
Always **P1 Critical** due to severe business continuity, data integrity, and lateral propagation risk.

## Related Documents
- `Compromised_or_Hacked_Device_Runbook.md`
- `Cloud_Drive_OneDrive_Sync_Troubleshooting.md`
- `Data_Leak_and_Accidental_Sharing_Response.md`
