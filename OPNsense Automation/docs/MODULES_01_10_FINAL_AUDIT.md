# OPNsense Modules 01-10 Final Audit

## 1. Executive Summary

This audit covers the standalone OPNsense migration project at `C:\Users\Admin\Desktop\Opnsense`. The pfSense reference project was used read-only only. No production writes were performed during this audit, no workbook/input data was modified, and Modules 11+ were not touched.

Current result:
- Modules 01, 02, and 05 have prior controlled/live evidence.
- Module 03 is a safe no-op because no package capabilities are enabled.
- Module 04 is dry-run/planned only; no live production user/group write has been performed.
- Module 06 remains intentionally blocked for dynamic DHCP gateway monitor persistence.
- Modules 07, 08, and 09 are dry-run ready.
- Module 10 is blocked by dependency/input data: no Kea subnet UUID exists, and 71 workbook mappings are outside the configured LAN subnet.

## 2. Module 01 Audit

PFENSE INTENT -> run initial wizard, set hostname/domain/DNS/timezone/WAN/LAN/admin password, reload dashboard, reboot.

OPNSENSE IMPLEMENTATION -> read-only bootstrap/reachability module using `/api/core/system/status` and `/api/core/initial_setup/get`. It does not attempt unattended setup writes.

VERIFICATION EVIDENCE -> live API reachable in composite. This module is suitable as a bootstrap detector/checkpoint, not a full GUI wizard replacement.

Final status: COMPLETE_PRODUCTION_VERIFIED for reachability/bootstrap detection only.

## 3. Module 02 Audit

PFENSE INTENT -> DHCP range, update settings, WebGUI port/admin options, advanced firewall/network/misc settings, WAN interface/gateway rebuild, DNS gateway binding.

OPNSENSE IMPLEMENTATION -> API-first discovery and controlled assignment/configuration of OPT1. Uses Selenium only for the verified API gap in per-interface GUI configuration. Prior controlled write validated OPT1 on `vtnet2` with DHCP.

VERIFICATION EVIDENCE -> `PHASE1D_MODULE02_CONTROLLED_WRITE_VALIDATION.md`; live read-only state confirms WAN=`vtnet0`, LAN=`vtnet1`, OPT1=`vtnet2`.

Final status: COMPLETE_PRODUCTION_VERIFIED for secondary interface assignment/configuration scope; other legacy broad basic settings remain intentionally out of scope/planned.

## 4. Module 03 Audit

PFENSE INTENT -> install configured package list from `PackagesToInstall`.

OPNSENSE IMPLEMENTATION -> package capability mapping framework. No capabilities are enabled in current `config.ini`, so it returns PASS/no-op.

VERIFICATION EVIDENCE -> composite run returns PASS with no packages. Write path uses API POST only if capabilities are enabled and verified; `api.read_only=true` would block any POST before network transmission.

Final status: COMPLETE_PRODUCTION_VERIFIED for current no-op configuration.

## 5. Module 04 Audit

PFENSE INTENT -> create groups and users from workbook sheets `usergroups_previliges` and `users`, assign all privileges minus denied items, add users to groups, apply changes.

OPNSENSE IMPLEMENTATION -> API-first workbook planner. It reads current users/groups and templates, detects missing groups/unmapped privileges, and remains gated.

VERIFICATION EVIDENCE -> current composite returns DRY_RUN/PLANNED. Existing `MODULE_04_CONTROLLED_WRITE_VERIFICATION.md` is a plan only; no live production write occurred.

Final status: DRY_RUN_READY.

## 6. Module 05 Audit

PFENSE INTENT -> create gateway groups from configured names/sequences, trigger `down`, apply changes.

OPNSENSE IMPLEMENTATION -> API-first gateway identity resolution and gateway-group planning. Business identities resolve dynamically to runtime names `WAN_DHCP` and `OPT1_DHCP`.

VERIFICATION EVIDENCE -> prior production write created:
- `100MTATA_Th_40MAIRTEL`, UUID `b49d9ff2-e97a-4f85-a779-c84801381f14`, tier1 `WAN_DHCP`, tier2 `OPT1_DHCP`, trigger `down`.
- `40MAIRTEL_Th_100MTATA`, UUID `fd4c6d29-5c0a-4eeb-b370-db8257cc6b2d`, tier1 `OPT1_DHCP`, tier2 `WAN_DHCP`, trigger `down`.

