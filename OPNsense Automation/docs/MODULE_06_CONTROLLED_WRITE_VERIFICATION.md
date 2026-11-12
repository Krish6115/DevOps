# Module 06 Controlled Write Verification Plan

## Current Status

No live write was performed. Production gateways were not modified.

## Preferred Strategy

Create a temporary nonproduction gateway object, verify `monitor` and `monitor_disable` behavior, then delete it. Do not test by editing `WAN_DHCP` or `OPT1_DHCP` unless specifically approved.

## Temporary Test Object

`__OPNSENSE_AUTOMATION_TEST_GATEWAY__`

## Proposed Flow

1. Pre-flight: search gateways and confirm the temporary gateway is absent.
2. Create temporary gateway using `/api/routing/settings/add_gateway`.
3. Read back with `/api/routing/settings/get_gateway/{uuid}`.
4. Update `monitor` and `monitor_disable` with `/api/routing/settings/set_gateway/{uuid}`.
5. Call `/api/routing/settings/reconfigure`.
6. Read back and verify values.
7. Delete temporary gateway using `/api/routing/settings/del_gateway/{uuid}`.
8. Reconfigure and verify absence.

## Approval Required

```ini
[automation]
dry_run = false

[api]
read_only = false

[safety]
gateway_monitor_schema_verification_approved = true
```

## Current Blocker

A temporary gateway requires a safe nonproduction gateway IP/monitor IP pair. That value must be explicitly approved because arbitrary gateway addresses can affect routing validation.

## Result

Plan ready. Production gateway monitor updates remain blocked.
