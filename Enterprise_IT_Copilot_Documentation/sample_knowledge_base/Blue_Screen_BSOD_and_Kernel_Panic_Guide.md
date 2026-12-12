# Blue Screen (BSOD) and Kernel Panic Troubleshooting Guide

**Category:** software | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers unexpected OS crashes (Windows Blue Screen of Death stop codes and macOS kernel panics), crash dump capture, and distinguishing driver conflicts from hardware defects.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Windows displays a blue screen with a stop code (`CRITICAL_PROCESS_DIED`, `DRIVER_IRQL_NOT_LESS_OR_EQUAL`, `VIDEO_TDR_FAILURE`) and restarts.
- macOS freezes, reboots, and displays 'Your computer restarted because of a problem'.
- Crashes happen repeatedly when plugging in a dock or resuming from sleep.

**Common user phrasings:**
- "I just got a blue screen on my laptop."
- "My computer crashed with a stop code and restarted itself."
- "My Mac keeps having a kernel panic when I plug in my monitor."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID?
2. What exact stop code or error text appeared on the crash screen?
3. Was a new dock, driver, or OS update installed right before the crashes began?
4. How many times has the crash occurred in the last 24 hours?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated device health check
Once the laptop boots back up, run `check_device_health` on the device ID to screen for hardware/USB controller faults.

**Expected result:** Identifies whether hardware telemetry passes or reports a controller fault.

### Step 2: Disconnect non-essential peripherals to isolate driver triggers
If crashes happen when docking, ask the user to run on laptop-only for a test period or reseat the dock cable.

**Expected result:** Stops peripheral-triggered crashes and isolates the faulty dock/driver.

### Step 3: Escalate repeated BSOD/kernel panics with stop code
Never recommend disabling security drivers or editing system registry blindly. Escalate repeated crashes to End User Computing with the exact stop code and frequency.

**Expected result:** Engineer schedules driver rollback, BIOS update, or hardware replacement.

## Diagnostic Evidence and Simulation Boundary
Application troubleshooting relies on simulated catalogue verification (`check_software_catalogue_approval`), process health (`check_application_status`), and log inspection (`check_application_logs`). NEXAURA never installs, uninstalls, or patches real binaries on an employee laptop. Approved self-service remediations (`clear_application_cache` and `restart_application_service`) require explicit user approval and mandatory post-action verification.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Two or more BSODs or kernel panics within 48 hours.
- Device gets stuck in an unbootable crash loop.
- Simulated hardware telemetry fails.

## Post-Resolution Verification Checklist
1. Verify the requested application is listed in Northstar's approved software catalogue before proposing any action.
2. Confirm whether the web client (Outlook Web, Teams Web, Slack Web) provides an immediate temporary workaround.
3. Capture exact error codes (`ERR_CACHE_LOCK`, `ERR_PROC_HANG`) and simulated log summaries on escalated tickets.
4. Never suggest running unverified third-party scripts, disabling OS gatekeepers, or bypassing MDM app controls.

## Priority Guidance
Assign **P2 High** if repeated crashes prevent reliable work or cause data loss; **P3** for a single isolated crash that recovered cleanly.

## Related Documents
- `Laptop_Not_Starting_and_Boot_Failure.md`
- `External_Display_and_Docking_Station_Guide.md`
- `OS_and_Application_Updates_Policy.md`