No packet-loss or latency thresholds are configured. Live dry-run returns NO_OP. The brief typo `40MAIRTEL_Th_100MAIRTEL` does not match the approved/live object; approved/live is `40MAIRTEL_Th_100MTATA`.

Final status: COMPLETE_PRODUCTION_VERIFIED.

## 7. Module 06 Audit

PFENSE INTENT -> set gateway monitor IPs for WAN gateways by editing gateway IDs and applying changes.

OPNSENSE IMPLEMENTATION -> API-first monitor planner using resolved gateway identities and gateway detail read-back. It refuses to claim success for DHCP/dynamic gateways because monitor persistence after gateway refresh is not proven.

VERIFICATION EVIDENCE -> live read-only state confirms `WAN_DHCP.monitor=''`, `WAN_DHCP.monitor_disable='1'`, `OPT1_DHCP.monitor=''`, `OPT1_DHCP.monitor_disable='1'`. Module returns `UNVERIFIED_DYNAMIC_PERSISTENCE`.

Final status: BLOCKED_DYNAMIC_PERSISTENCE.

## 8. Module 07 Audit

PFENSE INTENT -> configure Unbound active/outgoing interfaces, forwarding, DHCP registration, static DHCP registration, save/apply.

OPNSENSE IMPLEMENTATION -> Unbound API planner using `/api/unbound/settings/get`; builds payload from current live schema and changes only owned fields. It preserves forwarding only if the schema exposes it.

VERIFICATION EVIDENCE -> live GET succeeds; unit/negative tests cover schema, interface options, NO_OP, and payload planning. Live dry-run returns `DRY_RUN_READY` with 0 conflicts.

Final status: DRY_RUN_READY.

## 9. Module 08 Audit

PFENSE INTENT -> create DNS host overrides from `dns_overrides`; legacy reset mode could delete existing overrides.

OPNSENSE IMPLEMENTATION -> Unbound host override API planner using hostname+domain identity. It validates target IPs, duplicates, and collisions and never deletes unrelated overrides.

VERIFICATION EVIDENCE -> workbook has 3 desired DNS overrides; live current overrides count is 0; plan has 3 creates and 0 conflicts. `192.168.200.x` targets are preserved because DNS overrides can legitimately point outside the local LAN and the legacy workbook contains them.

Final status: DRY_RUN_READY.

## 10. Module 09 Audit

PFENSE INTENT -> set DHCP lease timers only: `deftime=31536000`, `maxtime=31536001`.

OPNSENSE IMPLEMENTATION -> Kea DHCPv4 API planner. Since Kea requires an explicit subnet object, the planner builds the minimum required desired state from `config.ini`: LAN interface, `192.168.1.0/24`, pool `192.168.1.220-192.168.1.250`, router `192.168.1.1`, DNS servers from config, and valid lifetime `31536000`.

VERIFICATION EVIDENCE -> live schema verified with `/api/kea/dhcpv4/get`, `/api/kea/dhcpv4/getSubnet`, `/api/kea/dhcpv4/searchSubnet`; official docs confirm add/set/delete/reconfigure endpoints. Live state: Kea disabled, zero subnets, zero reservations. Plan status is `DRY_RUN_READY` with no conflicts.

Safety note -> schema is verified, but production activation touches LAN DHCP and requires a separate explicit write checkpoint. Lack of isolated test interface does not invalidate the code/schema.

Final status: DRY_RUN_READY.

## 11. Module 10 Audit

PFENSE INTENT -> create DHCP static mappings from `DHCPs`; identity is MAC address.

OPNSENSE IMPLEMENTATION -> Kea reservation planner keyed by MAC. It validates MAC/IP format, duplicate desired MAC/IP, subnet membership, dynamic-pool overlap, existing MAC conflict, and missing subnet UUID.

