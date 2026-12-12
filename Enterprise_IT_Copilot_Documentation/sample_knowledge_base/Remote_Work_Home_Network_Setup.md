# Remote Work and Home Network Troubleshooting Guide

**Category:** network | **Owner:** Network Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Helps remote Northstar employees resolve home router compatibility issues, hotel/airport captive portal blocks, IPv6 VPN conflicts, and mobile hotspot fallback setup.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Northstar VPN fails only on a home router or hotel Wi-Fi, while mobile hotspot works.
- Captive portal login page (hotel/cafe) fails to appear while VPN auto-connect tries to start.
- Home ISP router blocks UDP port 443 or IPSec/WireGuard traffic.

**Common user phrasings:**
- "My laptop works in the office but won't connect at this hotel."
- "VPN works on my phone hotspot but fails on my home Wi-Fi."
- "I can't get past the airport Wi-Fi sign-in screen."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Are you connecting from home broadband, a hotel/public captive portal, or a mobile hotspot?
2. Does pausing VPN auto-connect allow the hotel captive portal page to load?
3. What is your device ID?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Clear captive portal before starting VPN
Advise disconnecting or pausing the VPN client first, opening a plain HTTP/HTTPS browser tab to complete the hotel/public Wi-Fi terms page, and then re-enabling VPN.

**Expected result:** Browser completes captive portal sign-in and gains outbound internet.

### Step 2: Run simulated network and gateway checks
Run `check_internet_connectivity` and `check_vpn_gateway_reachability` once outbound internet is active.

**Expected result:** Both checks pass when local network allows UDP/TCP 443.

### Step 3: Use mobile hotspot fallback if ISP/hotel blocks VPN ports
If public Wi-Fi blocks VPN tunnels, advise temporarily switching to an encrypted company/personal mobile hotspot to complete urgent work.

**Expected result:** VPN connects cleanly over mobile tethering.

## Diagnostic Evidence and Simulation Boundary
Network diagnostics in NEXAURA run strictly against Northstar's simulated network telemetry layer (`check_internet_connectivity`, `check_dns_resolution`, `check_vpn_gateway_reachability`) and never modify live Wi-Fi drivers, local routing tables, firewall rules, or corporate DNS zones. Only the explicitly approved simulated action `reset_vpn_client_profile` is available for self-service execution, and it always requires a valid SHA-256 parameter-bound approval token followed by independent post-action gateway verification.

## When to Escalate
Escalate to the **Network Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Home router consistently blocks VPN even on TCP fallback and user requires gateway configuration guidance.
- Work travel requires regional VPN gateway assignment.

## Post-Resolution Verification Checklist
1. Confirm whether the issue reproduces across both corporate Wi-Fi and an external mobile hotspot or wired dock.
2. Verify internal `*.northstar.example` hostnames load without SSL or DNS errors after remediation.
3. Record the simulated request IDs (`SIM-NET-...`) and exact timestamps in the ticket if Network Operations handoff is required.
4. Never instruct an employee to disable their host firewall or modify administrative registry/network interface files.

## Priority Guidance
Assign **P3** for standard remote setup assistance or **P2** if a traveling employee is completely blocked before a customer or executive meeting.

## Related Documents
- `VPN_Troubleshooting_Runbook.md`
- `Slow_Network_and_Packet_Loss_Runbook.md`
- `Firewall_Blocks_and_Port_Allowlists.md`
