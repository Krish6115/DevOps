# Phase 1C Interface and Gateway Migration Analysis

Date: 2026-09-01
Project: `C:\Users\Admin\Desktop\Opnsense`
Target: OPNsense CE 26.7 at `https://192.168.1.1`
Mode: read-only analysis only

## 1. Executive Summary

Phase 1C confirms that the migrated intent is a two-WAN topology: primary WAN plus one secondary WAN represented by `OPT1`. The pfSense source configuration identifies `OPT1` as the second WAN role with display name `FIBER_40MBPS_AIRTEL`, DHCP addressing, and desired gateway `FIBER_40MBPS_AIRTEL_DHCP`.

Live OPNsense discovery shows `vtnet2` exists and is up, but it is not assigned. Therefore the mapping `vtnet2 -> opt1` is a strong candidate but not yet a live fact. No write operation should proceed until a future write phase validates the interface assignment API or Selenium workflow.

No live OPNsense configuration changes were performed.

## 2. Actual pfSense Topology Discovered

Source: pfSense `config.ini`, migrated workbook audit, Modules 02/05/06/18/19.

| Role | Display Name | Addressing | Gateway | Monitor IP | Business Meaning |
|---|---|---|---|---|---|
| `WAN` | `FIBER_100MBPS_TATA` | DHCP in current migrated config | `WAN_DHCP` | `59.95.160.1` | primary WAN / Tata fiber |
| `OPT1` | `FIBER_40MBPS_AIRTEL` | DHCP | `FIBER_40MBPS_AIRTEL_DHCP` | `8.8.4.4` | secondary WAN / Airtel fiber |
| `LAN` | `LAN` | static `192.168.1.1/24` | none | none | internal LAN |

The older comments referenced three legacy WANs: `ADSL_8MBPS_AIRTEL`, `VDSL_40MBPS_AIRTEL`, and `ADSL_4MBPS_BSNL`. The current project audit shows these were intentionally mapped down to WAN + OPT1 and the third WAN was removed.

## 3. Actual OPNsense Topology Discovered

Source: `docs/api_samples/interfaces.json`, `gateways.json`, `routing.json`.

| Logical Name | Device | Description | Status | IPv4 Mode | IPv4 Address | IPv6 Mode | MAC | Assigned? | Observed Identifier |
|---|---|---|---|---|---|---|---|---|---|
| `wan` | `vtnet0` | WAN | up | DHCP | `192.168.49.41/16` | DHCP6/link-local | `bc:24:11:e5:37:b1` | yes | `wan` |
| `lan` | `vtnet1` | LAN | up | static | `192.168.1.1/24` | track6/link-local | `bc:24:11:f6:2e:a9` | yes | `lan` |
| none | `vtnet2` | Unassigned Interface | up | none | none | none/link-local disabled | `bc:24:11:50:e3:64` | no | empty |
| `lo0` | `lo0` | Loopback | up | static | `127.0.0.1/8` | static | `00:00:00:00:00:00` | yes/internal | `lo0` |
| none | `enc0` | Unassigned Interface | down | none | none | disabled | `00:00:00:00:00:00` | no/internal | empty |
| none | `pflog0` | Unassigned Interface | down | none | none | n/a | `00:00:00:00:00:00` | no/internal | empty |

Observed live gateways:

| Name | Interface | Device | Gateway | Protocol | Status | Dynamic | UUID |
|---|---|---|---|---|---|---|---|
| `WAN_DHCP6` | `wan` | `vtnet0` | dynamic IPv6 | `inet6` | Online | true | `WAN_DHCP6` |
| `WAN_DHCP` | `wan` | `vtnet0` | `192.168.0.1` | `inet` | Online | true | `WAN_DHCP` |

## 4. Interface Mapping Analysis

| pfSense Concept | Business Role | Normalized Identity | Candidate OPNsense Device | Confidence | Evidence |
|---|---|---|---|---|---|
| `WAN` | primary WAN / Tata fiber | `primary_wan_tata` | `vtnet0` | High | live `wan` is assigned to `vtnet0`; config maps first WAN role to `FIBER_100MBPS_TATA`; live gateway `WAN_DHCP` exists |
| `OPT1` | secondary WAN / Airtel fiber | `secondary_wan_airtel` | `vtnet2` | Medium | config maps second WAN role to `FIBER_40MBPS_AIRTEL`; `vtnet2` is the only unassigned physical NIC and is up; no live `opt1` yet |
| `LAN` | internal LAN | `lan` | `vtnet1` | High | live `lan` is assigned to `vtnet1` with `192.168.1.1/24`; config matches |

