# Module 06 Dynamic Gateway Persistence Test

Timestamp: `2026-09-03 22:59:24`

## Final Decision

`UNSAFE_TO_CREATE_TEST_GATEWAY`

The controlled persistence experiment was not executed because the live OPNsense environment does not contain a safe isolated DHCP gateway target.

## Hypothesis

OPNsense may allow `gateway_item.monitor` and `gateway_item.monitor_disable` to be configured for dynamically generated DHCP gateways, but production automation must prove that the values persist after routing reconfigure and DHCP/gateway refresh before Module 06 writes to production gateways.

## Test Environment

- Target: `https://192.168.1.1`
- Platform: OPNsense CE 26.7
- Safety state during test:
  - `dry_run=true`
  - `api.read_only=true`
  - `gateway_monitor_approved=false`

## Source/API Evidence

Read-only live endpoints used:

- `GET /api/interfaces/overview/interfaces_info`
- `GET /api/routing/settings/search_gateway`
- `GET /api/routing/group_settings/search`
- `GET /api/routing/settings/get_gateway`
- `GET /api/routing/settings/get_gateway/WAN_DHCP`
- `GET /api/routing/settings/get_gateway/OPT1_DHCP`

OPNsense routing API documentation lists gateway read/write resources including `get_gateway`, `set_gateway/{uuid}`, and `reconfigure`.

The OPNsense gateway model includes `monitor`, `monitor_disable`, `monitor_noroute`, and related monitor fields. The manual describes `Disable Gateway Monitoring` and `Monitor IP` as gateway settings and notes that dynamic gateways are derived from interface router state such as `/tmp/[interface]_router` or `/tmp/[interface]_routerv6`.

## Live Interface Feasibility

Current interfaces:

- `wan` / `vtnet0` / production / up
- `lan` / `vtnet1` / production / up
- `opt1` / `vtnet2` / production / up
- `lo0` / system-only
- `enc0` / unassigned / down
- `pflog0` / unassigned / down

No non-production assigned interface with a dynamic DHCP gateway exists.

## Production Object Protection

Production gateways were verified and not modified:

- `WAN_DHCP`
- `OPT1_DHCP`

Module 05 gateway groups were verified and not modified:

- `100MTATA_Th_40MAIRTEL`: Tier 1 `WAN_DHCP`, Tier 2 `OPT1_DHCP`, trigger `down`
- `40MAIRTEL_Th_100MTATA`: Tier 1 `OPT1_DHCP`, Tier 2 `WAN_DHCP`, trigger `down`

## Why No Write Was Performed

The user-approved experiment required a safe isolated DHCP gateway. The current firewall has only production DHCP gateways. Using `WAN_DHCP` or `OPT1_DHCP` would test against production routing objects and could affect gateway health, failover behavior, or default route selection.

Creating a new test interface/gateway would itself be a configuration write outside the authorized experiment, and the only unassigned devices are not safe DHCP test interfaces.

## Exact API Operations Performed

Read-only only:

- Interface inventory read
- Gateway inventory read
- Gateway group inventory read
- Gateway detail reads

No `POST`, `PUT`, `DELETE`, `reconfigure`, GUI save/apply, service restart, DHCP refresh, or gateway-group modification was executed.

## Test Payloads

No write payload was submitted.

The planned production-style payload remains documented in `docs/api_samples/module06_live_dry_run_plan.json`, but it was not sent.

## DHCP/Gateway Refresh Mechanism

No refresh was executed. Because no safe isolated DHCP gateway exists, a refresh would have involved production gateways and was not permitted.

## Rollback

Rollback was not required because no write occurred.

## Conclusion

`UNSAFE_TO_CREATE_TEST_GATEWAY`

Production Module 06 monitor-IP writes remain blocked. The safe next evidence path is to add or assign a non-production test interface with DHCP, confirm it has a dynamic gateway that is not in any production gateway group and cannot become default, then rerun this persistence test.

## Evidence Files

- `docs/api_samples/module06_isolated_test_feasibility.json`
- `docs/api_samples/module06_dynamic_gateway_persistence_feasibility.json`
- `docs/api_samples/module06_readonly_gateway_schema.json`
- `docs/api_samples/module06_live_dry_run_plan.json`
