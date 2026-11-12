# Migration Traceability - OPNsense Modules 01-06

| Module | pfSense Intent | OPNsense Implementation | Write Status | Key Risk |
|---|---|---|---|---|
| 01 | Initial wizard/bootstrap | API reachability/bootstrap discovery | No writes | First-boot workflow still separate |
| 02 | Basic settings and interface topology | API-first discovery plus controlled OPT1 assignment/config fallback | Controlled write validated then safety gate closed | Routing/interface safety |
| 03 | Package installation | Capability-driven package planner | No packages enabled | Package names/install behavior need approval |
| 04 | Groups and users | Auth API discovery and dry-run plan | Write unverified | Privilege text mapping |
| 05 | Gateway groups | Gateway identity resolver and dry-run group plan | Write unverified | Gateway group API model |
| 06 | Gateway monitor IPs | Gateway identity resolver and dry-run monitor plan | Write unverified | Dynamic gateway monitor behavior |

## Gateway Identity Mapping

| Business Identity | pfSense Runtime | OPNsense Runtime | Evidence |
|---|---|---|---|
| `primary_wan_ipv4` | `WAN_DHCP` | `WAN_DHCP` | Live `/api/routing/settings/search_gateway` |
| `secondary_wan_airtel_ipv4` | `FIBER_40MBPS_AIRTEL_DHCP` | `OPT1_DHCP` | Live `/api/routing/settings/search_gateway` after OPT1 DHCP enablement |

## Safety State

- `dry_run=true`
- `api.read_only=true`
- `interface_assignment_approved=false`
- `user_manager_approved=false`
- `gateway_group_approved=false`
- `gateway_monitor_approved=false`

## Phase 2 Controlled Write-Schema Verification Status

| Module | Schema Evidence | Controlled Write Plan | Live Write | Safety Gate |
|---|---|---|---|---|
| 04 | `docs/MODULE_04_API_SCHEMA_EVIDENCE.md` | `docs/MODULE_04_CONTROLLED_WRITE_VERIFICATION.md` | Not performed | `user_manager_schema_verification_approved=false` |
| 05 | `docs/MODULE_05_API_SCHEMA_EVIDENCE.md` | `docs/MODULE_05_CONTROLLED_WRITE_VERIFICATION.md` | Not performed | `gateway_group_schema_verification_approved=false` |
| 06 | `docs/MODULE_06_API_SCHEMA_EVIDENCE.md` | `docs/MODULE_06_CONTROLLED_WRITE_VERIFICATION.md` | Not performed | `gateway_monitor_schema_verification_approved=false` |

Phase 2 adds schema verification gates that are separate from production migration approvals. The project remains in safe mode with `dry_run=true` and `api.read_only=true`.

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


## Module 05 Production Write Verification

Status: `PASS`

Timestamp: `2026-09-03 22:20:28`

The approved Module 05 production write was executed against OPNsense only. The pfSense reference project remained read-only.

| Gateway Group | Tier 1 | Tier 2 | Trigger | UUID | Verification |
|---|---|---|---|---|---|
| `100MTATA_Th_40MAIRTEL` | `WAN_DHCP` | `OPT1_DHCP` | `down` | `b49d9ff2-e97a-4f85-a779-c84801381f14` | PASS |
| `40MAIRTEL_Th_100MTATA` | `OPT1_DHCP` | `WAN_DHCP` | `down` | `fd4c6d29-5c0a-4eeb-b370-db8257cc6b2d` | PASS |

Post-write Module 05 dry-run/read-only verification returned `NO_OP`, confirming idempotent desired state. Module 06 and later modules were not executed.

Current safety state after write:

- `dry_run=true`
- `api.read_only=true`
- `gateway_group_approved=false`
- `gateway_group_schema_verification_approved=false`


## Module 06 Gateway Monitor IP Dry-Run Checkpoint

Status: `UNVERIFIED_DYNAMIC_PERSISTENCE`

Module 06 now performs detailed read-only gateway inspection through `get_gateway/{uuid_or_name}` before planning monitor changes. Live state shows `WAN_DHCP` and `OPT1_DHCP` are dynamic DHCP gateways with empty monitor fields and `monitor_disable=1`. Desired state is `WAN_DHCP -> 59.95.160.1` and `OPT1_DHCP -> 8.8.4.4`, with `monitor_disable=0` required for active monitoring.

Production writes remain blocked because dynamic DHCP gateway monitor persistence cannot be proven through read-only API calls. Module 05 gateway groups were not modified.

## Module 06 Dynamic Gateway Persistence Experiment

Status: `UNSAFE_TO_CREATE_TEST_GATEWAY`

No isolated DHCP gateway target exists in the current OPNsense topology. `WAN_DHCP` and `OPT1_DHCP` are production gateways and were not modified. Module 05 gateway groups remain unchanged. Module 06 production writes remain blocked.

