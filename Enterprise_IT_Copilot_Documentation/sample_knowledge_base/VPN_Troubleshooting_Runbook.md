# Fictional VPN Troubleshooting Runbook

**Organization:** Northstar Example Services (fictional) | **Owner:** Network Operations | **Version:** 1.0 | **Classification:** Demo content

## Symptoms
VPN remains on Connecting, connects but internal resources do not load, or shows a connection timeout.

## Ask first
Is internet working? Does the issue occur on another network? What operating system and VPN client version are shown? What exact error appears? Never request passwords or MFA codes.

## Authorized read-only checks
1. Check simulated internet connectivity.
2. Check simulated DNS resolution for `vpn.northstar.example`.
3. Check simulated reachability of the VPN gateway.
4. If authentication failure is suspected, check simulated account status through the Identity & Access service.

## Interpret results
- Internet failure: investigate local network connectivity.
- DNS failure: record result and route to Network specialist.
- Gateway unreachable: collect evidence and consider Network Operations escalation.
- Account disabled/locked in simulated identity service: do not change a real account; create an access-support ticket.

## Approval and verification
Any simulated profile reset or account change requires explicit approval and backend authorization. After an approved simulated action, repeat relevant read-only checks. If verification fails or is inconclusive, keep the issue open and create/update a ticket.
