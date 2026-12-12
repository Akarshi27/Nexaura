# Slow Network, High Latency, and Packet Loss Runbook

**Category:** network | **Owner:** Network Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Provides structured triage for degraded throughput, high round-trip latency, video call jitter in Teams, and intermittent packet loss on office or remote networks.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Teams video freezes, audio sounds robotic, or screen-sharing lags severely.
- Large file downloads or cloud syncs crawl at kilobytes per second.
- SSH sessions or virtual desktop connections lag or drop due to packet loss.

**Common user phrasings:**
- "My internet is super slow today and Teams keeps lagging."
- "Everything takes forever to load over VPN."
- "People say my voice sounds choppy and robotic on calls."
- "Downloads keep stalling halfway through."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Does the slowness happen only when connected to VPN, or also with VPN disconnected?
2. Are you on 2.4 GHz Wi-Fi, 5 GHz Wi-Fi, or wired Ethernet?
3. Are other devices on the same home or office network also experiencing slow speeds?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Check simulated internet connectivity and latency
Run `check_internet_connectivity` to inspect baseline RTT and packet loss percentage.

**Expected result:** Normal baseline shows latency under 50 ms and 0% packet loss.

### Step 2: Isolate VPN overhead versus local Wi-Fi interference
Compare performance with VPN connected versus temporarily paused (for public traffic) and prefer 5 GHz Wi-Fi or wired Ethernet over crowded 2.4 GHz bands.

**Expected result:** Switching to 5 GHz or wired Ethernet stabilizes latency and eliminates jitter.

### Step 3: Check for bandwidth-saturating background syncs
Advise checking whether OneDrive sync, OS updates, or large Docker pulls are saturating upstream bandwidth during video meetings.

**Expected result:** Pausing bulk uploads restores normal call quality.

## Diagnostic Evidence and Simulation Boundary
Network diagnostics in NEXAURA run strictly against Northstar's simulated network telemetry layer (`check_internet_connectivity`, `check_dns_resolution`, `check_vpn_gateway_reachability`) and never modify live Wi-Fi drivers, local routing tables, firewall rules, or corporate DNS zones. Only the explicitly approved simulated action `reset_vpn_client_profile` is available for self-service execution, and it always requires a valid SHA-256 parameter-bound approval token followed by independent post-action gateway verification.

## When to Escalate
Escalate to the **Network Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Office-wide packet loss or high latency persists on wired Ethernet ports.
- Simulated VPN gateway shows degraded tunnel performance across multiple users.

## Post-Resolution Verification Checklist
1. Confirm whether the issue reproduces across both corporate Wi-Fi and an external mobile hotspot or wired dock.
2. Verify internal `*.northstar.example` hostnames load without SSL or DNS errors after remediation.
3. Record the simulated request IDs (`SIM-NET-...`) and exact timestamps in the ticket if Network Operations handoff is required.
4. Never instruct an employee to disable their host firewall or modify administrative registry/network interface files.

## Priority Guidance
Assign **P3** for individual home ISP or Wi-Fi band issues, **P2** for degraded office floor switches affecting a team, and **P1** for core WAN saturation impacting business operations.

## Related Documents
- `Remote_Work_Home_Network_Setup.md`
- `Microsoft_Teams_Meetings_and_Login.md`
- `VPN_Troubleshooting_Runbook.md`
