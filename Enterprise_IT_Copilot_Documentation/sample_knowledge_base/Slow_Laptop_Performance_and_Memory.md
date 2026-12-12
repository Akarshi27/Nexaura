# Slow Laptop Performance and High Memory/Disk Usage Guide

**Category:** hardware | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers sluggish UI response, freezing cursor, full SSD storage warnings, and high RAM utilization on Northstar endpoints.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Applications take 30+ seconds to switch windows or open files.
- Operating system warns that startup disk space is critically low (<5 GB free).
- Memory pressure stays above 90% with heavy browser and IDE usage.

**Common user phrasings:**
- "My laptop is super slow and freezing every few seconds."
- "Windows says my C drive is almost full."
- "Everything lags whenever I open Outlook and Chrome together."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID?
2. How long has it been since the last full reboot (not sleep/lid close)?
3. How much free disk space remains on the primary drive?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated device health check
Execute `check_device_health` for the user's device ID to check memory and core hardware health.

**Expected result:** Verifies `memory_health: ok` and rules out hardware controller failure.

### Step 2: Check uptime and perform a full restart
If uptime exceeds 7 days, ask the user to save work and perform a full Restart to clear kernel memory leaks and pending update locks.

**Expected result:** System boots cleanly with lower baseline RAM usage.

### Step 3: Verify free disk space (>15 GB recommended)
Advise emptying Trash/Recycle Bin, clearing old installer DMGs/EXEs from Downloads, and ensuring OneDrive Files On-Demand is enabled rather than syncing massive archives locally.

**Expected result:** At least 15-20 GB of free SSD space is restored, resolving swap thrashing.

## Diagnostic Evidence and Simulation Boundary
Hardware and peripheral checks in NEXAURA execute against simulated endpoint telemetry (`check_device_health`, `check_camera_mic_permissions`, `check_printer_queue_status`, `check_battery_power_status`). NEXAURA never inspects physical hardware buses directly, never flashes firmware, and never modifies real OS privacy settings. When a stalled print queue is confirmed on an online simulated printer, `reset_printer_spooler_queue` may be proposed through the approval gate and verified afterward.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Simulated `check_device_health` fails or disk shows SMART errors.
- Laptop remains unusable after reboot with >20 GB free space (possible RAM/SSD upgrade or re-image needed).

## Post-Resolution Verification Checklist
1. Confirm the exact Northstar asset identifier (laptop ID or printer ID) was supplied by the user rather than guessed.
2. Verify physical cables, AC power seating, and bezel camera shutters before scheduling depot repair.
3. Document any visual damage, thermal warnings, or battery swelling immediately in an End User Computing ticket.
4. Confirm the user can print a test page or complete an audio/video loopback check before closing the request.

## Priority Guidance
Assign **P3** for general slowdown or **P2** if severe freezing blocks daily work.

## Related Documents
- `Laptop_Overheating_and_Fan_Noise.md`
- `Enterprise_Browsers_Chrome_and_Edge_Guide.md`
- `Cloud_Drive_OneDrive_Sync_Troubleshooting.md`
