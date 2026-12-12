# OS and Application Updates Policy and Troubleshooting

**Category:** software | **Owner:** IT Governance | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Explains Northstar's mandatory patching cadence (critical security updates within 72 hours, standard monthly updates within 14 days) and how to resolve stuck or failed update restarts.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- OS prompts repeatedly for a mandatory reboot with a countdown deadline.
- Software update stalls at a fixed percentage or rolls back with an error code.
- Applications warn that the client version is out of date and blocked from connecting.

**Common user phrasings:**
- "My laptop keeps telling me I have to restart for updates."
- "Windows update failed and rolled back."
- "Northstar VPN says my client version is too old."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID?
2. Which OS or application update is failing, and what exact error code appears?
3. Do you have at least 15 GB of free disk space and AC power connected?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Check catalogue latest version and simulated app status
For managed apps, run `check_software_catalogue_approval` to confirm the latest approved version and check `check_device_health` on the device ID.

**Expected result:** Confirms target version and healthy storage/power baseline.

### Step 2: Ensure AC power, free disk space, and full reboot
Advise connecting AC power, verifying >15 GB free space, and completing pending restarts outside active meetings.

**Expected result:** Pending update completes cleanly on reboot.

### Step 3: Never disable automatic security patching
Remind users that pausing or disabling mandatory security updates violates Northstar IT policy.

**Expected result:** Compliance posture is preserved.

## Diagnostic Evidence and Simulation Boundary
Application troubleshooting relies on simulated catalogue verification (`check_software_catalogue_approval`), process health (`check_application_status`), and log inspection (`check_application_logs`). NEXAURA never installs, uninstalls, or patches real binaries on an employee laptop. Approved self-service remediations (`clear_application_cache` and `restart_application_service`) require explicit user approval and mandatory post-action verification.

## When to Escalate
Escalate to the **Enterprise Applications** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- OS feature or security update repeatedly fails and rolls back after 2 attempts.
- MDM fails to push an updated version of a required corporate application.

## Post-Resolution Verification Checklist
1. Verify the requested application is listed in Northstar's approved software catalogue before proposing any action.
2. Confirm whether the web client (Outlook Web, Teams Web, Slack Web) provides an immediate temporary workaround.
3. Capture exact error codes (`ERR_CACHE_LOCK`, `ERR_PROC_HANG`) and simulated log summaries on escalated tickets.
4. Never suggest running unverified third-party scripts, disabling OS gatekeepers, or bypassing MDM app controls.

## Priority Guidance
Assign **P3** for stalled optional updates and **P2** if an outdated/broken update blocks VPN or SSO access.

## Related Documents
- `Software_Installation_Policy.md`
- `Slow_Laptop_Performance_and_Memory.md`
- `Blue_Screen_BSOD_and_Kernel_Panic_Guide.md`
