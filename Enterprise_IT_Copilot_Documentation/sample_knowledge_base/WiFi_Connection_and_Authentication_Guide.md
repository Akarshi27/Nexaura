# Wi-Fi Connection and 802.1X Authentication Guide

**Category:** network | **Owner:** Network Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
This guide explains how to diagnose corporate wireless (`Northstar-Corp`) and guest wireless (`Northstar-Guest`) association issues, 802.1X certificate rejections, captive portal failures, and weak signal roaming drops inside Northstar offices.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Laptop shows 'No Internet, Secured' or 'Can't connect to this network' on `Northstar-Corp`.
- Device receives a self-assigned `169.254.x.x` IP address instead of a DHCP lease.
- Wi-Fi icon shows full bars, yet web pages hang or fail to load.
- Connection drops whenever moving between conference rooms or floors.

**Common user phrasings:**
- "My laptop cannot connect to office Wi-Fi."
- "I keep getting disconnected from Northstar-Corp on the 3rd floor."
- "Wi-Fi says connected without internet on my desk."
- "My Mac/Windows laptop keeps asking for a Wi-Fi certificate."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Which building, floor, and wireless SSID (`Northstar-Corp` or `Northstar-Guest`) are you trying to join?
2. What is your device ID, and do nearby colleagues on the same floor have working Wi-Fi?
3. Did the issue start immediately after an OS update or a password change?
4. Can you connect using a wired Ethernet dock or phone hotspot as a quick comparison?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Confirm physical radio and airplane mode state
Guide the user to confirm Airplane Mode is off, Wi-Fi adapter is enabled, and the laptop is attempting `Northstar-Corp` rather than an external or guest SSID.

**Expected result:** The wireless adapter scans nearby access points and displays `Northstar-Corp`.

### Step 2: Run simulated baseline connectivity check
Invoke `check_internet_connectivity` for `corporate-wlan` to determine whether outbound packets reach the gateway.

**Expected result:** If `passed`, local wireless association is intact and the issue may be DNS or proxy. If `failed`, DHCP or 802.1X auth failed.

### Step 3: Renew DHCP lease and forget/rejoin SSID
Instruct the user to toggle Wi-Fi off for 10 seconds, forget `Northstar-Corp` if a stale profile is cached, and reconnect so the device fetches a fresh IP lease and 802.1X machine certificate.

**Expected result:** The device obtains a valid `10.x.x.x` corporate IP address instead of `169.254.x.x`.

### Step 4: Check account lock status if 802.1X keeps prompting
If the employee recently changed their directory password and Wi-Fi rejects credentials, verify account lock status via Identity & Access (without asking for their password).

**Expected result:** Directory status confirms active enrollment with no lockout blocking RADIUS authentication.

### Step 5: Test alternate AP or wired Ethernet fallback
Ask the user to test a wired docking station or move 20 meters to confirm whether a single ceiling access point is offline.

**Expected result:** If wired works and neighbors also fail on that floor, log the floor and nearest room for Network Operations.

## Diagnostic Evidence and Simulation Boundary
Network diagnostics in NEXAURA run strictly against Northstar's simulated network telemetry layer (`check_internet_connectivity`, `check_dns_resolution`, `check_vpn_gateway_reachability`) and never modify live Wi-Fi drivers, local routing tables, firewall rules, or corporate DNS zones. Only the explicitly approved simulated action `reset_vpn_client_profile` is available for self-service execution, and it always requires a valid SHA-256 parameter-bound approval token followed by independent post-action gateway verification.

## When to Escalate
Escalate to the **Network Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Multiple users in the same wing or floor lose `Northstar-Corp` simultaneously.
- Device receives a `169.254.x.x` address even after DHCP renewal and AP switch.
- 802.1X machine certificate is missing or expired after re-imaging.

## Post-Resolution Verification Checklist
1. Confirm whether the issue reproduces across both corporate Wi-Fi and an external mobile hotspot or wired dock.
2. Verify internal `*.northstar.example` hostnames load without SSL or DNS errors after remediation.
3. Record the simulated request IDs (`SIM-NET-...`) and exact timestamps in the ticket if Network Operations handoff is required.
4. Never instruct an employee to disable their host firewall or modify administrative registry/network interface files.

## Priority Guidance
Assign **P3** for a single user with wired dock access, **P2** if the user has no network access at all, and **P1** if an entire floor or office access-point cluster is down.

## Related Documents
- `Office_Network_Outage_Response.md`
- `VPN_Troubleshooting_Runbook.md`
- `DNS_Resolution_and_Internal_Domains.md`
