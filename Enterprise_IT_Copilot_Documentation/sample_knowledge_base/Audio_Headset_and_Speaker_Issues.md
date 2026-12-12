# Audio, Headset, and Speaker Troubleshooting Guide

**Category:** hardware | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers missing audio output, Bluetooth headset one-way audio, wrong default playback device after undocking, and echo/feedback in conferencing apps.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- No sound from laptop speakers or wired/Bluetooth headset.
- Audio plays through a disconnected monitor HDMI output instead of headphones.
- Bluetooth headset connects for music (`Stereo`) but drops audio when joining a Teams call (`Hands-Free AG Audio`).

**Common user phrasings:**
- "I can't hear anyone on my Teams call."
- "My Bluetooth headphones connect but no sound comes out in meetings."
- "Audio stopped working after I unplugged from my monitor."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID and which application are you using?
2. Are you using built-in speakers, a 3.5mm/USB headset, or Bluetooth headphones?
3. Did you recently disconnect from an external monitor or docking station?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated hardware and permission checks
Execute `check_device_health` and `check_camera_mic_permissions` for the device ID and app.

**Expected result:** Telemetry confirms hardware detection and flags any app permission block.

### Step 2: Select the correct output and input device
Guide the user to open OS Sound Settings and the app's Audio Settings, switching output away from `DisplayPort/HDMI Audio` to `Internal Speakers` or the USB/Bluetooth headset.

**Expected result:** Test chime plays clearly through the selected device.

### Step 3: Check headset inline mute switch and Bluetooth profile
Verify physical inline mute buttons on USB dongles/cables and ensure Bluetooth headsets are not simultaneously paired to a nearby mobile phone.

**Expected result:** Audio and microphone input bars move cleanly in the app's test call.

## Diagnostic Evidence and Simulation Boundary
Hardware and peripheral checks in NEXAURA execute against simulated endpoint telemetry (`check_device_health`, `check_camera_mic_permissions`, `check_printer_queue_status`, `check_battery_power_status`). NEXAURA never inspects physical hardware buses directly, never flashes firmware, and never modifies real OS privacy settings. When a stalled print queue is confirmed on an online simulated printer, `reset_printer_spooler_queue` may be proposed through the approval gate and verified afterward.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Audio device shows 'No Output Devices Found' even after restart.
- Policy blocks audio permissions (`app_permission: denied`).

## Post-Resolution Verification Checklist
1. Confirm the exact Northstar asset identifier (laptop ID or printer ID) was supplied by the user rather than guessed.
2. Verify physical cables, AC power seating, and bezel camera shutters before scheduling depot repair.
3. Document any visual damage, thermal warnings, or battery swelling immediately in an End User Computing ticket.
4. Confirm the user can print a test page or complete an audio/video loopback check before closing the request.

## Priority Guidance
Assign **P3** for standard headset/output switching, or **P2** if all audio hardware fails prior to mandatory meetings.

## Related Documents
- `Camera_and_Microphone_Permissions_Guide.md`
- `External_Display_and_Docking_Station_Guide.md`
- `Microsoft_Teams_Meetings_and_Login.md`
