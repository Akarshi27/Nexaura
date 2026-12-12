# Laptop Overheating, Thermal Throttling, and Fan Noise Guide

**Category:** hardware | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Helps resolve excessive fan noise, hot palm rests, thermal CPU throttling, and sudden thermal shutdowns on Northstar laptops.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Fans run at maximum speed continuously even when only a browser is open.
- Laptop underside or keyboard becomes painfully hot to touch.
- System stutters heavily during Teams video + screen share due to thermal throttling.

**Common user phrasings:**
- "My laptop is burning hot and the fan sounds like a jet engine."
- "Laptop keeps shutting down because it overheats."
- "Whenever I join a Teams call my laptop gets super hot and lags."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID?
2. Is the laptop sitting on a soft surface (bed, couch, pillow) blocking intake vents, or on a hard desk?
3. Are heavy background tasks (builds, VMs, or 40+ browser tabs) running?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated device health telemetry
Run `check_device_health` on the device ID to review `thermal_status` and controller telemetry.

**Expected result:** Confirms whether thermal sensors report normal or fault status.

### Step 2: Restore airflow and inspect vents
Instruct the user to place the laptop on a flat hard surface, keep rear hinge vents unobstructed, and ensure lid-closed dock operation uses adequate vertical airflow.

**Expected result:** Ventilation clears and fan RPM begins dropping within 3-5 minutes.

### Step 3: Identify runaway CPU processes
Guide the user to check Task Manager / Activity Monitor for runaway browser tabs, indexing loops, or stuck updaters and close unnecessary processes.

**Expected result:** CPU load drops below 30% and system responsiveness returns.

## Diagnostic Evidence and Simulation Boundary
Hardware and peripheral checks in NEXAURA execute against simulated endpoint telemetry (`check_device_health`, `check_camera_mic_permissions`, `check_printer_queue_status`, `check_battery_power_status`). NEXAURA never inspects physical hardware buses directly, never flashes firmware, and never modifies real OS privacy settings. When a stalled print queue is confirmed on an online simulated printer, `reset_printer_spooler_queue` may be proposed through the approval gate and verified afterward.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Thermal shutdowns persist on a flat desk with low CPU usage.
- Fan makes grinding/clicking noises or fails to spin at all.
- Simulated telemetry indicates a hardware fault.

## Post-Resolution Verification Checklist
1. Confirm the exact Northstar asset identifier (laptop ID or printer ID) was supplied by the user rather than guessed.
2. Verify physical cables, AC power seating, and bezel camera shutters before scheduling depot repair.
3. Document any visual damage, thermal warnings, or battery swelling immediately in an End User Computing ticket.
4. Confirm the user can print a test page or complete an audio/video loopback check before closing the request.

## Priority Guidance
Assign **P2** if thermal shutdowns interrupt active work repeatedly, and **P3** for loud fan noise without shutdowns.

## Related Documents
- `Slow_Laptop_Performance_and_Memory.md`
- `Battery_Drain_and_Charger_Issues.md`
- `Microsoft_Teams_Meetings_and_Login.md`
