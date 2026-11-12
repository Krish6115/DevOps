# Module 02 Interface Assignment Write Design

Date: 2026-09-01
Project: `C:\Users\Admin\Desktop\Opnsense`
Target: OPNsense CE 26.7 at `https://192.168.1.1`
Phase: 1D write-design checkpoint
Mode: read-only API, dry-run

## 1. Current Live Topology

| Role | Logical Interface | Device | Status | IPv4 | Assignment State |
|---|---|---|---|---|---|
| WAN | `wan` | `vtnet0` | up | DHCP, `192.168.49.41/16` | assigned |
| LAN | `lan` | `vtnet1` | up | static, `192.168.1.1/24` | assigned |
| Candidate secondary WAN | none | `vtnet2` | up | none | unassigned |

Live gateways:

| Gateway | Interface | Device | Status | Dynamic |
|---|---|---|---|---|
| `WAN_DHCP` | `wan` | `vtnet0` | Online | true |
| `WAN_DHCP6` | `wan` | `vtnet0` | Online | true |

## 2. Desired Topology

| Business Role | Logical Interface | Candidate Device | Interface Description | Addressing | Gateway Concept | Monitor IP |
|---|---|---|---|---|---|---|
| primary WAN / Tata | `wan` | `vtnet0` | WAN / `FIBER_100MBPS_TATA` | DHCP | `WAN_DHCP` | `59.95.160.1` |
| secondary WAN / Airtel | `opt1` | `vtnet2` | `FIBER_40MBPS_AIRTEL` | DHCP | dynamic IPv4 gateway | `8.8.4.4` |
| LAN | `lan` | `vtnet1` | LAN | static `192.168.1.1/24` | none | none |

## 3. pfSense Intent

pfSense Module 02 originally introduced and configured WAN-class interfaces and gateways from the arrays in `config.ini`. In the current migrated pfSense project, the active topology is WAN + OPT1. `OPT1` is the secondary WAN and maps to the Airtel business identity.

The old destructive behavior deleted and recreated gateways. That behavior must not be copied into OPNsense.

## 4. OPNsense Mapping

| pfSense Concept | OPNsense Runtime Target | Status |
|---|---|---|
| `WAN` | `wan` on `vtnet0` | confirmed |
| `LAN` | `lan` on `vtnet1` | confirmed |
| `OPT1` | candidate `opt1` on `vtnet2` | not yet written |
| `FIBER_40MBPS_AIRTEL_DHCP` | runtime gateway discovered after DHCP on OPT1 | not yet known |

## 5. Candidate Mapping Confidence

Confidence: MEDIUM.

Evidence:

- pfSense config expects one secondary WAN role: `OPT1`.
- live OPNsense has exactly one unassigned physical NIC: `vtnet2`.
- `vtnet2` is up.
- there is no live `opt1` assignment yet.

The mapping cannot be HIGH confidence until a controlled write phase confirms `vtnet2 -> opt1` and read-back verification succeeds.

## 6. Pre-Flight Validation Matrix

| Check | PASS Condition | WARNING Condition | CONFLICT/BLOCK Condition |
|---|---|---|---|
| Candidate device present | `vtnet2` exists | n/a | `vtnet2` missing |
| Candidate device status | status is `up` | status is down/unknown | n/a unless platform requires link up |
| Candidate assignment | `vtnet2` unassigned or assigned to `opt1` | n/a | `vtnet2` assigned to another role |
| OPT1 existence | missing or mapped to `vtnet2` | n/a | mapped to another device |
| WAN mapping | `wan -> vtnet0` | n/a | WAN maps elsewhere |
| LAN mapping | `lan -> vtnet1` | n/a | LAN maps elsewhere |
| WebGUI/API dependency | LAN still reachable | n/a | LAN/WebGUI path at risk |

Current live pre-flight result: PASS for all checks, with assignment required.

## 7. Conflict Matrix

| Scenario | Classification | Behavior |
|---|---|---|
| `vtnet2` unassigned and `opt1` missing | READY_FOR_APPROVAL | dry-run plan only |
| `opt1 -> vtnet2` | ALREADY_CONFIGURED | no assignment write required |
| `opt1 -> another device` | CONFLICT | stop |
| `vtnet2` assigned to another interface | CONFLICT | stop |
| WAN no longer on `vtnet0` | BLOCK | stop |
| LAN no longer on `vtnet1` | BLOCK | stop |
| multiple DHCP gateways on `opt1` | AMBIGUOUS | stop |
| no DHCP gateway after configuration timeout | FAILURE | stop and require diagnosis |

