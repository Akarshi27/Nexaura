# Device and Peripheral Support Guide

**Category:** hardware | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Master hardware and peripheral troubleshooting reference for Northstar-issued laptops, webcams, microphones, enterprise printers, batteries, and USB accessories. All automated telemetry checks run strictly in simulated mode.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Built-in or external camera/microphone fails in conferencing apps.
- Enterprise floor printer shows jobs stuck in queue or reports offline.
- Laptop battery drains unusually fast or fails to recognize the USB-C charger.
- External dock, monitor, or USB peripheral stops responding.

**Common user phrasings:**
- "My laptop hardware or peripheral isn't working."
- "Printer is stuck and won't print my badge or document."
- "My camera or mic isn't working on laptop-042."
- "My laptop battery won't charge."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your Northstar device ID (for example, `laptop-042`) or printer ID (for example, `printer-3f-west`)?
2. Which specific peripheral and application are affected?
3. Did the issue begin after unplugging from a dock, a drop/spill, or an OS update?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated device health telemetry
Execute `check_device_health` with the employee's exact device ID (never invent an ID if missing; ask first).

**Expected result:** Returns hardware thermal, memory, and USB controller status (`passed` or `failed`).

### Step 2: Run targeted subsystem diagnostic
Depending on the symptom, run `check_camera_mic_permissions`, `check_printer_queue_status`, or `check_battery_power_status`.

**Expected result:** Identifies whether the issue is a privacy shutter/permission block, stalled spooler job, offline printer, or degraded battery.

### Step 3: Propose approved simulated spooler reset if printer queue is stalled
When `check_printer_queue_status` finds stalled jobs on an online printer, propose `reset_printer_spooler_queue` and wait for explicit approval.

**Expected result:** After approval and execution, post-action verification confirms `queued_jobs: 0`.

## Diagnostic Evidence and Simulation Boundary
Hardware and peripheral checks in NEXAURA execute against simulated endpoint telemetry (`check_device_health`, `check_camera_mic_permissions`, `check_printer_queue_status`, `check_battery_power_status`). NEXAURA never inspects physical hardware buses directly, never flashes firmware, and never modifies real OS privacy settings. When a stalled print queue is confirmed on an online simulated printer, `reset_printer_spooler_queue` may be proposed through the approval gate and verified afterward.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Simulated `check_device_health` reports a hardware controller fault (`usb_bus: controller_fault`).
- Printer is offline on the print server and unreachable.
- Physical damage, liquid spill, or swollen battery is suspected.

## Post-Resolution Verification Checklist
1. Confirm the exact Northstar asset identifier (laptop ID or printer ID) was supplied by the user rather than guessed.
2. Verify physical cables, AC power seating, and bezel camera shutters before scheduling depot repair.
3. Document any visual damage, thermal warnings, or battery swelling immediately in an End User Computing ticket.
4. Confirm the user can print a test page or complete an audio/video loopback check before closing the request.

## Priority Guidance
Assign **P3** for single peripheral inconvenience with workarounds, **P2** if the employee's primary laptop cannot function or a swollen battery poses safety risk, and **P1** for shared department hardware outages.

## Related Documents
- `Camera_and_Microphone_Permissions_Guide.md`
- `Enterprise_Printer_and_Spooler_Guide.md`
- `Battery_Drain_and_Charger_Issues.md`
