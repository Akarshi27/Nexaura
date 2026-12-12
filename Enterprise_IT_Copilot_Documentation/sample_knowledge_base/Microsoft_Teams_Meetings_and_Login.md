# Microsoft Teams Meetings, Login, and Cache Guide

**Category:** software | **Owner:** Enterprise Applications | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers Microsoft Teams desktop crashes, sign-in loops, missing calendar tab, screen-sharing freezes, and Teams client cache corruption.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Teams fails to open, gets stuck on 'Loading Microsoft Teams', or loops back to sign-in.
- Screen sharing freezes or shows a blank frame during meetings.
- Teams chat messages lag several minutes behind.

**Common user phrasings:**
- "Microsoft Teams crashes whenever I try to open it."
- "Teams keeps asking me to sign in over and over."
- "I can't share my screen in Teams."
- "Teams is stuck on loading."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID?
2. Is this happening in the Teams desktop app or in Teams on the web?
3. If this is a camera, mic, or speaker issue during a call, please mention that so we check hardware permissions.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Check simulated Teams status and logs
Run `check_software_catalogue_approval`, `check_application_status`, and `check_application_logs` for `Teams` and the device ID.

**Expected result:** Identifies hung service (`ERR_PROC_HANG`) or corrupted cache (`ERR_CACHE_LOCK`).

### Step 2: Propose approved simulated service restart or cache clear
Submit the appropriate remediation (`clear_application_cache` or `restart_application_service`) for explicit user approval, then run verification.

**Expected result:** Verification confirms Teams is running cleanly.

### Step 3: Use Teams Web as immediate meeting bridge
If an urgent meeting starts within 5 minutes, advise joining via Chrome/Edge Teams Web while client recovery completes.

**Expected result:** User joins the meeting without delay.

## Diagnostic Evidence and Simulation Boundary
Application troubleshooting relies on simulated catalogue verification (`check_software_catalogue_approval`), process health (`check_application_status`), and log inspection (`check_application_logs`). NEXAURA never installs, uninstalls, or patches real binaries on an employee laptop. Approved self-service remediations (`clear_application_cache` and `restart_application_service`) require explicit user approval and mandatory post-action verification.

## When to Escalate
Escalate to the **Enterprise Applications** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Teams login fails with an SSO or conditional access error code across both desktop and web.
- Post-action verification fails.

## Post-Resolution Verification Checklist
1. Verify the requested application is listed in Northstar's approved software catalogue before proposing any action.
2. Confirm whether the web client (Outlook Web, Teams Web, Slack Web) provides an immediate temporary workaround.
3. Capture exact error codes (`ERR_CACHE_LOCK`, `ERR_PROC_HANG`) and simulated log summaries on escalated tickets.
4. Never suggest running unverified third-party scripts, disabling OS gatekeepers, or bypassing MDM app controls.

## Priority Guidance
Assign **P3** when Teams Web works, **P2** if both desktop and web fail for a user, and **P1** for a tenant-wide Teams outage.

## Related Documents
- `Camera_and_Microphone_Permissions_Guide.md`
- `Audio_Headset_and_Speaker_Issues.md`
- `Application_Crashes_and_Cache_Corruption.md`
