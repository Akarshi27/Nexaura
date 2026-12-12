# Outlook Email, Sync, and Calendar Troubleshooting Guide

**Category:** software | **Owner:** Enterprise Applications | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers Microsoft Outlook desktop launch hangs, 'Disconnected' status bar warnings, stalled Outbox messages, shared mailbox sync delays, and calendar invite errors.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Outlook freezes on the splash screen ('Processing...' or 'Loading profile').
- Bottom status bar shows 'Disconnected' or 'Trying to connect' while webmail works.
- Sent emails sit in the Outbox without delivering.

**Common user phrasings:**
- "Outlook won't open on my laptop."
- "My Outlook says disconnected and isn't receiving new emails."
- "Emails are stuck in my Outbox."
- "My calendar invites aren't syncing in Outlook."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID?
2. Does Outlook Web Access load normally in your browser?
3. Did the issue start after a password change or large attachment send?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Verify Outlook approval and simulated status
Run `check_software_catalogue_approval`, `check_application_status`, and `check_application_logs` for `Outlook` and the user's device ID.

**Expected result:** Identifies whether Outlook is hung (`ERR_PROC_HANG`) or cache-locked (`ERR_CACHE_LOCK`).

### Step 2: Propose approved restart or cache clear
Propose `restart_application_service` or `clear_application_cache` via the approval gate and run post-action verification.

**Expected result:** Verification confirms Outlook process state is `running`.

### Step 3: Verify Work Offline toggle and Outbox oversized attachments
Advise checking Send/Receive -> Work Offline is not enabled and removing any >25 MB attachment stuck in Outbox (suggest sharing via OneDrive link instead).

**Expected result:** Mail flow resumes and Inbox/Calendar synchronize normally.

## Diagnostic Evidence and Simulation Boundary
Application troubleshooting relies on simulated catalogue verification (`check_software_catalogue_approval`), process health (`check_application_status`), and log inspection (`check_application_logs`). NEXAURA never installs, uninstalls, or patches real binaries on an employee laptop. Approved self-service remediations (`clear_application_cache` and `restart_application_service`) require explicit user approval and mandatory post-action verification.

## When to Escalate
Escalate to the **Enterprise Applications** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Outlook profile remains corrupted after cache clear and verification fails.
- Shared mailbox permissions or mail-routing bounces affect external recipients.

## Post-Resolution Verification Checklist
1. Verify the requested application is listed in Northstar's approved software catalogue before proposing any action.
2. Confirm whether the web client (Outlook Web, Teams Web, Slack Web) provides an immediate temporary workaround.
3. Capture exact error codes (`ERR_CACHE_LOCK`, `ERR_PROC_HANG`) and simulated log summaries on escalated tickets.
4. Never suggest running unverified third-party scripts, disabling OS gatekeepers, or bypassing MDM app controls.

## Priority Guidance
Assign **P3** when Outlook Web works as a workaround, and **P2** if email delivery fails across both desktop and web.

## Related Documents
- `Application_Crashes_and_Cache_Corruption.md`
- `Cloud_Drive_OneDrive_Sync_Troubleshooting.md`
- `Single_Sign_On_SSO_Login_Errors.md`