## 5. OPT1 Analysis

`OPT1` is introduced by the pfSense configuration source as the second entry in `WANInterfaceID = WAN, OPT1`. It is configured by Module 02 through `ensureWanInterfaceAndGateway(index)`, which iterates every WAN role, ensures the interface is assigned, configures its description/IP mode, and handles gateway selection/creation logic.

Downstream modules treat `OPT1` as a WAN-class interface, not as an internal LAN segment.

## 6. vtnet2 Analysis

Observed fact: `vtnet2` is present, physical, up, and unassigned in OPNsense.

Migration assumption: `vtnet2` is the intended OPNsense device for pfSense `OPT1` / Airtel fiber.

Confidence is Medium because the source expects one secondary WAN and live hardware has exactly one unassigned physical NIC, but no source currently binds `OPT1` explicitly to the device name `vtnet2`.

## 7. Airtel Connection Analysis

The current pfSense migration maps the secondary WAN display name to `FIBER_40MBPS_AIRTEL` and its gateway to `FIBER_40MBPS_AIRTEL_DHCP`. This is supported by:

- `config.ini`: `WANInterfaceName = FIBER_100MBPS_TATA, FIBER_40MBPS_AIRTEL`
- `config.ini`: `WANGatewayName = WAN_DHCP, FIBER_40MBPS_AIRTEL_DHCP`
- workbook audit: legacy `VDSL_40MBPS_AIRTEL` was mapped to `FIBER_40MBPS_AIRTEL`
- workbook audit: legacy `VDSL_40MBPS_AIRTELGW` was mapped to `FIBER_40MBPS_AIRTEL_DHCP`

## 8. Gateway Analysis

pfSense Module 02 is the original gateway creator/configurer. Legacy Module 02 deleted gateway row 0 and recreated gateways from config while setting WAN interfaces static. The migrated pfSense Module 02 avoids destructive deletion and only configures missing/necessary gateway relationships.

For DHCP WANs, the current pfSense Module 02 configures the interface as DHCP and does not manually create the gateway in the static gateway modal. The desired gateway name for OPT1 is still carried forward as a dependency for Modules 05/06/18/19.

In live OPNsense, the only IPv4 dynamic gateway discovered is `WAN_DHCP`. No `FIBER_40MBPS_AIRTEL_DHCP` exists yet because `opt1` is not assigned/configured.

## 9. DHCP Gateway Behavior

pfSense behavior from source:

- Legacy code manually created gateways when configuring static WANs.
- Current migrated pfSense code treats DHCP as DHCP and avoids manual gateway modal creation for DHCP interfaces.
- Dynamic gateway existence is expected after interface configuration.

OPNsense behavior observed:

- DHCP `wan` has a dynamic `WAN_DHCP` gateway.
- Dynamic gateway rows have `dynamic=true` and UUID/name equal to gateway name.
- The routing settings model returned `gateways.gateway_item = []`, while gateway search returned dynamic gateway rows. This means gateway search is required for dynamic gateway discovery.

## 10. Monitor IP Behavior

pfSense Module 06 uses gateway name as the lookup identity, opens the gateway edit page, and sets the `monitor` field. It requires every configured `WANGatewayName` to exist before it runs.

For OPNsense, monitor IP write path is not verified. The future implementation must first discover whether dynamic DHCP gateways can be edited through routing settings, whether monitor IP is part of the dynamic gateway object, and whether an apply/reconfigure endpoint is required.

## 11. Gateway Group Behavior

pfSense Module 05 depends on all gateways from `WANGatewayNames` being present as selector IDs on the gateway-group edit page. It uses `GatewayGroupSeq` values to assign gateway tiers.

Current project config defines two groups:

| Group | Sequence | Meaning |
|---|---|---|
| `100MTATA_Th_40MAIRTEL` | `12` | WAN/Tata preferred, Airtel secondary |
| `40MAIRTEL_Th_100MTATA` | `21` | Airtel preferred, WAN/Tata secondary |

In OPNsense, gateway group API/write model remains unverified.

## 12. pfSense to OPNsense Comparison

