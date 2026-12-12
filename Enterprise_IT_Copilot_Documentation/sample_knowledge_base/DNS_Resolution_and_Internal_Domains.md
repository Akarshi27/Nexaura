# DNS Resolution and Internal Domains Runbook

**Category:** network | **Owner:** Network Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Covers DNS lookup failures (`NXDOMAIN`, `SERVFAIL`, `ERR_NAME_NOT_RESOLVED`) for internal `*.northstar.example` services and public domains. Internal DNS split-horizon routing directs corporate names to `10.20.0.10` when on-prem or over VPN.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Browser displays `DNS_PROBE_FINISHED_NXDOMAIN` or `ERR_NAME_NOT_RESOLVED` on internal tools.
- Public websites like search engines load, while `hr-portal.northstar.example` or `vpn.northstar.example` fails.
- Direct IP addresses ping or respond, but hostnames do not resolve.
- Stale IP addresses cached after a service migration.

**Common user phrasings:**
- "Browser says server IP address could not be found for HR portal."
- "Public internet works fine, but none of the northstar.example links open."
- "I keep getting DNS resolution errors on my laptop."
- "Internal site loads on my coworker's laptop but says unknown host on mine."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Which exact hostname (for example, `vpn.northstar.example` or `hr-portal.northstar.example`) fails to resolve?
2. Are you currently connected on office Wi-Fi, wired dock, or remote VPN?
3. Do public websites resolve normally while only internal `.northstar.example` hosts fail?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Verify baseline internet reachability
Run `check_internet_connectivity` to confirm the device is online and not experiencing a complete link drop.

**Expected result:** Internet connectivity returns `passed`.

### Step 2: Run simulated DNS resolution check
Execute `check_dns_resolution` with the exact failing hostname provided by the user.

**Expected result:** Check reports either a resolved corporate IP (`198.51.100.42` / `10.x.x.x`) or `NXDOMAIN` / resolver timeout.

### Step 3: Check for custom DNS overrides or stale local DNS cache
Ask the user to confirm manual DNS servers (such as `8.8.8.8` or `1.1.1.1`) are not hardcoded on their Wi-Fi adapter, because hardcoded public DNS breaks internal split-horizon resolution. Advise clearing local DNS cache via standard OS network toggle.

**Expected result:** Adapter uses automatic DHCP-assigned corporate DNS (`10.20.0.10`).

### Step 4: Verify VPN split-DNS routing for remote workers
If the user is remote and only internal hostnames fail, confirm the VPN tunnel is active and run `check_vpn_gateway_reachability`.

**Expected result:** VPN tunnel passes internal DNS queries to the corporate resolver.

## Diagnostic Evidence and Simulation Boundary
Network diagnostics in NEXAURA run strictly against Northstar's simulated network telemetry layer (`check_internet_connectivity`, `check_dns_resolution`, `check_vpn_gateway_reachability`) and never modify live Wi-Fi drivers, local routing tables, firewall rules, or corporate DNS zones. Only the explicitly approved simulated action `reset_vpn_client_profile` is available for self-service execution, and it always requires a valid SHA-256 parameter-bound approval token followed by independent post-action gateway verification.

## When to Escalate
Escalate to the **Network Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- Simulated `check_dns_resolution` fails for a valid `*.northstar.example` production record.
- DNS queries time out across both office Wi-Fi and VPN.
- User lacks local permissions to remove a conflicting static DNS entry.

## Post-Resolution Verification Checklist
1. Confirm whether the issue reproduces across both corporate Wi-Fi and an external mobile hotspot or wired dock.
2. Verify internal `*.northstar.example` hostnames load without SSL or DNS errors after remediation.
3. Record the simulated request IDs (`SIM-NET-...`) and exact timestamps in the ticket if Network Operations handoff is required.
4. Never instruct an employee to disable their host firewall or modify administrative registry/network interface files.

## Priority Guidance
Assign **P2** if critical internal applications are unreachable for a team, **P1** if primary corporate DNS (`10.20.0.10`) is failing globally, and **P3** for an isolated client cache issue.

## Related Documents
- `VPN_Troubleshooting_Runbook.md`
- `Corporate_Proxy_and_PAC_Configuration.md`
- `Firewall_Blocks_and_Port_Allowlists.md`
