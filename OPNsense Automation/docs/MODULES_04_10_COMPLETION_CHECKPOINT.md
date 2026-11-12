# OPNsense Modules 04-10 Completion Checkpoint

## Executive Summary

This checkpoint follows the completed comprehensive audit of OPNsense Modules 01-10. The OPNsense target project was updated only where required to improve safety, gating, and dry-run correctness. The pfSense reference project remained read-only.

No production writes were performed in this checkpoint. A controlled Module 07 production write was prepared but not executed because the runtime safety reviewer rejected escalation for temporarily disabling `dry_run`/`api.read_only` without a separate exact approval and rollback execution path. The project remains locked in safe mode.

## Files Modified

- `config.ini`
  - Added module-specific approval gates: `dns_resolver_approved`, `dns_overrides_approved`, `dhcp_server_approved`, `dhcp_mappings_approved`.
  - All new gates default to `false`.

- `libs/a_00_includes_config.py`
  - Added the new module-specific gates to `ModuleApprovalConfig` and `load_config()`.
  - Existing safety behavior remains backward compatible.

- `libs/a_04_groupsUserManager.py`
  - Changed unmapped legacy privilege names from warnings to conflicts.
  - Added live privilege catalog lookup through `/api/auth/priv/search`.
  - Module 04 now refuses production writes when legacy privilege intent cannot be mapped safely to OPNsense privilege IDs.

- `libs/a_07_dnsResolver.py`
  - Added module-specific production approval gate.
  - Added controlled-write code path guarded by `dry_run=false`, `api.read_only=false`, and `dns_resolver_approved=true`.
  - Corrected OPNsense forwarding handling to use the top-level `unbound.forwarding.enabled` schema instead of an unsupported general field.
  - Ensured live POST payloads are not redacted internally; only result details are redacted.

- `libs/a_08_dnsOverrides.py`
  - Added module-specific production approval gate.
  - Added controlled create-only writer for missing host overrides.
  - Keeps hostname+domain as identity and refuses collisions/no blind overwrites.
  - Reconfigures once and verifies by semantic read-back when approved.

- `libs/a_09_dhcpServer.py`
  - Added read-only Dnsmasq backend inspection through `/api/dnsmasq/settings/get`.
  - Added production-safety blocker when active Dnsmasq IPv4 DHCP ranges exist on the same target interface.
  - Current live state has Dnsmasq DHCP active on LAN, so Kea enablement is blocked for production safety.

- `libs/a_10_dhcpMappings.py`
  - Fixed Kea subnet identity logic so reservations require the matching configured LAN subnet when the API provides subnet values.
  - Preserved older/mock fixture compatibility when no subnet value is provided.
  - Added `conflict_summary` for accurate reporting.

- `tests/test_modules_07_10.py`
  - Added regression coverage for Unbound forwarding schema, active Dnsmasq DHCP safety blocking, and matching Kea subnet UUID requirement.

## Module 04 Status

Final status: `BLOCKED_SCHEMA` / not production verified.

Reason: The legacy workbook contains pfSense privilege strings such as `User - Config: Deny Config Write` and `WebCfg - ...`. The live OPNsense privilege catalog exposes different privilege IDs/names. The module now treats unmapped privilege intent as a conflict, not a warning, because creating users/groups without accurately preserving privilege restrictions could grant the wrong access.

Production changes: none.

Next safe step: build and review an explicit pfSense-to-OPNsense privilege mapping table, then perform a separate controlled user/group write checkpoint.

## Module 06 Status

Final status remains: `BLOCKED_DYNAMIC_PERSISTENCE`.

No changes were made to gateway monitor IPs. The live state remains:

- `WAN_DHCP`: monitor empty, monitor disabled.
- `OPT1_DHCP`: monitor empty, monitor disabled.

## Module 07 Status

Final status: `DRY_RUN_READY`; controlled write path implemented but not executed.

Live dry-run shows intended changes:

- Active interface: LAN.
- Outgoing interfaces: LAN, WAN, OPT1.
- DHCP registration enabled.
- Static DHCP registration enabled.
- OPNsense forwarding enabled through top-level `unbound.forwarding.enabled`.

Production changes: none in this checkpoint.

