# New Hire IT Onboarding and Account Provisioning Checklist

**Category:** identity_access | **Owner:** Identity & Access Management | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Outlines Day-1 IT readiness for new Northstar employees: directory account activation, MFA enrollment, VPN client setup, email/Teams provisioning, and standard department entitlements.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- New hire cannot sign in on Day 1 or has not received onboarding activation instructions.
- New employee's laptop arrives without VPN or department apps configured.
- Missing standard tools like Slack, Teams, or HR portal.

**Common user phrasings:**
- "I'm a new hire and my account isn't working yet."
- "What do I need to set up on my first day at Northstar?"
- "My new teammate doesn't have access to HR portal or Slack."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Has HR confirmed your official start date and sent your welcome activation email?
2. Have you enrolled your smartphone in MFA yet?
3. Which Day-1 applications or portals are missing?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Verify active directory account and MFA enrollment
For the signed-in user, run `lookup_account_status` and `check_mfa_enrollment_status`.

**Expected result:** Confirms directory account is active and MFA is enrolled.

### Step 2: Verify baseline approved software
Confirm standard approved tools (`Outlook`, `Teams`, `Slack`, `Northstar VPN`) are present and launch cleanly.

**Expected result:** All core collaboration and VPN apps open without errors.

### Step 3: Sync missing standard Day-1 portal entitlements
If `hr-portal` is missing for a new employee, run `check_resource_entitlement` and propose `request_access_entitlement_sync`.

**Expected result:** Post-action verification confirms `hr-portal` entitlement is active.

## Diagnostic Evidence and Simulation Boundary
Identity and access checks (`lookup_account_status`, `check_mfa_enrollment_status`, `check_resource_entitlement`) operate strictly against Northstar's simulated directory and enforce strict self-service authorization: employees may only inspect or request entitlement syncs (`request_access_entitlement_sync`) for their own authenticated account. NEXAURA never performs real password resets, never unlocks real directory accounts, and never handles MFA codes or recovery secrets.

## When to Escalate
Escalate to the **Identity & Access Management** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- New hire directory account does not exist or is disabled on their start date.
- Laptop hardware was not delivered or fails pre-boot enrollment.

## Post-Resolution Verification Checklist
1. Verify the target email matches the authenticated requester when the user has the `employee` role.
2. Confirm no passwords, one-time codes, or recovery keys were retained in conversation logs or tickets.
3. Escalate all locked accounts and restricted entitlements (`payroll-restricted`) to Identity & Access Management.
4. Ask the employee to test sign-in in a fresh browser window after an approved entitlement sync passes verification.

## Priority Guidance
Assign **P2 High** on Day 1 if a new hire cannot sign in at all; **P3** for supplemental app requests.

## Related Documents
- `MFA_Enrollment_and_Authenticator_Guide.md`
- `Access_Requests_and_Entitlement_Approval.md`
- `IT_Support_Quick_Guide.md`
