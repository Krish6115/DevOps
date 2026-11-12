# OPNsense Modules 01-13 Finalization Audit

Date: 2026-09-10
Project: C:\Users\Admin\Desktop\Opnsense
pfSense reference: C:\Users\Admin\Desktop\pfSense_Installer\pfsense\Current_Script
Scope: Modules 01-13 only

## Executive Summary

Modules 01-13 were audited and pushed to the strongest safe state currently possible. No production writes were performed. Modules 11-13 were strengthened with guarded controlled-write helper paths, mock-tested read-back verification, and rollback for objects created in the same run. The remaining blockers are genuine: Module 04 needs a privilege policy decision, Module 06 needs a controlled dynamic-gateway monitor persistence test, Modules 09-10 need DHCP backend/subnet decisions, and Modules 11-13 require the FreeRADIUS plugin/API to be available before live schema verification or production writes.

## Module Final Table

| Module | Implementation | API Status | Dry Run | Idempotent | Production Verified | Final Status |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | API bootstrap/reachability detector | LIVE_VERIFIED | PASS | Yes | Yes, detector scope | COMPLETE_PRODUCTION_VERIFIED |
| 02 | Basic/interface/gateway state planner with prior controlled OPT1 workflow | LIVE_VERIFIED | DRY_RUN | Yes | Yes, controlled OPT1 scope | COMPLETE_PRODUCTION_VERIFIED |
| 03 | Package capability planner | LIVE_VERIFIED for status endpoint | PASS/no-op | Yes | Yes for current no-package config | COMPLETE_PRODUCTION_VERIFIED |
| 04 | User/group/privilege planner | LIVE_VERIFIED auth schema | DRY_RUN | Planner yes | No | REQUIRES_USER_DECISION |
| 05 | Gateway group planner/writer | LIVE_VERIFIED | PASS/NO_OP | Yes | Yes | COMPLETE_PRODUCTION_VERIFIED |
| 06 | Gateway monitor planner | LIVE_VERIFIED schema, persistence unproven | DRY_RUN | Planner yes | No | BLOCKED_DYNAMIC_PERSISTENCE |
| 07 | Unbound DNS Resolver planner/writer | LIVE_VERIFIED | DRY_RUN_READY | Planner/writer tested | No | PRODUCTION_WRITE_READY |
| 08 | Unbound DNS override planner/writer | LIVE_VERIFIED | DRY_RUN_READY | Planner/writer tested | No | PRODUCTION_WRITE_READY |
| 09 | Kea DHCP planner and controlled migration design | LIVE_VERIFIED Kea/Dnsmasq schema | BLOCKED_PRODUCTION_SAFETY | Planner yes | No | REQUIRES_USER_DECISION |
| 10 | Kea DHCP reservation planner | LIVE_VERIFIED reservation schema | BLOCKED_DEPENDENCY | Planner yes | No | REQUIRES_USER_DECISION |
| 11 | FreeRADIUS base planner/writer helper | DEPENDENCY_UNAVAILABLE live; DOC_VERIFIED endpoint family | BLOCKED_DEPENDENCY | Mock-tested | No | BLOCKED_DEPENDENCY |
| 12 | FreeRADIUS MAC identity planner/writer helper | DEPENDENCY_UNAVAILABLE live; DOC_VERIFIED endpoint family | BLOCKED_DEPENDENCY | Mock-tested | No | BLOCKED_DEPENDENCY |
| 13 | FreeRADIUS user planner/writer helper | DEPENDENCY_UNAVAILABLE live; DOC_VERIFIED endpoint family | BLOCKED_DEPENDENCY | Mock-tested | No | BLOCKED_DEPENDENCY |

## Concrete Work Completed

- Added guarded controlled-write helper paths for Modules 11-13.
- Added Module 11 snapshot, create/update client handling, reconfigure, semantic read-back, and rollback for created client/general restore on failure.
- Added Module 12 and 13 create helpers, reconfigure, semantic read-back, and rollback for users created in the same run.
- Fixed Module 12 MAC verification row shape so MAC workbook semantics are not confused with user workbook semantics.
- Added regression tests for Module 11-13 controlled writer helpers.
- Created a dedicated Module 04 privilege decision artifact.
- Captured two safe composite run evidence files.

## Remaining Blockers

### User Decision

| Module | Decision |
| --- | --- |
| 04 | Approve OPNsense privilege mapping policy for legacy deny-list privileges. |
| 09 | Choose Dnsmasq-first automation or a controlled Dnsmasq-to-Kea migration. |
| 10 | Decide whether `10.0.0.x` workbook mappings are stale, belong to another subnet/VLAN, or should target Dnsmasq reservations. |

### Production Test

| Module | Required Test |
| --- | --- |
| 06 | Controlled write/reload test to prove monitor persistence on dynamic DHCP gateways. |
| 07 | Controlled Unbound write/read-back checkpoint. |
| 08 | Controlled host override create/read-back checkpoint. |

### Plugin Dependency

| Module | Dependency |
| --- | --- |
| 11 | `os-freeradius` plugin/API must be installed/exposed. |
| 12 | Same FreeRADIUS API dependency. |
| 13 | Same FreeRADIUS API dependency. |

### Input Data

| Module | Data issue |
| --- | --- |
| 10 | 71 desired mappings target `10.0.0.x`; current LAN is `192.168.1.0/24`; no matching Kea subnet exists. |

## API Verification Matrix

