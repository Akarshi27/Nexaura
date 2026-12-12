# Access Requests, Role Changes, and Entitlement Approvals

**Category:** identity_access | **Owner:** Identity & Access Management | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Explains Northstar's least-privilege access governance model, distinguishing standard self-service group syncs from privileged or sensitive entitlements requiring manager and data-owner sign-off.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Employee transfers teams and needs access to department tools or shared drives.
- Automated entitlement sync is declined for restricted resources like `payroll-restricted`.
- Contractor or intern needs temporary time-bounded system access.

**Common user phrasings:**
- "How do I request access to payroll-restricted or finance-erp?"
- "I moved to a new team and need permissions updated."
- "Why was my access sync declined?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Which exact system, portal, or group are you requesting access to?
2. What is your business justification and who is your approving manager?
3. Note: Employees may only request and check access for their own account.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Verify requester identity and authorization boundary
Confirm the request is for the authenticated user's own account. Employees cannot check or sync another employee's entitlements.

**Expected result:** Enforces strict self-service authorization.

### Step 2: Check current entitlement and distinguish standard vs restricted
Run `check_resource_entitlement`. Standard resources may use an approved simulated sync; sensitive resources (`payroll-restricted`, admin groups) must always be escalated for human approval.

**Expected result:** Prevents unauthorized privilege escalation.

### Step 3: Create IAM approval ticket when manager/security review is needed
Escalate restricted requests to Identity & Access Management with resource name and justification.

**Expected result:** Ticket captures audit trail for manager sign-off.

## Diagnostic Evidence and Simulation Boundary
Identity and access checks (`lookup_account_status`, `check_mfa_enrollment_status`, `check_resource_entitlement`) operate strictly against Northstar's simulated directory and enforce strict self-service authorization: employees may only inspect or request entitlement syncs (`request_access_entitlement_sync`) for their own authenticated account. NEXAURA never performs real password resets, never unlocks real directory accounts, and never handles MFA codes or recovery secrets.

## When to Escalate
Escalate to the **Identity & Access Management** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Any privileged, administrative, finance-production, or `payroll-restricted` access request.
- Request made on behalf of another employee or contractor (must come through manager/IAM workflow).

## Post-Resolution Verification Checklist
1. Verify the target email matches the authenticated requester when the user has the `employee` role.
2. Confirm no passwords, one-time codes, or recovery keys were retained in conversation logs or tickets.
3. Escalate all locked accounts and restricted entitlements (`payroll-restricted`) to Identity & Access Management.
4. Ask the employee to test sign-in in a fresh browser window after an approved entitlement sync passes verification.

## Priority Guidance
Assign **P4** for planned access requests and **P3** for active role transitions.

## Related Documents
- `Enterprise_Portal_Access_Troubleshooting.md`
- `New_Hire_IT_Onboarding_Checklist.md`
- `Employee_Offboarding_and_Access_Revocation.md`