| Concept | pfSense Behavior | OPNsense Equivalent | Migration Difficulty | API Confidence | Write Path Verified? |
|---|---|---|---|---|---|
| Interface discovery | Selenium pages/config arrays | `/api/interfaces/overview/interfaces_info` | Low | High | Read only |
| OPT1 creation | `interfaces_assign.php`, add available port | likely interface assignment API or WebGUI assignment | High | Low | No |
| Interface description | `interfaces.php?if=opt1`, `descr` field | interface settings model | Medium | Medium | No |
| DHCP interface config | select DHCP in interface page | interface model field | Medium | Medium | No |
| Static interface config | fill address/subnet and gateway modal | interface model/routing model | High | Medium | No |
| DHCP gateway discovery | gateway table after interface config | `/api/routing/settings/search_gateway` | Medium | High for read | No |
| Gateway naming | configured names and dynamic names | dynamic `WAN_DHCP` observed | High | Medium | No |
| Gateway monitor IP | Module 06 edit gateway `monitor` | routing/gateway model likely, exact field unverified | High | Low | No |
| Gateway groups | gateway group edit page selector IDs | routing gateway group model/API TBD | High | Low | No |
| Default gateway | preserved after migration | `defaultgw=true` on live dynamic gateways | High risk | Medium read | No |
| Failover/load balancing | Gateway groups with tier sequences | gateway groups or policy routing equivalent | High | Low | No |

## 13. Confirmed Facts

- pfSense project source is configured for WAN + OPT1, not three active WANs.
- OPT1 is the secondary WAN concept.
- `FIBER_40MBPS_AIRTEL` is the OPT1 display/business name.
- `FIBER_40MBPS_AIRTEL_DHCP` is the intended secondary WAN gateway name.
- Module 02 introduces/configures WAN/OPT interface and gateway dependencies.
- Module 05 requires gateways before gateway groups.
- Module 06 requires gateways before monitor IP updates.
- Modules 18 and 19 consume WAN interface names, gateway names, gateway groups, and limiter queue names.
- Live OPNsense has `vtnet2` unassigned and no `opt1` logical interface.
- Live OPNsense has no `FIBER_40MBPS_AIRTEL_DHCP` gateway yet.

## 14. Migration Assumptions

- `vtnet2` is intended to become OPT1.
- Assigning/configuring OPT1 DHCP in OPNsense will create or expose a dynamic gateway for that interface.
- The desired business name `FIBER_40MBPS_AIRTEL` can be represented as interface description, even if the stable API identifier remains `opt1`.

These assumptions are not write-approved yet.

## 15. Unknowns

- Exact OPNsense write endpoint for interface assignment.
- Exact OPNsense payload for assigning `vtnet2` as `opt1`.
- Whether OPNsense allows naming/renaming DHCP-created gateways to `FIBER_40MBPS_AIRTEL_DHCP`.
- Exact monitor IP field/update endpoint for dynamic gateways.
- Exact gateway group API model and apply endpoint.
- Correct package metadata endpoint for Module 03 package mapping.

## 16. API Endpoints Confirmed

- `GET /api/core/system/status`
- `GET /api/core/initial_setup/get`
- `GET /api/interfaces/overview/interfaces_info`
- `GET /api/interfaces/settings/get`
- `GET /api/routing/settings/get`
- `GET /api/routing/settings/search_gateway`
- `GET /api/core/firmware/status`
- `GET /api/kea/dhcpv4/get`
- `GET /api/dnsmasq/settings/get`

## 17. API Endpoints Unverified

- Interface assignment create/update/apply endpoints.
- Interface-specific save/apply endpoints.
- Gateway create/update/apply endpoints.
- Gateway monitor IP write endpoint.
- Gateway group create/update/apply endpoints.
- Package search/install metadata endpoints.

## 18. Proposed Identity Strategy

### Interface

Preferred identity:

1. Business role from config: `WAN`, `OPT1`, `LAN`.
2. Live logical identifier: `wan`, `opt1`, `lan`.
3. Physical device only as validated binding: `vtnet0`, `vtnet1`, `vtnet2`.

Do not use table position.

### Gateway

Preferred identity:

1. Gateway name/UUID where stable, e.g. `WAN_DHCP`.
2. Fallback: interface + address family + dynamic/static gateway address.
3. Monitor IP is mutable configuration, not identity.

### Gateway Group

Preferred identity: gateway group name. Member identity is gateway name/UUID with tier.

