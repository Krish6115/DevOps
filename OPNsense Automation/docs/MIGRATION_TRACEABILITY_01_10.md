# OPNsense Migration Traceability - Modules 01 to 10

## Scope
This document records implementation and validation status for Modules 01-10 in the standalone OPNsense project. The pfSense reference project remains read-only.

## Safety gates
Current expected safety state:
- `dry_run = true`
- `api.enabled = true`
- `api.read_only = true`
- `gateway_group_approved = false`
- `gateway_monitor_approved = false`
- `gateway_monitor_schema_verification_approved = false`

## Execution order
The accepted OPNsense order through Module 10 is:
1. 01 Initial Bootstrap
2. 02 Basic Settings
3. 03 Install Packages
4. 04 Groups/User Manager
5. 05 Gateway Groups
6. 06 Gateway Monitor IPs
7. 09 DHCP Server
8. 10 DHCP Static Mappings
9. 07 DNS Resolver
10. 08 DNS Overrides

DHCP modules precede DNS Resolver/Overrides because DHCP registration and static mapping registration depend on DHCP scope/reservation state.

## Module status
| Module | Status | Notes |
| --- | --- | --- |
| 01 | PASS | Read-only bootstrap reachability validated. |
| 02 | DRY_RUN | Baseline/state plan only; prior OPT1 controlled write verified. |
| 03 | PASS | No package capabilities enabled. |
| 04 | BLOCKED_SCHEMA | Legacy privilege names do not map safely to live OPNsense privilege IDs. |
| 05 | PASS | Production gateway groups exist and dry-run resolves to no-op. |
| 06 | DRY_RUN | Monitor IP persistence remains unverified for dynamic gateways. |
| 09 | BLOCKED_PRODUCTION_SAFETY | Kea write blocked because live Dnsmasq has active IPv4 DHCP on LAN. |
| 10 | BLOCKED_DEPENDENCY | Needs matching Kea subnet UUID; workbook reservations target 10.0.0.x while configured LAN is 192.168.1.0/24. |
| 07 | DRY_RUN_READY | DNS Resolver writer path prepared; controlled production write not executed in this checkpoint. |
| 08 | DRY_RUN_READY | DNS override writer path prepared; controlled production write not executed in this checkpoint. |

## Latest completion checkpoint
See `docs/MODULES_04_10_COMPLETION_CHECKPOINT.md`.