## 8. Exact API Write Path Investigation

Authoritative OPNsense API documentation confirms GET-only read paths for interface overview/settings and POST-based writes for many model controllers. The documented Interfaces API includes overview reads and settings reconfigure/set endpoints, but physical interface assignment is not clearly verified from the official docs for this target.

Evidence:

- OPNsense API format is `/api/<module>/<controller>/<command>` and uses GET for retrieval and POST for creates/updates/actions.
- Confirmed read endpoints: `/api/interfaces/overview/interfaces_info`, `/api/interfaces/settings/get`.
- Official routing API documents gateway add/set/reconfigure/search operations under the routing settings controller.

## 9. API Evidence

Confirmed by live read-only discovery:

| Operation | Endpoint | Method | Verified |
|---|---|---|---|
| Interface overview | `/api/interfaces/overview/interfaces_info` | GET | yes |
| Interface global settings | `/api/interfaces/settings/get` | GET | yes |
| Gateway search | `/api/routing/settings/search_gateway` | GET | yes |
| Routing settings | `/api/routing/settings/get` | GET | yes |

Proposed write operations remain unverified:

| Operation | Endpoint | Method | Evidence Source | Payload Fields | Verified | Confidence | Side Effects | Rollback Concept |
|---|---|---|---|---|---|---|---|---|
| Physical interface assignment | UNKNOWN | POST likely or GUI form | official docs do not clearly confirm assignment write path | unknown | no | low | could change topology | restore prior assignment only if safe |
| Interface reconfigure | `/api/interfaces/settings/reconfigure` | POST | official Interfaces API | unknown global settings model | no live write | medium | reload interfaces | read-back and restore config snapshot if safe |
| Gateway create/update | `/api/routing/settings/add_gateway`, `/api/routing/settings/set_gateway/{uuid}` | POST | official Routing API | gateway model | no live write | medium | routing/default gateway risk | restore prior gateway object if safe |
| Gateway reconfigure | `/api/routing/settings/reconfigure` | POST | official Routing API | empty/object | no live write | medium | routing reload | read-back verification |
| Gateway monitor IP | likely gateway model field | POST | model not write-verified | unknown | no | low | monitoring/routing risk | restore prior monitor value if known |
| Gateway group | routing group endpoint TBD | POST likely | not yet captured on this target | unknown | no | low | policy routing risk | restore prior group snapshot |

## 10. GUI Fallback Analysis

GUI fallback may be required for physical interface assignment if no supported API endpoint is verified. The known GUI workflow is:

1. Open Interfaces -> Assignments.
2. Select unused physical port `vtnet2` in the addable interface dropdown.
3. Add assignment.
4. Save/apply if required.
5. Open the new OPT interface page.
6. Enable the interface.
7. Set description to `FIBER_40MBPS_AIRTEL`.
8. Set IPv4 mode to DHCP.
9. Disable IPv6 unless explicitly enabled.
10. Save/apply.
11. Read back interface and gateway state.

Do not implement Selenium fallback until the API write path is proven unavailable or unsafe.

## 11. Dry-Run Diff Design

Current deterministic dry-run output now includes:

```text
CURRENT
  wan -> vtnet0
  lan -> vtnet1
  vtnet2 -> unassigned

DESIRED
  wan -> vtnet0
  lan -> vtnet1
  opt1 -> vtnet2

PROPOSED CHANGE
  assign vtnet2 as opt1

NO CHANGE
  wan
  lan

GATEWAY DISCOVERY
  secondary_wan_airtel_ipv4 -> NOT_DISCOVERED
```

The dry-run report also includes dependencies, risks, unverified API paths, and approval gate reasons.

## 12. Manual Approval Gate

Writes are blocked unless all are true:

- `automation.dry_run = false`
- `api.read_only = false`
- `safety.interface_assignment_approved = true`
- pre-flight status is safe

Current gate result:

```text
allowed = false
reasons = dry_run is enabled, api.read_only is enabled, interface_assignment_approved is false
```

## 13. DHCP Configuration Design

The desired secondary WAN uses DHCP.

Do not assume DHCP gateway naming. Future implementation must:

1. Assign `opt1`.
2. Configure IPv4 mode as DHCP through verified API or GUI path.
3. Apply/reconfigure.
4. Wait for interface to show DHCP status/address.
5. Discover gateways associated with `opt1`.
6. Map the runtime gateway identity back to `secondary_wan_airtel_ipv4`.

## 14. Dynamic Gateway Discovery Design

Gateway abstraction:

