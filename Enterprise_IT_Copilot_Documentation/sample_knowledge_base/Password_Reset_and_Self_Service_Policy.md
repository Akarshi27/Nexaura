# Password Reset and Self-Service Policy

**Category:** identity_access | **Owner:** Identity & Access Management | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers Northstar's self-service password reset policy, password complexity requirements, expiration rules, and strict prohibition against sharing passwords or reset codes in IT support chat.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Employee forgot their corporate password or received an expiration notice.
- Self-service password reset portal rejects the new password as non-compliant.
- Password works on the web portal, while cached credentials on the laptop still fail.

**Common user phrasings:**
- "I forgot my password and need to reset it."
- "How do I change my Northstar password?"
- "My password expired and won't let me sign in."
- "Can you reset my password for me?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Are you able to access the self-service identity portal using your registered MFA device?
2. Are you seeing an 'account locked' error or an 'incorrect password' error?
3. Note: NEXAURA never performs real password resets and you must never share passwords or OTPs here.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated account and MFA status check for the authenticated user
Execute `lookup_account_status` and `check_mfa_enrollment_status` strictly for the authenticated user's own email (never another employee's email).

**Expected result:** Confirms whether the simulated account is active and MFA-enrolled, or locked.

### Step 2: Direct to approved self-service reset portal when active and MFA-enrolled
Explain that Northstar passwords must be at least 12 characters with mixed case, digits, and symbols, and must be reset exclusively through the official Identity Portal using verified MFA.

**Expected result:** Employee completes self-service reset safely without disclosing credentials.

### Step 3: Escalate locked or un-enrolled accounts to human IAM verification
If the account is locked or MFA is unavailable, escalate to Identity & Access Management so a support engineer can verify identity out-of-band.

**Expected result:** IAM ticket is opened for verified recovery.

## Diagnostic Evidence and Simulation Boundary
Identity and access checks (`lookup_account_status`, `check_mfa_enrollment_status`, `check_resource_entitlement`) operate strictly against Northstar's simulated directory and enforce strict self-service authorization: employees may only inspect or request entitlement syncs (`request_access_entitlement_sync`) for their own authenticated account. NEXAURA never performs real password resets, never unlocks real directory accounts, and never handles MFA codes or recovery secrets.

## When to Escalate
Escalate to the **Identity & Access Management** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Simulated account status is `locked`.
- User no longer has access to their registered MFA device.
- Self-service portal returns an error after successful MFA prompt.

## Post-Resolution Verification Checklist
1. Verify the target email matches the authenticated requester when the user has the `employee` role.
2. Confirm no passwords, one-time codes, or recovery keys were retained in conversation logs or tickets.
3. Escalate all locked accounts and restricted entitlements (`payroll-restricted`) to Identity & Access Management.
4. Ask the employee to test sign-in in a fresh browser window after an approved entitlement sync passes verification.

## Priority Guidance
Assign **P2** if the employee is completely locked out and unable to work; **P4** for routine password policy questions.

## Related Documents
- `Locked_Account_Recovery_Runbook.md`
- `MFA_Enrollment_and_Authenticator_Guide.md`
- `Single_Sign_On_SSO_Login_Errors.md`
