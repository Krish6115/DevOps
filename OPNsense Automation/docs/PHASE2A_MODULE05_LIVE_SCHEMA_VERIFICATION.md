# Phase 2A Module 05 Live Schema Verification

## Purpose

Verify the OPNsense gateway group create/read/update/delete schema using only a temporary gateway group.

## Safety Boundary

The requested temporary object was exactly:

`__OPNSENSE_AUTOMATION_TEST_GATEWAY_GROUP__`

No production gateway group, gateway, firewall rule, NAT rule, interface, user, package, or monitor IP was intentionally modified.

## Pre-flight State

- Gateway group search endpoint succeeded.
- Gateway search endpoint succeeded.
- Existing production gateway groups: none.
- Temporary object present before test: false.
- Current WAN gateway: `WAN_DHCP`.
- Current OPT1 gateway: `OPT1_DHCP`.

Pre-flight snapshot: `docs/api_samples/phase2_module05_before.json`

## Exact Endpoints Used

- `GET /api/routing/group_settings/search`
- `GET /api/routing/settings/search_gateway`
- `POST /api/routing/group_settings/add`
- `POST /api/routing/group_settings/reconfigure`

The create endpoint was reached once and returned a validation failure before creating an object.

## Payload Schema Attempted

```json
{
  "gateway_group": {
    "name": "__OPNSENSE_AUTOMATION_TEST_GATEWAY_GROUP__",
    "descr": "Temporary schema verification object; safe to delete",
    "trigger": "down",
    "poolopts": "",
    "item": "WAN_DHCP",
    "item2": "OPT1_DHCP"
  }
}
```

## Create Result

Result: failed validation.

OPNsense returned:

```text
A valid group name must be specified. The name may only consist of the characters "a-zA-Z0-9_" and must be less than 32 characters long.
```

Root cause: the required exact test object name is longer than OPNsense permits for gateway group names.

## Apply Result

A reconfigure call returned `status=ok`, but no gateway group object existed to apply because the create request failed validation.

## Read-back Result

Final read-back confirmed:

- Gateway group count: `0`
- Temporary object present: `false`
- Gateway names still include `WAN_DHCP` and `OPT1_DHCP`

Final snapshot: `docs/api_samples/phase2_module05_after_failed_create_final.json`

## Update Result

Not executed because create failed validation and no UUID was available.

## Delete Result

Not executed because no temporary object was created.

## Production Object Comparison

No production gateway group existed before the test and none existed afterward. `WAN_DHCP` and `OPT1_DHCP` remained present.

## Rollback Status

Rollback was not required. The create operation failed validation and created no object.

## Safety Restoration Confirmation

`config.ini` remains safe:

- `dry_run = true`
- `api.read_only = true`
- `gateway_group_schema_verification_approved = false`
- `gateway_group_approved = false`

## Code Safety Fix Applied

The verifier now validates the OPNsense gateway group naming rule before attempting a future POST:

- only `A-Z`, `a-z`, `0-9`, `_`
- length must be less than 32 characters

## Final Confidence Level

`BLOCKED_BY_INVALID_TEST_OBJECT_NAME`

The gateway group endpoint and validation behavior are live-confirmed. Full temporary lifecycle requires mentor approval for a shorter valid temporary name, for example `__OPN_AUTO_TEST_GW_GROUP__`.
