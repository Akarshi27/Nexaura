# Corporate Proxy and PAC Auto-Configuration Guide

**Category:** network | **Owner:** Network Operations | **Version:** 2.0 | **Organization:** Northstar Example Services (fictional demo content)

## Overview
Explains Northstar's Proxy Auto-Config (`http://pac.northstar.example/proxy.pac`) behavior across browsers, CLI developer tools (`npm`, `pip`, `git`), and SaaS integrations. Misconfigured proxy settings often cause SSL inspection warnings or `407 Proxy Authentication Required` errors.

All automated diagnostics and remediation tools mentioned in this guide operate in Northstar's simulated IT environment (`simulated: true`) unless a human engineer performs follow-up work on a support ticket. NEXAURA never requests passwords, MFA codes, or recovery secrets and never modifies live operating system settings directly. When answering employee questions from this runbook, summarize only the verified facts, diagnostic evidence, and resolution steps documented here without inventing unverified procedures.

## Symptoms and How Users Phrase Them
Technicians and NEXAURA should recognize both formal technical indicators and everyday employee descriptions when triaging issues covered by this guide:

- Browsers or package managers return `407 Proxy Authentication Required` or `ERR_PROXY_CONNECTION_FAILED`.
- Developer tools (`pip`, `npm`, `curl`, `git`) fail with SSL certificate verification errors.
- Web access works inside the office but breaks at home because a manual static proxy was left enabled.

**Common user phrasings:**
- "Chrome says unable to connect to the proxy server when I'm at home."
- "pip and npm fail with proxy or SSL certificate errors."
- "Everything asks for proxy authentication even though I signed in."
- "SaaS dashboards won't load after switching off VPN."

## Questions to Ask First
Before running simulated checks or proposing a remediation, gather the minimum necessary operational context so diagnostics target the exact asset and failure mode:
1. Are you seeing the error in a web browser, a desktop app, or a command-line developer tool?
2. Are you currently on the office network, on VPN, or working offline from VPN at home?
3. What exact HTTP status code or proxy error appears?

Never ask the employee to type their password, PIN, one-time passcode, or session token into chat. If an employee accidentally pastes a secret, ensure it is redacted immediately and warn them not to share credentials.

## Step-by-Step Resolution

### Step 1: Verify network and DNS baseline
Run `check_internet_connectivity` and `check_dns_resolution` for `pac.northstar.example` when on-network or on VPN.

**Expected result:** Connectivity and PAC host resolution pass.

### Step 2: Confirm Automatic Proxy Detection instead of static proxy
Guide the user to verify OS proxy settings use Automatic Proxy Configuration (`proxy.pac`) rather than a leftover manual host:port entry.

**Expected result:** Web browsers load external and internal sites seamlessly both on-prem and at home.

### Step 3: Check developer CLI proxy environment variables
For `npm`, `pip`, or `git` errors, advise checking whether `HTTP_PROXY` / `HTTPS_PROXY` environment variables match the current network mode (corporate vs direct home internet) and confirm the Northstar root CA bundle is configured.

**Expected result:** Package manager requests complete without `407` or untrusted-root failures.

## Diagnostic Evidence and Simulation Boundary
Network diagnostics in NEXAURA run strictly against Northstar's simulated network telemetry layer (`check_internet_connectivity`, `check_dns_resolution`, `check_vpn_gateway_reachability`) and never modify live Wi-Fi drivers, local routing tables, firewall rules, or corporate DNS zones. Only the explicitly approved simulated action `reset_vpn_client_profile` is available for self-service execution, and it always requires a valid SHA-256 parameter-bound approval token followed by independent post-action gateway verification.

## When to Escalate
Escalate to the **Network Operations** queue with all diagnostic evidence, cited source titles, and user answers if any of the following conditions occur:
- PAC file `pac.northstar.example` returns HTTP 500 or fails to download for multiple users.
- Approved SaaS application is blocked by proxy categorization policy and requires allowlisting.

## Post-Resolution Verification Checklist
1. Confirm whether the issue reproduces across both corporate Wi-Fi and an external mobile hotspot or wired dock.
2. Verify internal `*.northstar.example` hostnames load without SSL or DNS errors after remediation.
3. Record the simulated request IDs (`SIM-NET-...`) and exact timestamps in the ticket if Network Operations handoff is required.
4. Never instruct an employee to disable their host firewall or modify administrative registry/network interface files.

## Priority Guidance
Assign **P3** for single-workstation CLI/browser proxy tuning, **P2** if PAC distribution fails for an entire office, and **P4** for new SaaS domain allowlist requests.

## Related Documents
- `Firewall_Blocks_and_Port_Allowlists.md`
- `Enterprise_Browsers_Chrome_and_Edge_Guide.md`
- `DNS_Resolution_and_Internal_Domains.md`
