# Module 05 Implementation Status

Status: dry-run/read-only planner implemented.

## Live facts

- `primary_wan_ipv4` resolved to `WAN_DHCP`.
- `secondary_wan_airtel_ipv4` resolved to `OPT1_DHCP`.
- Desired groups planned:
  - `PRIMARY_THEN_SECONDARY`: WAN tier 1, OPT1 tier 2
  - `SECONDARY_THEN_PRIMARY`: WAN tier 2, OPT1 tier 1

## Current result

Module 05 returns `DRY_RUN` and performs no writes.

## Blocker

Gateway group write/read-back API model remains unverified.

## Phase 2A Controlled Live Verification Result

Status: `BLOCKED_BY_INVALID_TEST_OBJECT_NAME`

A controlled create request was attempted for the exact required temporary object name `__OPNSENSE_AUTOMATION_TEST_GATEWAY_GROUP__`. OPNsense rejected it with schema validation because gateway group names must contain only `a-zA-Z0-9_` and be fewer than 32 characters. The requested exact name is too long.

Final live read-back confirmed that no temporary object was created, no production gateway groups exist, and `WAN_DHCP` / `OPT1_DHCP` remain present. The verifier now performs this name validation before future POST attempts.

Next required decision: approve a shorter valid temporary object name before rerunning full create/read/update/delete lifecycle verification.

## Phase 2A Retry Controlled Live Verification Result

Status: `VERIFIED_TEMPORARY_LIFECYCLE`

The approved temporary gateway group `OPN_AUTO_TEST_GW_GROUP` completed the full live lifecycle:

1. Pre-flight read-back confirmed no existing test object.
2. Create succeeded with returned UUID `1cedf845-9494-4c03-8270-87949ac6e540`.
3. Reconfigure after create returned `status=ok`.
4. Read-back after create confirmed exactly one temporary object.
5. Update succeeded by changing only `descr`.
6. Reconfigure after update returned `status=ok`.
7. Read-back after update confirmed the same UUID and changed description.
8. Delete succeeded for the verified UUID/name pair.
9. Reconfigure after delete returned `status=ok`.
10. Final read-back confirmed the temporary object was removed.

Production gateway groups were unchanged. `WAN_DHCP` and `OPT1_DHCP` remained present. Production migration writes remain blocked by `gateway_group_approved=false`.

## Phase 2B Production Dry-Run

Module 05 now derives the production desired state from pfSense Module 05 and pfSense `config.ini`. Desired groups are `100MTATA_Th_40MAIRTEL` with sequence `12` and `40MAIRTEL_Th_100MTATA` with sequence `21`, both using trigger `down`. Live OPNsense currently has no gateway groups, so the dry-run plans CREATE for both groups. Production writes remain blocked by `dry_run=true`, `api.read_only=true`, and `gateway_group_approved=false`.


## Module 05 Production Write Result

Status: `PRODUCTION_WRITE_VERIFIED`

Timestamp: `2026-09-03 22:20:28`

The controlled production write created exactly the two approved OPNsense gateway groups and then restored safety gates.

Created objects:

- `100MTATA_Th_40MAIRTEL` UUID `b49d9ff2-e97a-4f85-a779-c84801381f14`
- `40MAIRTEL_Th_100MTATA` UUID `fd4c6d29-5c0a-4eeb-b370-db8257cc6b2d`

Verification completed:

- Pre-write live state was re-read.
- `primary_wan_ipv4` resolved to `WAN_DHCP`.
- `secondary_wan_airtel_ipv4` resolved to `OPT1_DHCP`.
- Both target gateway groups were confirmed absent before creation.
- Both groups were created through `/api/routing/group_settings/add`.
- `/api/routing/group_settings/reconfigure` returned `status=ok` exactly once after both creates.
- Read-back confirmed exact names, UUIDs, tier order, and `trigger=down`.
- No packet-loss or latency thresholds were configured.
- `WAN_DHCP` and `OPT1_DHCP` gateway fingerprints were unchanged.
- Post-write Module 05 safe-mode run returned `PASS` with `NO_OP`.

Safety gates restored:

- `dry_run=true`
- `api.read_only=true`
- `gateway_group_approved=false`
- `gateway_group_schema_verification_approved=false`

Evidence:

- `docs/MODULE_05_PRODUCTION_WRITE_VERIFICATION.md`
- `docs/api_samples/module05_production_before.json`
- `docs/api_samples/module05_production_after.json`
- `docs/api_samples/module05_production_lifecycle.json`
