# Employee Offboarding and Access Revocation Procedure

**Category:** identity_access | **Owner:** Identity & Access Management | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Defines mandatory steps for revoking corporate accounts, active SSO/VPN sessions, access codes, and recovering Northstar laptops upon employee departure or urgent termination.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Manager needs to confirm a departing employee's access is scheduled for revocation.
- Urgent involuntary termination requires immediate session invalidation.
- Return shipping box or device wipe confirmation is needed.

**Common user phrasings:**
- "How do we offboard an employee leaving this Friday?"
- "We need urgent access revocation for a departing staff member."
- "How do departing employees return their Northstar laptop?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Has HR submitted the official offboarding request in the HR portal?
2. Is this a standard planned departure or an urgent immediate revocation?
3. Note: NEXAURA never executes real offboarding or revokes another user's account automatically.

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Enforce strict authorization boundary
Never inspect, modify, or revoke another user's account automatically from an employee chat turn.

**Expected result:** Cross-user account modifications are strictly blocked.

### Step 2: Verify HR ticket and hardware return logistics
Confirm HR offboarding workflow is initiated so Identity & Access Management revokes SSO tokens, VPN certificates, and NEXAURA access codes at the scheduled time, and End User Computing dispatches a prepaid laptop return kit.

**Expected result:** Zero lingering credentials remain after departure.

### Step 3: Escalate immediately for urgent revocations
For immediate termination or lost-contact departures, escalate to IAM and Security Operations as P1/P2.

**Expected result:** Human IAM/SecOps engineers revoke active sessions immediately.

## Diagnostic Evidence and Simulation Boundary
Identity and access checks (`lookup_account_status`, `check_mfa_enrollment_status`, `check_resource_entitlement`) operate strictly against Northstar's simulated directory and enforce strict self-service authorization: employees may only inspect or request entitlement syncs (`request_access_entitlement_sync`) for their own authenticated account. NEXAURA never performs real password resets, never unlocks real directory accounts, and never handles MFA codes or recovery secrets.

## When to Escalate
Escalate to the **Identity & Access Management** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Always escalate urgent offboarding or missing hardware recovery to IAM and Security Operations.

## Post-Resolution Verification Checklist
1. Verify the target email matches the authenticated requester when the user has the `employee` role.
2. Confirm no passwords, one-time codes, or recovery keys were retained in conversation logs or tickets.
3. Escalate all locked accounts and restricted entitlements (`payroll-restricted`) to Identity & Access Management.
4. Ask the employee to test sign-in in a fresh browser window after an approved entitlement sync passes verification.

## Priority Guidance
Assign **P1 Critical** for urgent/involuntary immediate access revocation; **P3** for standard planned future offboarding.

## Related Documents
- `Lost_or_Stolen_Device_Procedure.md`
- `Access_Requests_and_Entitlement_Approval.md`
- `Security_Incident_Reporting_Standard.md`