| Layer | Identity |
|---|---|
| Business identity | `secondary_wan_airtel_ipv4` |
| Legacy desired name | `FIBER_40MBPS_AIRTEL_DHCP` |
| OPNsense runtime identity | discovered from gateway search after DHCP |

Candidate filters:

- `interface == opt1`
- `ipprotocol == inet`
- dynamic gateway behavior
- exactly one candidate

If zero candidates: verification failure.
If multiple candidates: ambiguous, stop.

## 15. Gateway Abstraction Strategy

Future modules should consume a runtime identity map instead of assuming the legacy gateway name always exists in OPNsense.

Example conceptual state:

```json
{
  "interfaces": {
    "secondary_wan_airtel": {
      "logical_interface": "opt1",
      "physical_device": "vtnet2",
      "verified": false
    }
  },
  "gateways": {
    "secondary_wan_airtel_ipv4": {
      "runtime_gateway_name": null,
      "runtime_gateway_uuid": null,
      "legacy_desired_name": "FIBER_40MBPS_AIRTEL_DHCP",
      "verified": false
    }
  }
}
```

Persistent state is not mandatory yet because `RunContext` already supports `discovered_state` and `object_ids`. Persistence can be added if later modules are executed as separate processes.

## 16. Monitor IP Design

Read path verified:

- gateway search shows monitor-related fields such as `monitor_disable` and `monitor_noroute`.

Write path unverified:

- exact monitor IP field name and gateway update payload have not been verified against live OPNsense.

Decision: do not configure monitor IP until gateway update schema is captured and write-approved.

## 17. Identity Strategy

Interface identity:

- business role: `secondary_wan_airtel`
- desired logical interface: `opt1`
- physical device: `vtnet2`

Gateway identity:

- business gateway identity: `secondary_wan_airtel_ipv4`
- runtime gateway name/UUID discovered after DHCP
- legacy name kept as desired/display reference only

Do not use array position as a live object identity.

## 18. Idempotency Matrix

| Scenario | Result |
|---|---|
| `vtnet2` unassigned and `opt1` missing | assignment required; write blocked until approval |
| `opt1 -> vtnet2` | no-op assignment |
| `opt1 -> another device` | conflict |
| `vtnet2` assigned elsewhere | conflict |
| one DHCP gateway found on `opt1` | map and verify |
| no DHCP gateway found | verification failure |
| multiple DHCP gateways found | ambiguous; stop |

## 19. Post-Write Verification

After any future write:

1. Read interface overview again.
2. Confirm `opt1` exists.
3. Confirm `opt1 -> vtnet2`.
4. Confirm `wan -> vtnet0`.
5. Confirm `lan -> vtnet1`.
6. Confirm API/WebGUI still reachable.
7. Confirm no unexpected interface reassignment occurred.
8. Rediscover gateways.
9. Confirm exactly one IPv4 gateway for `opt1` or stop.
10. Capture before/after snapshots.

Classification:

- SUCCESS: all expected states verified.
- PARTIAL_SUCCESS: assignment exists but DHCP/gateway not ready.
- FAILURE: assignment mismatch, lost read-back, or management risk.

## 20. Rollback Strategy

Before any write, capture:

- full interface overview
- interface settings
- routing settings
- gateway search rows
- default gateway status
- WebGUI/API reachability

Rollback must be conservative:

- remove only objects created by automation if verified safe
- restore prior interface assignment only when doing so cannot affect WAN/LAN management
- do not delete dynamic gateways blindly
- require manual intervention if rollback could break LAN/API access

## 21. Risks

- Interface assignment could modify topology.
- DHCP on OPT1 may not immediately acquire a lease.
- OPNsense may generate a gateway name that differs from legacy config.
- Gateway monitor IP payload is unverified.
- Gateway group payload is unverified.
- Default gateway must be preserved.

## 22. Exact Blockers Before Implementation

1. Verify exact interface assignment write path or approve Selenium fallback.
2. Approve `vtnet2 -> opt1` mapping.
3. Verify interface DHCP write/apply payload.
4. Verify dynamic gateway discovery after OPT1 DHCP.
5. Verify gateway monitor IP update payload.
6. Verify gateway group payload.
7. Decide whether later modules consume runtime gateway identity mapping or legacy gateway name.

## 23. Code Changes Made In Phase 1D

Planning-only changes:

- Added config model for interface assignment planning.
- Added `[interface_mapping]` and `[safety]` config sections.
- Added Module 02 desired-state planner.
- Added Module 02 pre-flight conflict detection.
- Added Module 02 dry-run diff output.
- Added Module 02 approval-gate evaluation.
- Added unit tests for required planning scenarios.

No live write execution was added.
