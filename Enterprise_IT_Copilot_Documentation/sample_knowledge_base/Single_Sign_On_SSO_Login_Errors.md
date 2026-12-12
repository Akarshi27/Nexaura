# Single Sign-On (SSO) Login and SAML/OIDC Error Guide

**Category:** identity_access | **Owner:** Identity & Access Management | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Helps diagnose corporate SSO failures, SAML assertion errors, OAuth redirect loops, and conditional access denials when signing in to SaaS or internal applications.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Browser shows 'AADSTS' or 'SAML Response Invalid' or 'App not assigned to user'.
- SSO login redirects endlessly between the app and the identity provider.
- Sign-in succeeds on desktop browser but fails inside a mobile or desktop app.

**Common user phrasings:**
- "SSO keeps giving me an error when I try to log in."
- "It says this application is not assigned to my account."
- "SSO sign-in keeps spinning in a redirect loop."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Which application or portal are you signing in to?
2. What exact error code or message is displayed on the SSO error page?
3. Does it fail in an Incognito/InPrivate browser window as well?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Check simulated account, MFA, and resource entitlement
Run `lookup_account_status`, `check_mfa_enrollment_status`, and `check_resource_entitlement` for the user and requested resource.

**Expected result:** Confirms whether the account is active and whether the app entitlement is missing.

### Step 2: Propose simulated entitlement sync if missing
If the error indicates missing app assignment and the resource is standard (like `hr-portal`), propose `request_access_entitlement_sync` via approval gate, then verify.

**Expected result:** Post-action verification confirms entitlement is active.

### Step 3: Clear stale SSO session cookies
For redirect loops with an active entitlement, advise testing Incognito/InPrivate and clearing SSO cookies for `northstar.example`.

**Expected result:** Fresh SAML/OIDC token exchange completes cleanly.

## Diagnostic Evidence and Simulation Boundary
Identity and access checks (`lookup_account_status`, `check_mfa_enrollment_status`, `check_resource_entitlement`) operate strictly against Northstar's simulated directory and enforce strict self-service authorization: employees may only inspect or request entitlement syncs (`request_access_entitlement_sync`) for their own authenticated account. NEXAURA never performs real password resets, never unlocks real directory accounts, and never handles MFA codes or recovery secrets.

## When to Escalate
Escalate to the **Identity & Access Management** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Restricted resource (`payroll-restricted`) requires manager/security approval.
- SAML/OIDC configuration error affects multiple users for an application.

## Post-Resolution Verification Checklist
1. Verify the target email matches the authenticated requester when the user has the `employee` role.
2. Confirm no passwords, one-time codes, or recovery keys were retained in conversation logs or tickets.
3. Escalate all locked accounts and restricted entitlements (`payroll-restricted`) to Identity & Access Management.
4. Ask the employee to test sign-in in a fresh browser window after an approved entitlement sync passes verification.

## Priority Guidance
Assign **P3** for single-user SSO cookie or access sync issues; **P1/P2** if corporate SSO is down for multiple apps/users.

## Related Documents
- `Enterprise_Portal_Access_Troubleshooting.md`
- `Access_Requests_and_Entitlement_Approval.md`
- `Enterprise_Browsers_Chrome_and_Edge_Guide.md`
