# Enterprise Printer and Print Spooler Troubleshooting Guide

**Category:** hardware | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers Northstar office badge-release printers (such as `printer-3f-west`), stalled print spooler queues, offline print server status, and driver paper-size mismatches.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Document stays in 'Spooling' or 'Error - Printing' status and blocks subsequent jobs.
- Printer touchscreen shows offline, paper jam, or toner empty.
- Badge tap at the print station releases nothing.

**Common user phrasings:**
- "Printer printer-3f-west is stuck and not printing."
- "My print job has been stuck in the queue for 20 minutes."
- "The 3rd floor printer says offline."
- "Nothing comes out when I tap my badge on the printer."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is the exact printer asset ID printed on the front label (for example, `printer-3f-west`)?
2. Is the printer display powered on without paper-jam or toner-empty alerts?
3. Are colleagues able to print to the same printer right now?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Inspect simulated printer queue status
Run `check_printer_queue_status` using the exact `printer_id` reported by the employee.

**Expected result:** Diagnostic indicates whether the printer is online with stalled jobs or completely offline.

### Step 2: Propose approved simulated print spooler reset
If online with `stalled_jobs > 0`, propose `reset_printer_spooler_queue` via the approval gate.

**Expected result:** Once approved and executed, stalled jobs are cleared from the simulated queue.

### Step 3: Verify queue health post-reset
Mandatory post-action verification re-runs `check_printer_queue_status` to confirm `queued_jobs: 0`.

**Expected result:** Verification passes; instruct the user to submit a single test page.

### Step 4: Direct to alternate floor printer if offline
If the printer is physically offline or out of toner/paper, escalate to End User Computing and direct the user to the nearest alternate printer.

**Expected result:** User prints urgently on an adjacent station while facilities/EUC services the offline unit.

## Diagnostic Evidence and Simulation Boundary
Hardware and peripheral checks in NEXAURA execute against simulated endpoint telemetry (`check_device_health`, `check_camera_mic_permissions`, `check_printer_queue_status`, `check_battery_power_status`). NEXAURA never inspects physical hardware buses directly, never flashes firmware, and never modifies real OS privacy settings. When a stalled print queue is confirmed on an online simulated printer, `reset_printer_spooler_queue` may be proposed through the approval gate and verified afterward.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Printer is offline on the print server.
- Hardware jam, fuser error, or toner depletion requires physical service.
- Spooler reset verification fails.

## Post-Resolution Verification Checklist
1. Confirm the exact Northstar asset identifier (laptop ID or printer ID) was supplied by the user rather than guessed.
2. Verify physical cables, AC power seating, and bezel camera shutters before scheduling depot repair.
3. Document any visual damage, thermal warnings, or battery swelling immediately in an End User Computing ticket.
4. Confirm the user can print a test page or complete an audio/video loopback check before closing the request.

## Priority Guidance
Assign **P3** for a single stalled printer when alternate floor printers exist, or **P2** if an entire department's specialized check/label printer is offline.

## Related Documents
- `Device_and_Peripheral_Guide.md`
- `USB_Devices_and_Port_Recognition.md`
