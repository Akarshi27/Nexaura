# VPN Troubleshooting Runbook

**Category:** network | **Owner:** Network Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
This runbook covers Northstar VPN connectivity failures, authentication loops, split-tunnel routing errors, and certificate cache stalls for `vpn.northstar.example`. Employees rely on Northstar VPN when working remotely or accessing restricted internal engineering, finance, and HR portals.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Northstar VPN client stays stuck on 'Connecting' or 'Establishing tunnel' indefinitely.
- VPN connects briefly and then disconnects every 30 to 60 seconds with a TLS handshake timeout.
- Tunnel status shows Connected, but internal portals like `hr-portal.northstar.example` fail to load.
- VPN prompts repeatedly for re-authentication or reports a stale local certificate profile.

**Common user phrasings:**
- "My VPN remains stuck on Connecting for vpn.northstar.example."
- "VPN connects on my home Wi-Fi but internal sites still time out."
- "Northstar VPN keeps dropping me and asking to reconnect."
- "I cannot reach office tools from home because the VPN tunnel won't come up."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. What is your device identifier (for example, laptop-042) and which VPN gateway hostname are you connecting to?
2. Does normal public internet browsing work outside the VPN on your current Wi-Fi or hotspot?
3. Does the problem also happen if you switch to a mobile hotspot or alternate network?
4. What exact error code or status message is displayed in the Northstar VPN window?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Verify baseline internet connectivity
Run the simulated read-only check `check_internet_connectivity` for the user's network profile to confirm the local Wi-Fi or ISP link has working outbound access before blaming the VPN.

**Expected result:** The check returns `passed` with normal round-trip latency and 0% packet loss. If it fails, resolve local Wi-Fi or ISP connectivity first.

### Step 2: Test DNS resolution for the VPN gateway
Run `check_dns_resolution` targeting the reported gateway hostname (such as `vpn.northstar.example`) to verify the endpoint resolves to the corporate ingress IP.

**Expected result:** DNS resolves cleanly to the expected gateway IP address without NXDOMAIN or timeout errors.

### Step 3: Inspect simulated VPN gateway reachability and profile cache
Run `check_vpn_gateway_reachability` with the user's device ID and gateway hostname to distinguish between a gateway outage and a stale local certificate cache.

**Expected result:** Either the gateway is unreachable (indicating an upstream tunnel/network fault) or `stale_certificate_cache` is detected on the device.

### Step 4: Propose and execute an approved simulated profile reset
If stale certificate cache is identified, propose `reset_vpn_client_profile` through the approval gate. Never run a state-changing reset without explicit user approval.

**Expected result:** Once approved and executed, the simulated profile cache refreshes cleanly.

### Step 5: Run mandatory post-action verification
Re-run `check_vpn_gateway_reachability` after the profile reset completes to confirm tunnel health actually recovered.

**Expected result:** Verification returns `passed` (`tunnel_state: connected`). Ask the user to confirm internal portals load.

## Diagnostic Evidence and Simulation Boundary
Network diagnostics in NEXAURA run strictly against Northstar's simulated network telemetry layer (`check_internet_connectivity`, `check_dns_resolution`, `check_vpn_gateway_reachability`) and never modify live Wi-Fi drivers, local routing tables, firewall rules, or corporate DNS zones. Only the explicitly approved simulated action `reset_vpn_client_profile` is available for self-service execution, and it always requires a valid SHA-256 parameter-bound approval token followed by independent post-action gateway verification.

## When to Escalate
Escalate to the **Network Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Baseline internet passes and DNS passes, but `check_vpn_gateway_reachability` reports TLS handshake timeout across multiple networks.
- Post-action verification after `reset_vpn_client_profile` fails or remains inconclusive.
- Multiple employees report identical VPN gateway timeouts simultaneously (potential P1/P2 service disruption).

## Post-Resolution Verification Checklist
1. Confirm whether the issue reproduces across both corporate Wi-Fi and an external mobile hotspot or wired dock.
2. Verify internal `*.northstar.example` hostnames load without SSL or DNS errors after remediation.
3. Record the simulated request IDs (`SIM-NET-...`) and exact timestamps in the ticket if Network Operations handoff is required.
4. Never instruct an employee to disable their host firewall or modify administrative registry/network interface files.

## Priority Guidance
Assign **P3** for an individual user with an alternate workaround (such as browser-only SSO apps), **P2** if the employee is completely blocked from working remotely, and **P1** if the VPN gateway is unreachable for an entire office or department.

## Related Documents
- `WiFi_Connection_and_Authentication_Guide.md`
- `DNS_Resolution_and_Internal_Domains.md`
- `Remote_Work_Home_Network_Setup.md`