## 19. Idempotency Strategy

Interface rules:

- If desired logical role exists and points to expected device: update/no-op.
- If desired logical role is missing and expected device is unassigned: create assignment.
- If desired logical role exists but points to another device: conflict, stop.
- If expected device is assigned to a different role: conflict, stop.

Gateway rules:

- If gateway exists with desired identity/settings: no-op.
- If gateway exists but has conflicting interface/address/protocol: conflict, stop.
- If missing and interface is ready: create or allow dynamic discovery, depending on verified OPNsense behavior.

Gateway group rules:

- If group exists with same members/tiers: no-op.
- If group exists with conflicting members: update only after diff and approval.
- If missing and all gateways exist: create.

## 20. Conflict Handling Strategy

Stop before writes when:

- `opt1` exists but points to a device other than expected `vtnet2`.
- `vtnet2` is already assigned to another live role.
- `FIBER_40MBPS_AIRTEL_DHCP` exists but references another interface.
- Gateway group exists with mismatched members and no approved reconciliation mode.
- Default gateway would be changed unintentionally.

## 21. Dependency Order

1. Read static config and desired topology.
2. Discover live interfaces.
3. Validate physical device availability.
4. Assign `vtnet2` to `opt1` only after write path verification.
5. Configure OPT1 as DHCP with description `FIBER_40MBPS_AIRTEL`.
6. Apply/reconfigure interface.
7. Rediscover gateways.
8. Create/rename/configure secondary gateway only if supported and safe.
9. Configure monitor IPs.
10. Create gateway groups.
11. Run downstream modules that depend on interface/gateway identity.

## 22. Future Write Plan

PRE-FLIGHT

- Ensure API credentials are present.
- Keep backup/current state snapshot.
- Verify WebGUI/API reachability.
- Verify WAN and LAN state.

CURRENT STATE SNAPSHOT

- Save interface overview.
- Save routing settings.
- Save gateway search.
- Save gateway group data once endpoint is known.
- Save relevant config values.

DISCOVERY AND VALIDATION

- Confirm `wan -> vtnet0` and `lan -> vtnet1`.
- Confirm `vtnet2` is physical, up, and unassigned.
- Confirm no existing `opt1` conflict.
- Confirm no existing conflicting Airtel gateway.

DRY-RUN DIFF

- Show planned interface assignment.
- Show planned gateway/gateway group changes.
- Show fields left untouched.

MANUAL APPROVAL GATE

- Explicit approval before turning off read-only mode.

LIVE WRITE

- Assign OPT1.
- Configure interface.
- Apply/reconfigure.
- Read back.
- Configure gateway monitor/gateway group only after gateway exists and path is verified.

ROLLBACK CONSIDERATIONS

Rollback must be state-aware. Capture original interface assignments, gateway objects, gateway groups, default route, DNS, and WebGUI access before writes. Do not blindly delete objects; only undo objects created by automation if verification fails and if deletion will not disrupt WAN/LAN/WebGUI access.

## 23. Modules Affected

| Module | Dependency | Required Before Execution? |
|---|---|---|
| 02 Basic Settings | creates/configures WAN/OPT/gateway baseline | yes |
| 05 Gateway Groups | requires all configured gateway names | yes |
| 06 Gateway Monitor IPs | requires gateways and monitor field | yes |
| 15 Dynamic DNS | depends on WAN/interface choice | likely yes |
| 18 Limiters | uses WAN interface names and gateway names | yes |
| 19 Firewall Aliases/Rules/NAT | uses WAN interface names, gateway names, gateway groups, limiter queues | yes |
| Monitoring gateway config | references OPT1 | yes before live monitoring |

## 24. Exact Blockers Before Write Implementation

- Confirm exact OPNsense interface assignment write endpoint/payload.
- Confirm whether `vtnet2` should become OPT1 in this environment.
- Confirm gateway creation/renaming behavior for DHCP interfaces.
- Confirm gateway monitor IP write endpoint/payload.
- Confirm gateway group write endpoint/payload.
- Decide whether desired OPNsense config should keep `FIBER_40MBPS_AIRTEL_DHCP` as a display/name or use the OPNsense dynamic gateway identity for OPT1 if generated differently.

## 25. Safety Statement

No live OPNsense configuration changes were made. No interface assignment, gateway creation, routing change, DHCP change, package install, firewall modification, or pfSense source edit was performed.
