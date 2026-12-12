# Enterprise Browsers (Chrome and Edge) Troubleshooting Guide

**Category:** software | **Owner:** Enterprise Applications | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers corporate-managed Google Chrome and Microsoft Edge crashes, SSO cookie/session loops, disallowed extensions, and high memory consumption.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Browser tabs crash with 'Aw, Snap!' or 'Out of Memory'.
- Corporate web portals loop back to the login screen continuously.
- Browser displays 'Managed by your organization' and blocks an unapproved extension.

**Common user phrasings:**
- "Chrome keeps crashing when I open web portals."
- "Edge won't let me add an extension I found online."
- "The HR portal just loops when I try to sign in with my browser."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Which browser (Chrome or Edge) and version are you using, and what is your device ID?
2. Does the site load correctly in a clean Incognito / InPrivate window?
3. Which exact URL or extension is affected?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Test an Incognito / InPrivate window
Ask the user to open the failing corporate portal in an Incognito/InPrivate window to rule out stale SSO cookies or conflicting extensions.

**Expected result:** If it works in Incognito, clearing site cookies for `northstar.example` fixes the main profile.

### Step 2: Explain managed extension policy
Unapproved browser extensions are blocked intentionally by IT Governance to prevent credential theft and data exfiltration. Do not suggest bypassing browser policies.

**Expected result:** User understands approved extension request process.

### Step 3: Apply pending browser security updates
Advise checking Settings -> About Chrome/Edge and relaunching to apply pending security patches.

**Expected result:** Browser restarts cleanly on the latest approved build.

## Diagnostic Evidence and Simulation Boundary
Application troubleshooting relies on simulated catalogue verification (`check_software_catalogue_approval`), process health (`check_application_status`), and log inspection (`check_application_logs`). NEXAURA never installs, uninstalls, or patches real binaries on an employee laptop. Approved self-service remediations (`clear_application_cache` and `restart_application_service`) require explicit user approval and mandatory post-action verification.

## When to Escalate
Escalate to the **Enterprise Applications** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Enterprise portal fails even in Incognito across both Chrome and Edge.
- Employee needs a business-critical browser extension reviewed for the approved allowlist.

## Post-Resolution Verification Checklist
1. Verify the requested application is listed in Northstar's approved software catalogue before proposing any action.
2. Confirm whether the web client (Outlook Web, Teams Web, Slack Web) provides an immediate temporary workaround.
3. Capture exact error codes (`ERR_CACHE_LOCK`, `ERR_PROC_HANG`) and simulated log summaries on escalated tickets.
4. Never suggest running unverified third-party scripts, disabling OS gatekeepers, or bypassing MDM app controls.

## Priority Guidance
Assign **P3** for single-browser profile issues and **P2** if all browsers fail to access corporate SSO portals.

## Related Documents
- `Single_Sign_On_SSO_Login_Errors.md`
- `OS_and_Application_Updates_Policy.md`
- `Software_Installation_Policy.md`
