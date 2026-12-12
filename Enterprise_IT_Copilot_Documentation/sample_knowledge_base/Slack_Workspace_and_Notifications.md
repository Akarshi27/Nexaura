# Slack Workspace, Sign-In, and Notification Guide

**Category:** software | **Owner:** Enterprise Applications | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers Slack desktop launch failures, workspace SSO session expiration, missing desktop push notifications, audio huddle device selection issues, and corrupted local Electron cache. Employees can always use Slack in an approved browser as a temporary workaround while desktop client recovery runs.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Slack displays a blank white/gray screen on startup.
- Slack signs out unexpectedly or fails to redirect back from corporate SSO.
- Channel messages arrive with no desktop badge or sound alert.

**Common user phrasings:**
- "Slack won't load and only shows a blank screen."
- "I am not getting Slack notifications on my laptop."
- "Slack keeps kicking me out of the workspace."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID?
2. Does Slack work in a web browser at `northstar.slack.com` (fictional demo URL)?
3. Are OS Focus/Do Not Disturb modes enabled?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated Slack diagnostics
Execute `check_software_catalogue_approval`, `check_application_status`, and `check_application_logs` for `Slack` and the device ID.

**Expected result:** Confirms approval and identifies process hang or cache lock.

### Step 2: Propose approved cache clear or restart
If unhealthy, request approval for `clear_application_cache` or `restart_application_service` and run post-action verification.

**Expected result:** Verification confirms Slack process is healthy.

### Step 3: Verify OS notification and Focus settings
If messages arrive without alerts, ask the user to verify OS Focus Assist / Do Not Disturb is off and Slack notifications are allowed.

**Expected result:** Desktop notifications appear promptly.

## Diagnostic Evidence and Simulation Boundary
Application troubleshooting relies on simulated catalogue verification (`check_software_catalogue_approval`), process health (`check_application_status`), and log inspection (`check_application_logs`). NEXAURA never installs, uninstalls, or patches real binaries on an employee laptop. Approved self-service remediations (`clear_application_cache` and `restart_application_service`) require explicit user approval and mandatory post-action verification.

## When to Escalate
Escalate to the **Enterprise Applications** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- User is missing access to a private or department Slack workspace (entitlement/access issue).
- SSO redirect fails with a directory error.

## Post-Resolution Verification Checklist
1. Verify the requested application is listed in Northstar's approved software catalogue before proposing any action.
2. Confirm whether the web client (Outlook Web, Teams Web, Slack Web) provides an immediate temporary workaround.
3. Capture exact error codes (`ERR_CACHE_LOCK`, `ERR_PROC_HANG`) and simulated log summaries on escalated tickets.
4. Never suggest running unverified third-party scripts, disabling OS gatekeepers, or bypassing MDM app controls.

## Priority Guidance
Assign **P3** for single-client Slack issues and **P2** if SSO blocks workspace login entirely.

## Related Documents
- `Single_Sign_On_SSO_Login_Errors.md`
- `Application_Crashes_and_Cache_Corruption.md`
- `Software_Installation_Policy.md`
