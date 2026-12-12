# Software Installation Policy and Approved Catalogue

**Category:** software | **Owner:** IT Governance | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Defines Northstar's software governance rules, the approved self-service catalogue (`Northstar VPN`, `Teams`, `Outlook`, `Slack`, `VS Code`), and how unapproved software requests are reviewed. NEXAURA never installs or uninstalls real software on user computers.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Employee receives 'Administrator privileges required' when attempting to run an installer.
- Application is missing from the Northstar Company Portal / approved software catalogue.
- Approved application fails to launch or throws a startup lock error.

**Common user phrasings:**
- "Can you install Photoshop or Blender on my laptop?"
- "I don't have admin rights to install this app."
- "The approved Northstar VPN application will not open on laptop-042."
- "How do I get new software approved for my team?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is the exact name and version of the application?
2. What is your device ID (for example, `laptop-042`)?
3. What is the business justification if the application is not yet in the approved catalogue?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Check simulated software catalogue approval
Run `check_software_catalogue_approval` with the exact application name provided by the user.

**Expected result:** Confirms whether the app is approved (with latest approved version) or unapproved.

### Step 2: Escalate unapproved software requests for IT Governance review
If `approved: false`, do not attempt automated installation; open a ticket in Enterprise Applications / IT Governance noting business justification.

**Expected result:** Ticket is created cleanly for licensing and security review.

### Step 3: Diagnose approved software launch failures
If `approved: true`, run `check_application_status` and `check_application_logs` for the app and device ID.

**Expected result:** Identifies whether the process is healthy, hung (`ERR_PROC_HANG`), or cache-locked (`ERR_CACHE_LOCK`).

### Step 4: Propose approved restart or cache clear and verify
Propose `clear_application_cache` (for `ERR_CACHE_LOCK`) or `restart_application_service` (for `ERR_PROC_HANG`) through the approval gate, then verify via `check_application_status`.

**Expected result:** Post-action verification confirms `process_state: running`.

## Diagnostic Evidence and Simulation Boundary
Application troubleshooting relies on simulated catalogue verification (`check_software_catalogue_approval`), process health (`check_application_status`), and log inspection (`check_application_logs`). NEXAURA never installs, uninstalls, or patches real binaries on an employee laptop. Approved self-service remediations (`clear_application_cache` and `restart_application_service`) require explicit user approval and mandatory post-action verification.

## When to Escalate
Escalate to the **Enterprise Applications** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Requested application is not in the approved software catalogue.
- Post-action verification after restart or cache clear fails.
- Paid license procurement or manager sign-off is required.

## Post-Resolution Verification Checklist
1. Verify the requested application is listed in Northstar's approved software catalogue before proposing any action.
2. Confirm whether the web client (Outlook Web, Teams Web, Slack Web) provides an immediate temporary workaround.
3. Capture exact error codes (`ERR_CACHE_LOCK`, `ERR_PROC_HANG`) and simulated log summaries on escalated tickets.
4. Never suggest running unverified third-party scripts, disabling OS gatekeepers, or bypassing MDM app controls.

## Priority Guidance
Assign **P4** for new unapproved software requests, **P3** for single-app crash with web alternative, and **P2** if a critical approved work app is unusable.

## Related Documents
- `Application_Crashes_and_Cache_Corruption.md`
- `OS_and_Application_Updates_Policy.md`
- `Access_Requests_and_Entitlement_Approval.md`