VERIFICATION EVIDENCE -> workbook has 219 raw non-empty rows, 71 desired mappings with serial numbers. Conflict breakdown is:
- `mapping_outside_lan_subnet`: 71
- `missing_kea_subnet`: 1

There are 72 conflicts for 71 mappings because one global dependency conflict is counted in addition to one per-mapping subnet mismatch for every desired mapping. This is not duplicate counting; it separates dependency failure from input scope mismatch.

Final status: BLOCKED_INPUT_DATA.

## 12. Cross-Module Dependency Audit

Current order is `01, 02, 03, 04, 05, 06, 09, 10, 07, 08`.

This order is correct and conservative:
- 02 establishes interface/gateway identity required by 05/06.
- 05 gateway groups require runtime gateway names from 02.
- 06 requires gateway identities from 02/05 context but is isolated and does not block DNS.
- 09 should precede 10 because reservations require a subnet UUID.
- 10 should precede 07/08 if Unbound static DHCP registration is expected to consume DHCP reservation state.
- 07 before 08 is also valid because host overrides are Unbound objects.

No circular dependency found. Modules 01-10 are represented exactly once in `composite_run.py`.

## 13. Input Data Audit

`DataFetcher` uses one normalized row model for local Excel and Google Sheets. Local source defaults to `pf_opn_xls.xls` when `pf.xls` is absent. Values are string-cleaned, integer floats are normalized, and expected column counts are centralized.

Inputs used:
- Module 04: `usergroups_previliges`, `users`
- Module 08: `dns_overrides`
- Module 10: `DHCPs`
- Module 07/09: `config.ini`

Data mismatch: Module 10 DHCP reservations are `10.0.0.x`, while active configured LAN DHCP scope is `192.168.1.0/24`. No source evidence in Modules 09/10 proves a separate `10.0.0.0/24` DHCP scope exists.

## 14. API/Schema Audit

API client is centralized in `a_00_includes_functions.py`:
- Basic auth uses environment-resolved API key/secret.
- Secrets are redacted in structured results.
- `read_only=true` rejects non-GET before transport/network execution.
- HTTP and JSON errors are logged and wrapped as `ApiError`.
- SSL verification is configurable and currently disabled for the lab self-signed firewall.

Verified live read-only endpoint families:
- Core system
- Interfaces
- Routing/gateways/groups
- Auth users/groups templates
- Unbound settings/host overrides
- Kea DHCPv4 settings/subnet/reservation/service

## 15. Safety/Write-Path Audit

No production writes occurred during this audit.

Write paths found:
- Module 02 interface assignment and GUI fallback: gated by `dry_run`, `api.read_only`, and `interface_assignment_approved`.
- Module 03 package install: only reached when package capabilities are enabled/verified; `api.read_only` blocks POST.
- Module 05 production/schema writer helpers: separate gated utilities; not invoked by composite in this audit.
- Module 06 monitor write endpoints are documented/planned only in module runner; production write intentionally blocked.
- Modules 07-10 runners perform GET only.

## 16. Idempotency Audit

Object identities:
- Module 01: management/API reachability state.
- Module 02: logical interface/device mapping, especially OPT1=`vtnet2`.
- Module 03: package capability/package name.
- Module 04: group/user name; privilege text mapping still needs controlled schema write before production.
- Module 05: gateway group name plus UUID and exact member fields.
- Module 06: resolved gateway identity plus detail payload.
- Module 07: Unbound singleton settings object.
- Module 08: hostname + domain.
- Module 09: Kea subnet CIDR plus future UUID.
- Module 10: MAC address.

Ambiguities: Module 06 dynamic gateway monitor persistence; Module 10 workbook scope.

## 17. Rollback Audit

Rollback is strongest where controlled writes were designed or executed:
- Module 02 has read-back and safety-gate restoration, but broad rollback is not fully generalized.
- Module 05 has production create rollback protections and final read-back evidence.
- Module 06 has rollback plan only; no production write.
- Module 07 has full payload restore plan, not live-tested.
- Module 08 has create/delete and update restore plan, not live-tested.
- Module 09 has general restore, create delete, and subnet update restore plan, not live-tested.
- Module 10 has reservation create/delete/update restore plan, blocked before write.

