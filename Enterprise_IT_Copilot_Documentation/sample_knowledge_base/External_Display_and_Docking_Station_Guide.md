# External Display and USB-C Docking Station Guide

**Category:** hardware | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Resolves external monitor 'No Signal' errors, flickering screens, dual-display detection failures, and USB-C/Thunderbolt docking station disconnects.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- External monitor displays 'No Signal' or enters sleep mode when docked.
- Screen flickers or drops out briefly every few minutes.
- Monitor works via direct HDMI, while the USB-C dock fails to pass video or Ethernet.

**Common user phrasings:**
- "My second monitor isn't detected through the dock."
- "External monitor keeps flickering black when plugged into USB-C."
- "My desk dock charges the laptop but doesn't show the display."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID and are you connecting through a desk dock or directly via HDMI/USB-C?
2. Does the dock's power LED illuminate and do USB peripherals on the dock work?
3. Have you tried unplugging the dock power cable for 30 seconds?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated device health telemetry
Run `check_device_health` for the device ID to confirm no USB/Thunderbolt controller fault is logged.

**Expected result:** Controller health returns `passed`.

### Step 2: Power-cycle the docking station
Instruct the user to unplug the dock from the laptop AND unplug the dock's wall AC brick for 30 seconds, then reconnect power before plugging back into the laptop's Thunderbolt/USB-C port.

**Expected result:** Dock re-enumerates DisplayPort alt-mode and detects connected monitors.

### Step 3: Verify monitor input source and OS display arrangement
Confirm the monitor's physical input button matches the cable (`HDMI 1` vs `DisplayPort`) and check OS Display Settings (`Extend` vs `Duplicate`).

**Expected result:** Both internal and external displays render at native resolution without flicker.

## Diagnostic Evidence and Simulation Boundary
Hardware and peripheral checks in NEXAURA execute against simulated endpoint telemetry (`check_device_health`, `check_camera_mic_permissions`, `check_printer_queue_status`, `check_battery_power_status`). NEXAURA never inspects physical hardware buses directly, never flashes firmware, and never modifies real OS privacy settings. When a stalled print queue is confirmed on an online simulated printer, `reset_printer_spooler_queue` may be proposed through the approval gate and verified afterward.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Simulated telemetry reports `usb_bus: controller_fault`.
- Monitor fails even on a direct HDMI/USB-C cable to a known-good monitor (hardware port defect).

## Post-Resolution Verification Checklist
1. Confirm the exact Northstar asset identifier (laptop ID or printer ID) was supplied by the user rather than guessed.
2. Verify physical cables, AC power seating, and bezel camera shutters before scheduling depot repair.
3. Document any visual damage, thermal warnings, or battery swelling immediately in an End User Computing ticket.
4. Confirm the user can print a test page or complete an audio/video loopback check before closing the request.

## Priority Guidance
Assign **P3** when the laptop screen still works, or **P2** if the built-in display is broken and external output is the only screen.

## Related Documents
- `USB_Devices_and_Port_Recognition.md`
- `Device_and_Peripheral_Guide.md`
- `Battery_Drain_and_Charger_Issues.md`