Blocker: exact live production approval/rollback execution must be authorized separately because the safety reviewer blocked the attempted live write escalation.

## Module 08 Status

Final status: `DRY_RUN_READY`; controlled write path implemented but not executed.

Desired records from workbook:

- `office.example.com -> 192.168.200.25`
- `monitor.office.example.com -> 192.168.200.215`
- `test.office.example.com -> 192.168.200.30`

The module permits `192.168.200.x` targets because DNS host overrides may legitimately point outside the LAN subnet. No collisions were detected in live read-only state.

Production changes: none in this checkpoint.

## Module 09 Status

Final status: `BLOCKED_PRODUCTION_SAFETY`.

Live read-only evidence shows:

- Kea DHCPv4 is disabled.
- Kea has zero subnets and zero reservations.
- Dnsmasq is running.
- Dnsmasq has an active IPv4 DHCP range on LAN: `192.168.1.41-192.168.1.245`.

Root cause: enabling Kea on LAN while Dnsmasq DHCP is already active on LAN would risk competing DHCP services on the management network. The module now blocks production Kea writes until the DHCP backend migration sequence is explicitly approved.

Production changes: none.

## Module 10 Status

Final status: `BLOCKED_DEPENDENCY` / `BLOCKED_INPUT_DATA`.

Current workbook/static mapping facts:

- Raw `DHCPs` rows: 219.
- Desired mappings with serial numbers: 71.
- Valid mapping writes: 0 for current LAN target.
- Conflicts: 72 validation events.

Conflict breakdown:

- `mapping_outside_lan_subnet`: 71.
- `missing_kea_subnet`: 1.

Explanation: the 72 conflicts are not 72 unique mappings. They are 71 per-mapping subnet mismatches plus one global missing matching Kea subnet dependency. The workbook mappings use `10.0.0.x`; current configured LAN is `192.168.1.0/24`.

Production changes: none.

## Regression and Safety

Verified by safe composite:

- Modules 01-03 still run safely.
- Module 05 still resolves to `NO_OP` with approved live gateway groups.
- Module 06 remains blocked and unchanged.
- Module 07/08 remain dry-run ready.
- Module 09 now correctly blocks unsafe Kea migration due active Dnsmasq DHCP.
- Module 10 accurately reports dependency and input-data blockers.

## Test Results

- `py -m compileall .` -> PASS.
- `py -m unittest discover -s tests -v` -> PASS, 124 tests.
- `py .\composite_run.py` -> PASS in safe mode/read-only; no production writes.

## Final Safety State

- `dry_run = true`
- `api.read_only = true`
- `interface_assignment_approved = false`
- `user_manager_approved = false`
- `gateway_group_approved = false`
- `gateway_monitor_approved = false`
- `dns_resolver_approved = false`
- `dns_overrides_approved = false`
- `dhcp_server_approved = false`
- `dhcp_mappings_approved = false`
- all schema verification gates remain `false`

## Final Table

| Module | Final Status | Production Verified | Idempotent | Tests | Remaining Blocker |
| --- | --- | --- | --- | --- | --- |
| 04 | BLOCKED_SCHEMA | No | Planning only | PASS | Legacy pfSense privilege names do not map safely to live OPNsense privilege IDs |
| 06 | BLOCKED_DYNAMIC_PERSISTENCE | No | Planning only | PASS | Dynamic DHCP gateway monitor persistence unverified |
| 07 | DRY_RUN_READY | No | Writer prepared, no live write | PASS | Needs separate exact production write approval/rollback checkpoint |
| 08 | DRY_RUN_READY | No | Writer prepared, no live write | PASS | Needs separate exact production write approval/rollback checkpoint |
| 09 | BLOCKED_PRODUCTION_SAFETY | No | Planning only | PASS | Active Dnsmasq IPv4 DHCP on LAN blocks Kea enablement |
| 10 | BLOCKED_DEPENDENCY / BLOCKED_INPUT_DATA | No | Planning only | PASS | Missing matching Kea subnet plus workbook mappings outside current LAN subnet |

## Final Decision

Modules 07 and 08 are technically ready for a separately approved controlled production write. Modules 04, 09, and 10 are not safe to production-write yet. Module 06 remains intentionally outside this completion task.
