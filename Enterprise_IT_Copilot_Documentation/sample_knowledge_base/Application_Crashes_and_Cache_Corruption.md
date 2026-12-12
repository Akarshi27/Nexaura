# Application Crashes and Cache Corruption Runbook

**Category:** software | **Owner:** Enterprise Applications | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Provides standardized remediation for approved desktop applications (`Northstar VPN`, `Teams`, `Outlook`, `Slack`, `VS Code`) that crash on startup, freeze in background processes, fail to release lockfiles after an abrupt shutdown, or stall due to corrupt local cache files. Never install unapproved third-party cleaners.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Application closes immediately after clicking its icon with no error dialog.
- App icon bounces or hangs in Task Manager as 'Not Responding'.
- Diagnostic logs report `ERR_CACHE_LOCK` or `ERR_PROC_HANG`.

**Common user phrasings:**
- "My app crashes every time I try to open it."
- "Teams or Outlook is frozen and won't respond."
- "Northstar VPN won't launch at all on my laptop."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Which exact application is crashing or failing to launch?
2. What is your device ID (for example, `laptop-042`)?
3. Did the crash begin after an abrupt shutdown or application update?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Verify catalogue approval and simulated app status
Run `check_software_catalogue_approval`, `check_application_status`, and `check_application_logs` using the exact app name and device ID.

**Expected result:** Identifies `ERR_CACHE_LOCK` or `ERR_PROC_HANG` in simulated logs.

### Step 2: Propose approved simulated remediation
Propose `clear_application_cache` when `ERR_CACHE_LOCK` is detected, or `restart_application_service` for `ERR_PROC_HANG`. Require explicit user approval.

**Expected result:** User approves the bounded simulated action.

### Step 3: Execute mandatory verification
Post-action verification automatically invokes `check_application_status`.

**Expected result:** Verification returns `passed` (`process_state: running`).

## Diagnostic Evidence and Simulation Boundary
Application troubleshooting relies on simulated catalogue verification (`check_software_catalogue_approval`), process health (`check_application_status`), and log inspection (`check_application_logs`). NEXAURA never installs, uninstalls, or patches real binaries on an employee laptop. Approved self-service remediations (`clear_application_cache` and `restart_application_service`) require explicit user approval and mandatory post-action verification.

## When to Escalate
Escalate to the **Enterprise Applications** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Verification fails after cache clear or service restart.
- Application is not in the approved catalogue.
- Repeated crashes persist across multiple approved apps (check OS/hardware health).

## Post-Resolution Verification Checklist
1. Verify the requested application is listed in Northstar's approved software catalogue before proposing any action.
2. Confirm whether the web client (Outlook Web, Teams Web, Slack Web) provides an immediate temporary workaround.
3. Capture exact error codes (`ERR_CACHE_LOCK`, `ERR_PROC_HANG`) and simulated log summaries on escalated tickets.
4. Never suggest running unverified third-party scripts, disabling OS gatekeepers, or bypassing MDM app controls.

## Priority Guidance
Assign **P3** when a web version exists and **P2** when the employee is completely blocked.

## Related Documents
- `Software_Installation_Policy.md`
- `Blue_Screen_BSOD_and_Kernel_Panic_Guide.md`
- `Microsoft_Teams_Meetings_and_Login.md`
