# Locked Account Recovery Runbook

**Category:** identity_access | **Owner:** Identity & Access Management | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Handles account lockouts triggered by repeated failed login attempts, stale cached credentials on mobile/desktop apps, or automated security lockout policies.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Sign-in screen displays 'Your account has been locked due to too many failed sign-in attempts'.
- Account locks repeatedly within minutes of unlocking (stale background credential loop).
- Employee cannot access VPN, Outlook, or SSO portals simultaneously.

**Common user phrasings:**
- "My account is locked and I can't log in."
- "It says my account has been locked out."
- "Every time IT unlocks my account it locks again 5 minutes later."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Did the lockout start right after a recent password change?
2. Do you have an old phone, Outlook client, or mapped drive still trying to authenticate with the previous password?
3. Have you noticed any unrecognized MFA prompts before the lockout occurred?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated account status lookup
Run `lookup_account_status` for the authenticated user's account.

**Expected result:** Returns `account_status: locked` or `active`.

### Step 2: Screen for suspicious sign-ins before unlocking
If the user reports unexpected MFA prompts or logins from unknown locations they did not initiate, treat as a potential security incident and escalate to Security Operations.

**Expected result:** Unauthorized lockout attempts are separated from benign typo lockouts.

### Step 3: Escalate locked accounts to IAM (never perform automated unlock)
Per Northstar security policy, NEXAURA never executes real account unlocks automatically. Open an escalated IAM ticket so an engineer verifies identity and clears stale tokens.

**Expected result:** IAM ticket created with simulated diagnostic evidence.

### Step 4: Clear stale cached passwords after IAM unlock
Advise updating the password on mobile mail apps, mapped drives, and browser credential managers immediately after IAM unlocks the account.

**Expected result:** Prevents immediate re-lockout loops.

## Diagnostic Evidence and Simulation Boundary
Identity and access checks (`lookup_account_status`, `check_mfa_enrollment_status`, `check_resource_entitlement`) operate strictly against Northstar's simulated directory and enforce strict self-service authorization: employees may only inspect or request entitlement syncs (`request_access_entitlement_sync`) for their own authenticated account. NEXAURA never performs real password resets, never unlocks real directory accounts, and never handles MFA codes or recovery secrets.

## When to Escalate
Escalate to the **Identity & Access Management** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Always escalate when `account_status == locked`.
- Escalate as a **Security** incident if unrecognized MFA prompts or foreign sign-ins caused the lockout.

## Post-Resolution Verification Checklist
1. Verify the target email matches the authenticated requester when the user has the `employee` role.
2. Confirm no passwords, one-time codes, or recovery keys were retained in conversation logs or tickets.
3. Escalate all locked accounts and restricted entitlements (`payroll-restricted`) to Identity & Access Management.
4. Ask the employee to test sign-in in a fresh browser window after an approved entitlement sync passes verification.

## Priority Guidance
Assign **P2 High** because an account lockout completely blocks the employee from working; raise to **P1/P2 Security** if compromise is suspected.

## Related Documents
- `Password_Reset_and_Self_Service_Policy.md`
- `Suspicious_Sign_In_and_Account_Takeover.md`
- `MFA_Enrollment_and_Authenticator_Guide.md`
