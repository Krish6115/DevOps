# OPNsense Migration Traceability - Modules 01 to 13

Date: 2026-09-08

This document extends the existing Modules 01-10 traceability without replacing the historical audit documents.

## Execution Order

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
11. 11 FreeRADIUS Base
12. 12 FreeRADIUS MACs
13. 13 FreeRADIUS Users

## Status Table

| Module | Status | Implementation | Production Verified? | Blocker |
| --- | --- | --- | --- | --- |
| 01 | COMPLETE_PRODUCTION_VERIFIED | API reachability/bootstrap detector | Yes, detector scope | None |
| 02 | COMPLETE_PRODUCTION_VERIFIED | Interface/basic-state planner plus controlled OPT1 workflow | Yes, controlled scope | Broad legacy settings remain out of scope |
| 03 | COMPLETE_PRODUCTION_VERIFIED | Package capability planner | Yes for current no-package config | FreeRADIUS capability not enabled/installed |
| 04 | REQUIRES_USER_DECISION | User/group planner | No | Privilege mapping requires approval |
| 05 | COMPLETE_PRODUCTION_VERIFIED | Gateway group planner/writer | Yes | None |
| 06 | BLOCKED_WITH_EVIDENCE | Gateway monitor planner | No | Dynamic gateway monitor persistence unproven |
| 09 | REQUIRES_USER_DECISION | DHCP backend planner | No | Dnsmasq vs Kea decision required |
| 10 | REQUIRES_USER_DECISION | DHCP reservation planner | No | Workbook 10.0.0.x vs LAN 192.168.1.0/24 and missing subnet UUID |
| 07 | DRY_RUN_READY | Unbound resolver planner | No | Production write approval pending |
| 08 | DRY_RUN_READY | Unbound host override planner | No | Production write approval pending |
| 11 | BLOCKED_DEPENDENCY | FreeRADIUS base planner | No | FreeRADIUS API returns 404 |
| 12 | BLOCKED_DEPENDENCY | FreeRADIUS MAC planner | No | FreeRADIUS API returns 404 |
| 13 | BLOCKED_DEPENDENCY | FreeRADIUS user planner | No | FreeRADIUS API returns 404 |

## Safety State

- `dry_run = true`
- `api.read_only = true`
- all approval gates false
- no production writes in the Modules 11-13 implementation checkpoint
- pfSense reference remained read-only
- workbook/input files were not modified
- Modules 14+ were not modified

## Next Step

Enable and verify the `os-freeradius` package capability through a dedicated Module 03 controlled package checkpoint. After the plugin API is available, rerun Modules 11-13 read-only to capture real schemas and decide whether Module 12 MAC-auth should remain mapped to FreeRADIUS users or use a newly exposed dedicated MAC mechanism.
