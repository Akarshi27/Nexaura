# Battery Drain and AC Charger Troubleshooting Guide

**Category:** hardware | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Addresses rapid battery depletion, 'Plugged in, not charging' warnings, swollen battery indicators, and under-wattage USB-C adapter warnings.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Battery drops from 100% to 15% in under 90 minutes.
- OS reports 'Plugged in, not charging' or 'Slow charger connected'.
- Laptop shuts down abruptly at 20-30% battery remaining.
- Trackpad feels raised or chassis bulges slightly (suspected battery swelling).

**Common user phrasings:**
- "My laptop battery drains super fast even on light work."
- "It says plugged in not charging on my laptop."
- "My battery dies suddenly at 30 percent."
- "The bottom of my laptop looks swollen near the touchpad."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID?
2. Are you using the official Northstar 65W/100W AC adapter or an unpowered monitor/phone USB-C cable?
3. Is there any physical bulging, excessive heat, or chassis separation near the battery?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Inspect physical safety first
If any swelling, bulging, hissing, or chemical odor is reported, instruct the user to shut down immediately, unplug the charger, stop using the device, and escalate urgently for safe hardware replacement.

**Expected result:** Safety hazard is isolated immediately and escalated.

### Step 2: Run simulated battery and device health diagnostics
Execute `check_device_health` and `check_battery_power_status` for the user's device ID.

**Expected result:** Reports `capacity_pct` and `ac_connected` state. Capacity below 60% indicates a degraded battery cell.

### Step 3: Test direct wall outlet and official power brick
Ask the user to bypass power strips or low-wattage docks and test a direct wall outlet with the rated AC brick.

**Expected result:** Charge rate stabilizes and 'Slow charger' warning clears.

## Diagnostic Evidence and Simulation Boundary
Hardware and peripheral checks in NEXAURA execute against simulated endpoint telemetry (`check_device_health`, `check_camera_mic_permissions`, `check_printer_queue_status`, `check_battery_power_status`). NEXAURA never inspects physical hardware buses directly, never flashes firmware, and never modifies real OS privacy settings. When a stalled print queue is confirmed on an online simulated printer, `reset_printer_spooler_queue` may be proposed through the approval gate and verified afterward.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Any sign of a swollen or physically damaged battery (immediate hardware swap).
- Simulated battery capacity is degraded (<60%) or AC adapter is not recognized.
- Laptop shuts off unexpectedly while showing >15% charge.

## Post-Resolution Verification Checklist
1. Confirm the exact Northstar asset identifier (laptop ID or printer ID) was supplied by the user rather than guessed.
2. Verify physical cables, AC power seating, and bezel camera shutters before scheduling depot repair.
3. Document any visual damage, thermal warnings, or battery swelling immediately in an End User Computing ticket.
4. Confirm the user can print a test page or complete an audio/video loopback check before closing the request.

## Priority Guidance
Assign **P2 High** if the laptop cannot stay powered on AC or shows battery swelling; assign **P3** if battery life is reduced while AC power still works.

## Related Documents
- `Laptop_Not_Starting_and_Boot_Failure.md`
- `Laptop_Overheating_and_Fan_Noise.md`
- `External_Display_and_Docking_Station_Guide.md`
