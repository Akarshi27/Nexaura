# Enterprise Portal Access Troubleshooting (`hr-portal`, `finance-erp`)

**Category:** identity_access | **Owner:** Identity & Access Management | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers access denied (`403 Forbidden`) errors, missing directory group entitlements, and VPN prerequisites for internal portals such as `hr-portal`, `finance-erp`, and `payroll-restricted`.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Employee logs in cleanly to email, but `hr-portal` or `finance-erp` returns '403 Access Denied'.
- Portal page fails to load entirely when off VPN.
- New role transfer did not grant updated portal permissions.

**Common user phrasings:**
- "I cannot access the HR portal with my account."
- "Finance ERP says I don't have permission."
- "I'm trying to open payroll-restricted and it blocks me."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Which specific portal or resource are you trying to access (`hr-portal`, `finance-erp`, `payroll-restricted`, etc.)?
2. Are you connected to Northstar VPN if working remotely?
3. What exact message appears on screen (`403`, timeout, or missing entitlement)?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Run simulated identity and entitlement checks
Run `lookup_account_status`, `check_mfa_enrollment_status`, and `check_resource_entitlement` for the authenticated user's own account and the specified resource.

**Expected result:** Identifies whether the account is active/MFA-enrolled and whether the entitlement is present.

### Step 2: Propose simulated entitlement sync for standard portals
When a standard portal entitlement (`hr-portal`, `finance-erp`) is missing, propose `request_access_entitlement_sync` through the approval gate.

**Expected result:** After approval, simulated directory group membership syncs.

### Step 3: Run mandatory post-action verification
Verification runs `check_resource_entitlement` to confirm `entitled: true`.

**Expected result:** If `payroll-restricted` or sync fails, keep unresolved and escalate to IAM for manager approval.

## Diagnostic Evidence and Simulation Boundary
Identity and access checks (`lookup_account_status`, `check_mfa_enrollment_status`, `check_resource_entitlement`) operate strictly against Northstar's simulated directory and enforce strict self-service authorization: employees may only inspect or request entitlement syncs (`request_access_entitlement_sync`) for their own authenticated account. NEXAURA never performs real password resets, never unlocks real directory accounts, and never handles MFA codes or recovery secrets.

## When to Escalate
Escalate to the **Identity & Access Management** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Requested resource is restricted (such as `payroll-restricted`) and requires manager/data-owner approval.
- Post-action verification fails.

## Post-Resolution Verification Checklist
1. Verify the target email matches the authenticated requester when the user has the `employee` role.
2. Confirm no passwords, one-time codes, or recovery keys were retained in conversation logs or tickets.
3. Escalate all locked accounts and restricted entitlements (`payroll-restricted`) to Identity & Access Management.
4. Ask the employee to test sign-in in a fresh browser window after an approved entitlement sync passes verification.

## Priority Guidance
Assign **P3** for standard portal access requests, or **P2** if payroll/benefits deadline access is blocked.

## Related Documents
- `Access_Requests_and_Entitlement_Approval.md`
- `Single_Sign_On_SSO_Login_Errors.md`
- `VPN_Troubleshooting_Runbook.md`
