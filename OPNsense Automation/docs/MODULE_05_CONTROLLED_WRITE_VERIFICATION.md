# Module 05 Controlled Write Verification Plan

## Current Status

No live write was performed. `dry_run=true`, `api.read_only=true`, and `gateway_group_schema_verification_approved=false` remain configured.

## Temporary Test Object

`__OPNSENSE_AUTOMATION_TEST_GATEWAY_GROUP__`

The schema verification helper rejects any object name that does not start with `__OPNSENSE_AUTOMATION_TEST`, and rejects configured production group names such as `PRIMARY_THEN_SECONDARY` and `SECONDARY_THEN_PRIMARY`.

## Pre-flight

- GET `/api/routing/group_settings/search`.
- Confirm no row exists with the temporary test name.
- Resolve `WAN_DHCP` and `OPT1_DHCP` from `/api/routing/settings/search_gateway`.

## Proposed Test Flow

1. POST `/api/routing/group_settings/add` with the temporary payload.
2. Search/read back and capture UUID.
3. POST `/api/routing/group_settings/set/{uuid}` with a harmless description change.
4. Read back and verify fields are preserved.
5. POST `/api/routing/group_settings/del/{uuid}`.
6. POST `/api/routing/group_settings/reconfigure`.
7. Search again and verify temporary object is removed.

## Safety Gates Required Before Execution

```ini
[automation]
dry_run = false

[api]
read_only = false

[safety]
gateway_group_schema_verification_approved = true
```

All values must be restored immediately afterward.

## Production Object Protection

The schema helper never plans controlled verification against production gateway group names. Existing production gateway groups are not modified in this phase.

## Result

Plan ready, but execution intentionally blocked pending explicit approval.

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
