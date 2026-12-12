# USB Devices, Hubs, and Port Recognition Guide

**Category:** hardware | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers unrecognized USB-A/USB-C peripherals (mice, headsets, smartcards, docks) while distinguishing approved peripherals from restricted USB mass-storage drives.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- USB mouse, headset, or dock receives power but is not recognized by the OS.
- OS displays 'USB device not recognized' or 'Power surge on USB port'.
- USB flash drive mounts as read-only or is blocked by endpoint policy.

**Common user phrasings:**
- "My USB ports stopped recognizing my mouse and headset."
- "Windows says USB device not recognized when I plug in my dock."
- "Why won't my USB thumb drive open on my work laptop?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID and what type of USB device are you plugging in?
2. Does the issue happen in all USB ports on the laptop or only one port / external hub?
3. Is the device a personal/unencrypted USB flash drive?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Check USB storage policy compliance
Remind users that per Northstar USB safety policy, personal or unencrypted USB mass-storage flash drives are blocked automatically to prevent malware and data leaks.

**Expected result:** Policy restriction is clearly distinguished from a hardware fault.

### Step 2: Run simulated device health check
Execute `check_device_health` for the user's device ID to inspect `usb_bus` telemetry.

**Expected result:** Reports `passed` or `usb_bus: controller_fault`.

### Step 3: Test direct port connection without passive hub
Ask the user to bypass unpowered USB splitters and plug the approved peripheral directly into another laptop port.

**Expected result:** Approved peripheral enumerates and functions immediately.

## Diagnostic Evidence and Simulation Boundary
Hardware and peripheral checks in NEXAURA execute against simulated endpoint telemetry (`check_device_health`, `check_camera_mic_permissions`, `check_printer_queue_status`, `check_battery_power_status`). NEXAURA never inspects physical hardware buses directly, never flashes firmware, and never modifies real OS privacy settings. When a stalled print queue is confirmed on an online simulated printer, `reset_printer_spooler_queue` may be proposed through the approval gate and verified afterward.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- `check_device_health` reports `usb_bus: controller_fault`.
- None of the laptop's physical USB ports recognize known-good keyboards or mice.
- Encrypted corporate USB drive fails to unlock for an authorized workflow.

## Post-Resolution Verification Checklist
1. Confirm the exact Northstar asset identifier (laptop ID or printer ID) was supplied by the user rather than guessed.
2. Verify physical cables, AC power seating, and bezel camera shutters before scheduling depot repair.
3. Document any visual damage, thermal warnings, or battery swelling immediately in an End User Computing ticket.
4. Confirm the user can print a test page or complete an audio/video loopback check before closing the request.

## Priority Guidance
Assign **P3** for single-port or hub issues, **P2** if all USB/Thunderbolt ports fail and prevent charging or docking.

## Related Documents
- `External_Display_and_Docking_Station_Guide.md`
- `USB_and_Removable_Media_Safety_Policy.md`
- `Device_and_Peripheral_Guide.md`
