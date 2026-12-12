# Keyboard and Touchpad Troubleshooting Guide

**Category:** hardware | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers unresponsive built-in keyboards, erratic touchpad cursor jumps, accidental touchpad disable keys, and Bluetooth/USB external keyboard pairing.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Built-in laptop keys produce wrong characters, repeat continuously, or stop responding.
- Touchpad stops moving the cursor while an external mouse still works.
- External Bluetooth keyboard disconnects after waking from sleep.

**Common user phrasings:**
- "My laptop touchpad stopped working suddenly."
- "Some keys on my keyboard aren't typing or keep repeating."
- "My wireless keyboard won't pair with my laptop."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID?
2. Is the issue with the built-in keyboard/touchpad or an external USB/Bluetooth accessory?
3. Was any liquid spilled near the keyboard recently?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Check touchpad lock toggle and OS settings
Many corporate laptops have a function key (`Fn` + Touchpad icon) or setting that disables the touchpad when an external mouse is attached. Verify that toggle is enabled.

**Expected result:** Touchpad responds to tap and scroll gestures.

### Step 2: Run simulated device health check
Run `check_device_health` on the device ID to check input controller health.

**Expected result:** Controller check confirms `passed` or flags a hardware fault.

### Step 3: Test USB keyboard or re-pair Bluetooth
For external keyboards, replace batteries/recharge, remove the Bluetooth pairing, and re-pair; for built-in key issues, plug in a USB keyboard temporarily to confirm OS vs physical keyswitch failure.

**Expected result:** User regains input capability while confirming whether physical keyboard replacement is needed.

## Diagnostic Evidence and Simulation Boundary
Hardware and peripheral checks in NEXAURA execute against simulated endpoint telemetry (`check_device_health`, `check_camera_mic_permissions`, `check_printer_queue_status`, `check_battery_power_status`). NEXAURA never inspects physical hardware buses directly, never flashes firmware, and never modifies real OS privacy settings. When a stalled print queue is confirmed on an online simulated printer, `reset_printer_spooler_queue` may be proposed through the approval gate and verified afterward.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Built-in keys fail even in BIOS/pre-boot or after liquid spill.
- Touchpad is physically raised/stuck (check for swollen battery immediately).

## Post-Resolution Verification Checklist
1. Confirm the exact Northstar asset identifier (laptop ID or printer ID) was supplied by the user rather than guessed.
2. Verify physical cables, AC power seating, and bezel camera shutters before scheduling depot repair.
3. Document any visual damage, thermal warnings, or battery swelling immediately in an End User Computing ticket.
4. Confirm the user can print a test page or complete an audio/video loopback check before closing the request.

## Priority Guidance
Assign **P2** if the user has no working input device and cannot type, or **P3** if an external mouse/keyboard works as a temporary workaround.

## Related Documents
- `Battery_Drain_and_Charger_Issues.md`
- `USB_Devices_and_Port_Recognition.md`
- `Device_and_Peripheral_Guide.md`
