# MFA Enrollment and Authenticator App Guide

**Category:** identity_access | **Owner:** Identity & Access Management | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers Multi-Factor Authentication (MFA) enrollment, lost or replaced smartphones, push notification delays, hardware security key registration, and MFA fatigue safety.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- User got a new phone and no longer receives MFA push notifications.
- Authenticator app shows 6-digit codes that are rejected as invalid (clock drift).
- Push notification never arrives on the registered phone.

**Common user phrasings:**
- "I got a new phone and my MFA authenticator isn't set up."
- "My MFA push notification isn't coming through."
- "It keeps saying my authenticator code is wrong."
- "How do I re-register MFA on my new device?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Do you still have access to your previous MFA device or a backup hardware security key?
2. Is your smartphone connected to the internet and configured for automatic network time?
3. Never paste or share 6-digit MFA codes in chat.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated MFA enrollment check
Execute `check_mfa_enrollment_status` strictly for the authenticated user's email.

**Expected result:** Reports whether simulated MFA enrollment is active without touching any real secrets or codes.

### Step 2: Resolve time-sync or notification delivery issues
For rejected TOTP codes, advise enabling 'Set Time Automatically' on the phone; for missing pushes, check notification permissions and open the authenticator app manually to refresh.

**Expected result:** Time-synced TOTP codes validate cleanly.

### Step 3: Escalate lost or wiped MFA devices for IAM re-enrollment
If the user lost their phone and has no backup factor, open an IAM ticket for out-of-band identity verification and temporary MFA reset.

**Expected result:** IAM engineer verifies identity via manager/HR video check before issuing a new QR enrollment.

## Diagnostic Evidence and Simulation Boundary
Identity and access checks (`lookup_account_status`, `check_mfa_enrollment_status`, `check_resource_entitlement`) operate strictly against Northstar's simulated directory and enforce strict self-service authorization: employees may only inspect or request entitlement syncs (`request_access_entitlement_sync`) for their own authenticated account. NEXAURA never performs real password resets, never unlocks real directory accounts, and never handles MFA codes or recovery secrets.

## When to Escalate
Escalate to the **Identity & Access Management** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- User replaced or lost their only MFA device.
- `check_mfa_enrollment_status` indicates not enrolled.

## Post-Resolution Verification Checklist
1. Verify the target email matches the authenticated requester when the user has the `employee` role.
2. Confirm no passwords, one-time codes, or recovery keys were retained in conversation logs or tickets.
3. Escalate all locked accounts and restricted entitlements (`payroll-restricted`) to Identity & Access Management.
4. Ask the employee to test sign-in in a fresh browser window after an approved entitlement sync passes verification.

## Priority Guidance
Assign **P2 High** if missing MFA blocks all corporate sign-ins; **P3** if a backup factor still lets the user work.

## Related Documents
- `Locked_Account_Recovery_Runbook.md`
- `Suspicious_Sign_In_and_Account_Takeover.md`
- `Password_Reset_and_Self_Service_Policy.md`
