# VS Code Extensions, Performance, and Remote Dev Guide

**Category:** software | **Owner:** Enterprise Applications | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Helps developers resolve VS Code startup crashes, extension host hangs, Python and Node interpreter detection failures, workspace trust prompts, and corporate proxy failures in the extension marketplace. All automated checks target Northstar's approved software catalogue and simulated process telemetry without modifying local IDE binaries or user dotfiles.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- VS Code hangs on launch or shows 'Extension Host terminated unexpectedly'.
- Extension marketplace fails to fetch extensions due to proxy/TLS settings.
- Integrated terminal fails to activate virtual environments.

**Common user phrasings:**
- "VS Code won't open or keeps crashing."
- "Extension host crashed in VS Code."
- "I can't install approved extensions in VS Code."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device ID?
2. Did the crash start immediately after installing or updating a specific extension?
3. Are you working locally or using Remote SSH / WSL / Dev Containers?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated VS Code status and logs
Run `check_software_catalogue_approval`, `check_application_status`, and `check_application_logs` for `VS Code` and the device ID.

**Expected result:** Reports process status and any `ERR_CACHE_LOCK` or `ERR_PROC_HANG`.

### Step 2: Propose approved restart or cache clear
If diagnostics fail, propose `restart_application_service` or `clear_application_cache` and verify recovery.

**Expected result:** Verification returns `passed`.

### Step 3: Isolate faulty extensions
Advise launching with extensions temporarily disabled (`code --disable-extensions`) to identify any misbehaving plugin, and check proxy config if marketplace downloads fail.

**Expected result:** VS Code opens cleanly and identifies the problematic extension.

## Diagnostic Evidence and Simulation Boundary
Application troubleshooting relies on simulated catalogue verification (`check_software_catalogue_approval`), process health (`check_application_status`), and log inspection (`check_application_logs`). NEXAURA never installs, uninstalls, or patches real binaries on an employee laptop. Approved self-service remediations (`clear_application_cache` and `restart_application_service`) require explicit user approval and mandatory post-action verification.

## When to Escalate
Escalate to the **Enterprise Applications** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Extension marketplace is blocked by corporate proxy/firewall policy.
- Crash persists after cache clear and disabled extensions.

## Post-Resolution Verification Checklist
1. Verify the requested application is listed in Northstar's approved software catalogue before proposing any action.
2. Confirm whether the web client (Outlook Web, Teams Web, Slack Web) provides an immediate temporary workaround.
3. Capture exact error codes (`ERR_CACHE_LOCK`, `ERR_PROC_HANG`) and simulated log summaries on escalated tickets.
4. Never suggest running unverified third-party scripts, disabling OS gatekeepers, or bypassing MDM app controls.

## Priority Guidance
Assign **P3** for extension issues and **P2** if a developer's primary IDE cannot launch.

## Related Documents
- `Corporate_Proxy_and_PAC_Configuration.md`
- `Software_Installation_Policy.md`
- `Application_Crashes_and_Cache_Corruption.md`
