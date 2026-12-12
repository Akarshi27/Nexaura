# Camera and Microphone Permissions Troubleshooting Guide

**Category:** hardware | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Diagnoses webcam 'camera not detected' errors, black video previews, muted microphones, physical privacy shutters, and OS privacy policy denials in Teams, Zoom, and browsers.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Teams or Zoom displays 'No camera found' or shows a solid black square.
- Others cannot hear the user even though the in-app mic button looks unmuted.
- OS privacy policy blocks camera/microphone access for a specific application.

**Common user phrasings:**
- "My laptop camera is not detected in Teams on laptop-042."
- "People on Teams can't hear my mic at all."
- "My webcam just shows a black screen during meetings."
- "Browser says permission denied when I try to turn on my camera."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID (for example, `laptop-042`)?
2. Which application is affected (Teams, Zoom, Chrome, Edge, or Slack)?
3. Is the physical sliding privacy shutter above the screen open?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated device health and permission diagnostics
Run `check_device_health` and `check_camera_mic_permissions` for the reported device ID and application.

**Expected result:** Diagnostic reports whether the hardware is detected and whether `app_permission` is `prompt_needed` or `denied` by OS policy.

### Step 2: Check physical camera shutter and mic mute key
Ask the user to inspect the sliding privacy shutter on the laptop bezel and confirm the keyboard F-row mic-mute LED is off.

**Expected result:** Sliding the shutter open immediately shows live video in the OS Camera preview.

### Step 3: Enable OS privacy toggles for the affected app
If `app_permission` is `prompt_needed`, instruct the user to enable Camera and Microphone permissions for that app in Windows Privacy & Security or macOS System Settings, then restart the app.

**Expected result:** The app detects both camera and microphone during a test call.

## Diagnostic Evidence and Simulation Boundary
Hardware and peripheral checks in NEXAURA execute against simulated endpoint telemetry (`check_device_health`, `check_camera_mic_permissions`, `check_printer_queue_status`, `check_battery_power_status`). NEXAURA never inspects physical hardware buses directly, never flashes firmware, and never modifies real OS privacy settings. When a stalled print queue is confirmed on an online simulated printer, `reset_printer_spooler_queue` may be proposed through the approval gate and verified afterward.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- `check_camera_mic_permissions` returns `app_permission: denied` (blocked by MDM/OS policy).
- `check_device_health` reports a hardware controller fault or camera is completely missing from device manager.

## Post-Resolution Verification Checklist
1. Confirm the exact Northstar asset identifier (laptop ID or printer ID) was supplied by the user rather than guessed.
2. Verify physical cables, AC power seating, and bezel camera shutters before scheduling depot repair.
3. Document any visual damage, thermal warnings, or battery swelling immediately in an End User Computing ticket.
4. Confirm the user can print a test page or complete an audio/video loopback check before closing the request.

## Priority Guidance
Assign **P3** for standard meeting setup issues, or **P2** if an executive/presenter is blocked right before a critical live meeting.

## Related Documents
- `Audio_Headset_and_Speaker_Issues.md`
- `Microsoft_Teams_Meetings_and_Login.md`
- `Device_and_Peripheral_Guide.md`
