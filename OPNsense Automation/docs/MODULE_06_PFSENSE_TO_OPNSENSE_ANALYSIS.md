# Module 06 Gateway Monitor IP Dry-Run Checkpoint

Timestamp: `2026-09-03 22:43:58`

## Safety State

- `dry_run=true`
- `api.enabled=true`
- `api.read_only=true`
- `gateway_monitor_approved=false`

No production write was executed. No `POST`, `PUT`, `DELETE`, GUI save/apply, or reconfigure call was made by Module 06.

## Exact pfSense Module 06 Intent

Reference source: `C:\Users\Admin\Desktop\pfSense_Installer\pfsense\Current_Script\libs\a_06_addGatewayMonitorIPs.py`.

The legacy pfSense module:

- Opens `system_gateways.php`.
- Finds each gateway by configured gateway name in the gateway table.
- Opens `system_gateways_edit.php?id=...` for that gateway.
- Reads the `monitor` input value.
- If the current monitor already equals the configured monitor IP, it skips the gateway.
- Otherwise it writes only the `monitor` field, saves, and applies changes.
- It depends on gateways already existing before execution.
- It does not create gateways, reorder gateways, create gateway groups, change DNS, change firewall rules, or intentionally change routing.

## OPNsense Equivalent Model

Live read-only API endpoints used:

- `GET /api/routing/settings/search_gateway`
- `GET /api/routing/settings/get_gateway`
- `GET /api/routing/settings/get_gateway/WAN_DHCP`
- `GET /api/routing/settings/get_gateway/OPT1_DHCP`

Official API routing documentation lists `get_gateway`, `set_gateway/{uuid}`, and `reconfigure`. The live schema exposes `gateway_item.monitor` and `gateway_item.monitor_disable`.

## Current Live Gateway States

| Gateway | Current monitor | Current monitor_disable | Desired monitor | Desired monitor_disable | Dry-run decision |
|---|---|---|---|---|---|
| `WAN_DHCP` | `` | `1` | `59.95.160.1` | `0` | `UNVERIFIED_DYNAMIC_PERSISTENCE` |
| `OPT1_DHCP` | `` | `1` | `8.8.4.4` | `0` | `UNVERIFIED_DYNAMIC_PERSISTENCE` |

## DHCP Gateway Persistence Analysis

Both target gateways are dynamic DHCP gateways:

- `WAN_DHCP`: `dynamic=True`, interface `wan`, device `vtnet0`
- `OPT1_DHCP`: `dynamic=True`, interface `opt1`, device `vtnet2`

Read-only evidence proves the fields exist and can be represented in the OPNsense gateway model. It does not prove that writing `monitor` and `monitor_disable=0` to DHCP-generated gateways is persisted after routing reconfigure, gateway refresh, or DHCP renewal.

Therefore Module 06 correctly reports `UNVERIFIED_DYNAMIC_PERSISTENCE` instead of production-ready `CHANGE`.

## Desired State

- `WAN_DHCP.monitor = 59.95.160.1`
- `WAN_DHCP.monitor_disable = 0`
- `OPT1_DHCP.monitor = 8.8.4.4`
- `OPT1_DHCP.monitor_disable = 0`

## Dry-Run Plan

Plan status: `UNVERIFIED_DYNAMIC_PERSISTENCE`

Approval gate allowed: `false`

Approval gate reasons:

- `dry_run is enabled`
- `api.read_only is enabled`
- `gateway_monitor_approved is false`
- `dynamic DHCP gateway monitor persistence is unverified`
- `gateway monitor production write not implemented in this checkpoint`

## Controlled Test Design - Not Executed

A safe validation must answer whether DHCP-generated gateway monitor settings are writable and persistent. The recommended next controlled test is:

1. Capture live snapshot for `WAN_DHCP` and `OPT1_DHCP` using `search_gateway` and `get_gateway/{name}`.
2. Confirm `gateway_monitor_approved=true`, `dry_run=false`, and `api.read_only=false` only for the test window.
3. Update one gateway at a time using `set_gateway/{uuid}` with the full existing `gateway_item` payload plus only `monitor` and `monitor_disable` changed.
4. Reconfigure once.
5. Read back using `get_gateway/{uuid}` and `search_gateway`.
6. Verify gateway remains dynamic, interface and gateway address unchanged, and monitor fields match.
7. Trigger or wait for a DHCP/gateway refresh only if approved.
8. Read back again to test persistence.
9. Roll back by restoring the pre-write `monitor` and `monitor_disable` values using the verified same UUID/name pair.
10. Reconfigure and verify rollback.

No isolated temporary DHCP gateway can be created safely from read-only evidence alone. A temporary static gateway can validate the endpoint schema, but it would not prove dynamic DHCP persistence.

## Production Implementation Readiness

Dry-run planning is ready. Production write is intentionally blocked until dynamic DHCP persistence is verified through an approved controlled write test.

## Evidence Files

- `docs/api_samples/module06_readonly_gateway_schema.json`
- `docs/api_samples/module06_live_dry_run_plan.json`

## Remaining Blockers

- Dynamic DHCP gateway monitor persistence remains unverified.
- Production Module 06 write path is not enabled.
- No DHCP refresh persistence test has been performed.

## Controlled Persistence Experiment Result

Status: `UNSAFE_TO_CREATE_TEST_GATEWAY`

The approved next-phase persistence experiment was limited to determining whether a safe isolated DHCP gateway exists. Live read-only inspection found only production `wan`, `lan`, and `opt1`, plus system/unassigned interfaces `lo0`, `enc0`, and `pflog0`. Therefore no temporary DHCP gateway was created and no production gateway was modified.

Production Module 06 write remains blocked until a non-production DHCP gateway target exists or another explicitly approved safety design is provided.

