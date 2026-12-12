# Cloud Drive (OneDrive) File Sync Troubleshooting Guide

**Category:** software | **Owner:** Enterprise Applications | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Resolves OneDrive-style corporate cloud sync pauses, 'Sync Pending' loops, file conflict duplicates, local storage exhaustion, and permission errors on shared team folders.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Cloud sync tray icon shows a red X, spinning arrows, or 'Sync paused'.
- Edits made on one device do not appear in the web portal or on colleagues' machines.
- Duplicate conflicted files (`filename-laptop-042.docx`) appear in synced folders.

**Common user phrasings:**
- "My OneDrive isn't syncing my files."
- "Cloud drive icon has a red error and says sync stuck."
- "I saved a file on my laptop but it's not showing up online."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID?
2. What exact error message appears when you click the cloud sync icon?
3. Are your files visible when you sign in to the cloud drive web portal?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Verify files safely via web portal and baseline network
Advise checking the web portal first to confirm whether files are already backed up online, and verify network connectivity if offline.

**Expected result:** Web portal confirms sync direction (upload stuck vs download stuck).

### Step 2: Check filename restrictions and local disk space
Check for invalid characters (`*`, `:`, `?`, `|`), paths exceeding 255 characters, locked open files, or <5 GB free local disk space.

**Expected result:** Renaming invalid paths or freeing space unblocks the sync queue.

### Step 3: Check folder entitlement if syncing a shared team library
If errors occur only on a shared department folder, check resource entitlement via Identity & Access.

**Expected result:** Confirms user holds read/write entitlement on the shared library.

## Diagnostic Evidence and Simulation Boundary
Application troubleshooting relies on simulated catalogue verification (`check_software_catalogue_approval`), process health (`check_application_status`), and log inspection (`check_application_logs`). NEXAURA never installs, uninstalls, or patches real binaries on an employee laptop. Approved self-service remediations (`clear_application_cache` and `restart_application_service`) require explicit user approval and mandatory post-action verification.

## When to Escalate
Escalate to the **Enterprise Applications** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Sync client repeatedly crashes or reports authentication token corruption.
- Shared library permissions are missing or accidentally revoked.
- Suspected mass deletion of synced files (escalate immediately for version restore / security check).

## Post-Resolution Verification Checklist
1. Verify the requested application is listed in Northstar's approved software catalogue before proposing any action.
2. Confirm whether the web client (Outlook Web, Teams Web, Slack Web) provides an immediate temporary workaround.
3. Capture exact error codes (`ERR_CACHE_LOCK`, `ERR_PROC_HANG`) and simulated log summaries on escalated tickets.
4. Never suggest running unverified third-party scripts, disabling OS gatekeepers, or bypassing MDM app controls.

## Priority Guidance
Assign **P3** for single-folder sync delays, **P2** if mass file loss or team-wide sync failure occurs.

## Related Documents
- `Slow_Laptop_Performance_and_Memory.md`
- `Data_Leak_and_Accidental_Sharing_Response.md`
- `Access_Requests_and_Entitlement_Approval.md`