| Endpoint | Module(s) | Status |
| --- | --- | --- |
| /api/core/system/status | 01 | LIVE_VERIFIED |
| /api/core/initial_setup/get | 01 | LIVE_VERIFIED |
| /api/interfaces/overview/interfaces_info | 02 | LIVE_VERIFIED |
| /api/interfaces/settings/get | 02 | LIVE_VERIFIED |
| /api/routing/settings/get | 02/05 | LIVE_VERIFIED |
| /api/routing/settings/search_gateway | 02/05/06 | LIVE_VERIFIED |
| /api/routing/group_settings/search | 05 | LIVE_VERIFIED |
| /api/routing/group_settings/add/set/del/reconfigure | 05 | LIVE_VERIFIED by prior controlled lifecycle |
| /api/routing/settings/get_gateway | 06 | LIVE_VERIFIED |
| /api/routing/settings/get_gateway/{name} | 06 | LIVE_VERIFIED |
| /api/routing/settings/set_gateway/{uuid} | 06 | SOURCE/DOC_VERIFIED, persistence unproven |
| /api/auth/group/search/get | 04 | LIVE_VERIFIED |
| /api/auth/user/search/get | 04 | LIVE_VERIFIED |
| /api/auth/priv/search | 04 | LIVE_VERIFIED |
| /api/unbound/settings/get | 07 | LIVE_VERIFIED |
| /api/unbound/settings/set | 07 | DOC/SOURCE_VERIFIED, write not executed |
| /api/unbound/service/reconfigure | 07/08 | DOC/SOURCE_VERIFIED, write not executed |
| /api/unbound/settings/searchHostOverride | 08 | LIVE_VERIFIED |
| /api/unbound/settings/getHostOverride | 08 | LIVE_VERIFIED |
| /api/unbound/settings/addHostOverride/setHostOverride/delHostOverride | 08 | DOC/SOURCE_VERIFIED, write not executed |
| /api/kea/dhcpv4/get | 09 | LIVE_VERIFIED |
| /api/kea/dhcpv4/getSubnet | 09 | LIVE_VERIFIED |
| /api/kea/dhcpv4/searchSubnet | 09/10 | LIVE_VERIFIED |
| /api/kea/dhcpv4/addSubnet/setSubnet/delSubnet | 09 | DOC/SOURCE_VERIFIED, write not executed |
| /api/kea/dhcpv4/searchReservation | 10 | LIVE_VERIFIED |
| /api/kea/dhcpv4/getReservation | 10 | LIVE_VERIFIED |
| /api/kea/dhcpv4/addReservation/setReservation/delReservation | 10 | DOC/SOURCE_VERIFIED, write not executed |
| /api/dnsmasq/settings/get | 09 | LIVE_VERIFIED |
| /api/freeradius/general/get | 11 | DEPENDENCY_UNAVAILABLE live; DOC_VERIFIED |
| /api/freeradius/general/set | 11 | DOC_VERIFIED, plugin unavailable live |
| /api/freeradius/client/search_client/add_client/set_client/del_client | 11 | DOC_VERIFIED, plugin unavailable live |
| /api/freeradius/user/search_user/add_user/set_user/del_user | 12/13 | DOC_VERIFIED, plugin unavailable live |
| /api/freeradius/service/status/reconfigure | 11-13 | DOC_VERIFIED, plugin unavailable live |

## Writer Safety Audit

| Module | Writer Safety State |
| --- | --- |
| 01 | No writer in current scope; detector only. |
| 02 | Gated controlled write exists for verified interface assignment scope. |
| 03 | Package install path is gated by capability verification, dry-run, and API read-only enforcement. |
| 04 | Writer remains blocked pending privilege decision; planner blocks unsafe privilege mappings. |
| 05 | Controlled production writer previously verified with pre-write snapshot, write, reconfigure, read-back, semantic verification, rollback design, safety restoration. |
| 06 | Write remains blocked pending dynamic gateway persistence proof. |
| 07 | Writer path includes gate, snapshot, set, reconfigure, read-back semantic verification. |
| 08 | Writer path includes gate, create-only behavior, reconfigure, read-back semantic verification, rollback for created overrides. |
| 09 | Future transaction design exists; production blocked by Dnsmasq/Kea decision. |
| 10 | Planner and rollback design exist; writer intentionally blocked by missing subnet/input decision. |
| 11 | Controlled helper includes gate-compatible flow, snapshot, set/add/update, reconfigure, read-back verification, rollback. |
| 12 | Controlled helper includes create, reconfigure, read-back verification, rollback of created users. |
| 13 | Controlled helper includes create, reconfigure, read-back verification, rollback of created users. |

## Idempotency Result

Two consecutive safe composite runs produced the same statuses and `changed=False` for every module. Production writes remained zero.

Evidence files:

- `docs/api_samples/finalization_composite_run_1.json`
- `docs/api_samples/finalization_composite_run_2.json`

## Test Results

| Command | Result |
| --- | --- |
| `py -m compileall .` | PASS |
| `py -m unittest discover -s tests -v` | PASS, 138 tests |
| Safe composite run 1 | PASS |
| Safe composite run 2 | PASS |

## Final Safety Verification

| Safety item | Result |
| --- | --- |
| dry_run | true |
| api.read_only | true |
| approval gates | false |
| production writes performed | 0 |
| pfSense reference modified | NO |
| workbook/input files modified | NO |
| Modules 14+ modified | NO |
| secrets exposed in logs/docs/tests | NO known exposure; secret values are environment references and redacted payloads. |

## Final Recommendation

The next best action is a controlled Module 03 package checkpoint to install/verify `os-freeradius` API availability. That will unblock live schema discovery for Modules 11-13 without forcing unresolved policy decisions in Modules 04, 06, 09, or 10.
