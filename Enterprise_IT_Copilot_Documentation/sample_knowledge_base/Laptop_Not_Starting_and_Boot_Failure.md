# Laptop Not Starting and Boot Failure Runbook

**Category:** hardware | **Owner:** End User Computing | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Guides diagnosis when a Northstar laptop shows no power, black screen, blinking power LED, BitLocker/FileVault recovery prompt, or repeated boot-loop.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Pressing the power button produces no fan spin, keyboard backlight, or screen activity.
- Power LED lights up briefly, then shuts off immediately.
- Laptop boots to a BitLocker recovery key screen or 'No Bootable Device' error.

**Common user phrasings:**
- "My laptop won't turn on at all this morning."
- "Screen stays completely black even though the power light blinks."
- "My laptop is stuck asking for a BitLocker recovery key."
- "Laptop keeps rebooting before reaching the login screen."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID and has the laptop been plugged into its original USB-C/AC charger for at least 15 minutes?
2. Do any indicator LEDs near the charging port or power button light up?
3. Was there a recent liquid spill, physical drop, or BIOS/OS firmware update?
4. Are you seeing an external monitor image if plugged into a dock?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Verify AC power adapter and port
Ask the user to unplug any third-party hubs, plug the official Northstar charger directly into the primary power port, and check the charging LED for 10-15 minutes.

**Expected result:** Charging LED illuminates amber or white, confirming power delivery.

### Step 2: Perform a hard power drain (EC reset)
Instruct the user to disconnect the charger and USB devices, hold the power button firmly for 15-20 seconds, reconnect power, and press power once.

**Expected result:** Embedded controller resets and the laptop begins POST / displays the boot logo.

### Step 3: Run simulated device and battery telemetry if boot recovers
Once online or using a spare device, run `check_device_health` and `check_battery_power_status` on the device ID.

**Expected result:** Identifies any underlying battery or controller fault.

### Step 4: Escalate BitLocker/FileVault or dead-board cases immediately
Never invent or guess disk encryption recovery keys. Escalate with device ID so End User Computing can issue a verified loaner or retrieve escrowed recovery keys securely.

**Expected result:** Ticket is opened in End User Computing with urgent hardware dispatch priority.

## Diagnostic Evidence and Simulation Boundary
Hardware and peripheral checks in NEXAURA execute against simulated endpoint telemetry (`check_device_health`, `check_camera_mic_permissions`, `check_printer_queue_status`, `check_battery_power_status`). NEXAURA never inspects physical hardware buses directly, never flashes firmware, and never modifies real OS privacy settings. When a stalled print queue is confirmed on an online simulated printer, `reset_printer_spooler_queue` may be proposed through the approval gate and verified afterward.

## When to Escalate
Escalate to the **End User Computing** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- No LEDs or boot response after 15 minutes on known-good AC charger and hard EC reset.
- BitLocker/FileVault recovery screen or 'No Bootable Device' appears.
- Signs of liquid damage, burning smell, or physical impact.

## Post-Resolution Verification Checklist
1. Confirm the exact Northstar asset identifier (laptop ID or printer ID) was supplied by the user rather than guessed.
2. Verify physical cables, AC power seating, and bezel camera shutters before scheduling depot repair.
3. Document any visual damage, thermal warnings, or battery swelling immediately in an End User Computing ticket.
4. Confirm the user can print a test page or complete an audio/video loopback check before closing the request.

## Priority Guidance
Assign **P2 High** whenever an employee's primary work laptop cannot boot because they are completely blocked from working.

## Related Documents
- `Battery_Drain_and_Charger_Issues.md`
- `Blue_Screen_BSOD_and_Kernel_Panic_Guide.md`
- `Device_and_Peripheral_Guide.md`
