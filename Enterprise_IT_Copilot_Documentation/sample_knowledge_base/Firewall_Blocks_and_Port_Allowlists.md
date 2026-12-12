# Firewall Blocks and Port Allowlist Request Guide

**Category:** network | **Owner:** Network Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Documents how Northstar handles host firewall blocks, corporate perimeter firewall denials, and formal requests to open ports or allowlist trusted external API endpoints.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Application or CLI tool hangs on TCP connect and times out (`ETIMEDOUT` or `ECONNREFUSED`).
- Browser shows corporate block page (`Access Blocked by Northstar Network Policy`).
- Internal microservice or database port is unreachable over VPN.

**Common user phrasings:**
- "The firewall is blocking my connection to this tool."
- "I get connection timed out on port 5432 or 8443 over VPN."
- "How do I request a website or IP to be unblocked?"

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What destination hostname, IP address, and port number are being blocked?
2. What is the business justification and which team or manager sponsors the access?
3. Is the destination categorized as restricted by security policy?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Check DNS resolution for the destination
Run `check_dns_resolution` on the target hostname to distinguish a DNS failure from a firewall drop.

**Expected result:** Hostname resolves to an IP address, confirming the block occurs at TCP/firewall level.

### Step 2: Verify never to disable endpoint firewall
Remind the user that turning off the host firewall or endpoint protection is strictly prohibited by Northstar security policy.

**Expected result:** Host security posture remains compliant.

### Step 3: Collect allowlist request details and escalate
Gather destination host/IP, port, protocol, and business justification, then escalate to Network Operations and Security Operations for policy review.

**Expected result:** A tracked ticket is created for formal firewall rule review.

## Diagnostic Evidence and Simulation Boundary
Network diagnostics in NEXAURA run strictly against Northstar's simulated network telemetry layer (`check_internet_connectivity`, `check_dns_resolution`, `check_vpn_gateway_reachability`) and never modify live Wi-Fi drivers, local routing tables, firewall rules, or corporate DNS zones. Only the explicitly approved simulated action `reset_vpn_client_profile` is available for self-service execution, and it always requires a valid SHA-256 parameter-bound approval token followed by independent post-action gateway verification.

## When to Escalate
Escalate to the **Network Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Any request to open inbound/outbound firewall ports or unblock a categorized URL.
- Unexpected block on a previously working approved SaaS vendor.

## Post-Resolution Verification Checklist
1. Confirm whether the issue reproduces across both corporate Wi-Fi and an external mobile hotspot or wired dock.
2. Verify internal `*.northstar.example` hostnames load without SSL or DNS errors after remediation.
3. Record the simulated request IDs (`SIM-NET-...`) and exact timestamps in the ticket if Network Operations handoff is required.
4. Never instruct an employee to disable their host firewall or modify administrative registry/network interface files.

## Priority Guidance
Assign **P4** for standard new allowlist requests, **P3** if a developer workflow is degraded, and **P2** if an approved production integration broke.

## Related Documents
- `Corporate_Proxy_and_PAC_Configuration.md`
- `Acceptable_Use_of_IT_Resources_Policy.md`
- `DNS_Resolution_and_Internal_Domains.md`