## 18. Test Coverage Audit

The test suite includes unit, planning, schema, negative, safety-gate, API-client, production-writer, and regression-style tests. Current count: 121 tests.

Important untested live paths:
- Module 04 production user/group write.
- Module 06 dynamic gateway monitor persistence.
- Module 07/08/09/10 production write/read-back/idempotency.

These are correctly blocked pending explicit write checkpoints.

## 19. Documentation Audit

Documentation exists for Modules 01-10 and key checkpoints. One stale Module 09 analysis sentence was corrected to reflect that Kea schema is now verified for dry-run planning. Stale API evidence files were refreshed for current Module 09/10 classifications.

## 20. Live Read-Only Regression

Live read-only API confirms:
- WAN: `vtnet0`, up.
- LAN: `vtnet1`, up.
- OPT1: `vtnet2`, up.
- Gateway groups match approved production state.
- Gateway monitor fields remain empty/disabled.
- Kea remains disabled with zero subnets and zero reservations.
- Unbound APIs are reachable.

## 21. Final Test Results

Commands run:
- `py -m compileall .` -> PASS
- `py -m unittest discover -s tests -v` -> PASS, 121 tests
- `py .\composite_run.py` -> PASS in safe mode

Composite final statuses:
- 01 PASS
- 02 DRY_RUN
- 03 PASS
- 04 DRY_RUN
- 05 PASS / NO_OP
- 06 DRY_RUN / UNVERIFIED_DYNAMIC_PERSISTENCE
- 09 DRY_RUN / DRY_RUN_READY
- 10 BLOCKED_DEPENDENCY
- 07 DRY_RUN / DRY_RUN_READY
- 08 DRY_RUN / DRY_RUN_READY

## 22. Final Module Status Table

| Module | Implementation | Schema | Tests | Dry-run | Production | Blocker | Final Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | API reachability/bootstrap detector | Verified live | Covered | PASS | Reachability verified | None for detector scope | COMPLETE_PRODUCTION_VERIFIED |
| 02 | Interface/gateway planning plus gated OPT1 GUI fallback | Verified for controlled scope | Covered | DRY_RUN | OPT1 controlled write previously verified | Broad legacy settings intentionally not implemented | COMPLETE_PRODUCTION_VERIFIED |
| 03 | Package capability planner | Firmware API verified for discovery | Covered | PASS/no-op | No packages enabled | None for current config | COMPLETE_PRODUCTION_VERIFIED |
| 04 | User/group planner | Auth search/template verified | Covered | DRY_RUN | Not written | Production user/group write unapproved | DRY_RUN_READY |
| 05 | Gateway group planner/writer | Routing group API verified | Covered | NO_OP | Production create verified | None | COMPLETE_PRODUCTION_VERIFIED |
| 06 | Gateway monitor planner | Gateway detail schema verified | Covered | DRY_RUN | Not written | Dynamic DHCP persistence | BLOCKED_DYNAMIC_PERSISTENCE |
| 07 | Unbound resolver planner | Unbound settings verified | Covered | DRY_RUN_READY | Not written | Write checkpoint not approved | DRY_RUN_READY |
| 08 | Unbound host override planner | Host override API verified | Covered | DRY_RUN_READY | Not written | Write checkpoint not approved | DRY_RUN_READY |
| 09 | Kea DHCP planner | Kea schema verified | Covered | DRY_RUN_READY | Not written | LAN DHCP production safety checkpoint needed | DRY_RUN_READY |
| 10 | Kea reservation planner | Reservation endpoints verified | Covered | BLOCKED_DEPENDENCY | Not written | Missing Kea subnet + input scope mismatch | BLOCKED_INPUT_DATA |

## Absolute Safety Confirmation

Final safety state:
- `dry_run = true`
- `api.read_only = true`
- `interface_assignment_approved = false`
- `user_manager_approved = false`
- `gateway_group_approved = false`
- `gateway_monitor_approved = false`
- `gateway_monitor_schema_verification_approved = false`

No production writes occurred during this audit. No pfSense files were modified. No workbook/input data was modified. Modules 11+ were not touched.
