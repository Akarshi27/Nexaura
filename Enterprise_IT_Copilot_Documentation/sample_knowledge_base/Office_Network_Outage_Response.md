# Office Network Outage Response Runbook

**Category:** network | **Owner:** Network Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Guides triage and immediate escalation when an entire office floor, conference wing, or building loses wired and wireless connectivity.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Multiple employees in the same office report simultaneous loss of Wi-Fi and wired dock internet.
- Printers, VoIP phones, and badge readers on a floor go offline together.
- Core office ISP failover fails to restore external connectivity.

**Common user phrasings:**
- "Internet is down for everyone on the 4th floor."
- "The whole office network just went out."
- "Nobody here can connect to Wi-Fi or Ethernet."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Which office location and floor are affected?
2. Are wired Ethernet docks and conference room systems also offline alongside Wi-Fi?
3. Approximately how many users are impacted right now?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Confirm multi-user outage scope
Verify whether at least two or more employees on the same floor/building cannot reach internal or external resources.

**Expected result:** Scope confirms a shared infrastructure outage rather than a single-laptop issue.

### Step 2: Run simulated baseline check
Run `check_internet_connectivity` and capture the office profile failure for ticket evidence.

**Expected result:** Diagnostic evidence documents the connectivity loss.

### Step 3: Escalate immediately as P1 to Network Operations
Open or update a P1 ticket assigned to Network Operations with floor/building details and advise affected staff to tether to mobile hotspots for urgent calls if safe.

**Expected result:** Network Operations receives an immediate P1 alert with 15-minute SLA target.

## Diagnostic Evidence and Simulation Boundary
Network diagnostics in NEXAURA run strictly against Northstar's simulated network telemetry layer (`check_internet_connectivity`, `check_dns_resolution`, `check_vpn_gateway_reachability`) and never modify live Wi-Fi drivers, local routing tables, firewall rules, or corporate DNS zones. Only the explicitly approved simulated action `reset_vpn_client_profile` is available for self-service execution, and it always requires a valid SHA-256 parameter-bound approval token followed by independent post-action gateway verification.

## When to Escalate
Escalate to the **Network Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Always escalate immediately whenever an office floor, building switch, or primary ISP link is down.

## Post-Resolution Verification Checklist
1. Confirm whether the issue reproduces across both corporate Wi-Fi and an external mobile hotspot or wired dock.
2. Verify internal `*.northstar.example` hostnames load without SSL or DNS errors after remediation.
3. Record the simulated request IDs (`SIM-NET-...`) and exact timestamps in the ticket if Network Operations handoff is required.
4. Never instruct an employee to disable their host firewall or modify administrative registry/network interface files.

## Priority Guidance
Assign **P1 Critical** immediately whenever an entire office, floor, or multiple users are offline.

## Related Documents
- `WiFi_Connection_and_Authentication_Guide.md`
- `Incident_Priority_Matrix_P1_to_P4.md`
- `SLA_Response_and_Resolution_Targets.md`
