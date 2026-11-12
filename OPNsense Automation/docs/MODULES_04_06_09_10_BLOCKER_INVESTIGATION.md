# OPNsense Modules 04/06/09/10 Blocker Investigation

Date: 2026-09-08
Project: C:\Users\Admin\Desktop\Opnsense
pfSense reference: C:\Users\Admin\Desktop\pfSense_Installer\pfsense\Current_Script
Checkpoint type: read-only investigation and design resolution

## 1. Executive Summary

This checkpoint investigated the remaining blockers for OPNsense Modules 04, 06, 09, and 10 using current source code, prior audit documents, live read-only API evidence, and the pfSense reference project. No production writes were performed. The result is that none of the four blockers should be forced into production today without either an explicit user/mentor decision or a separate controlled write test. Module 04 requires privilege-mapping approval, Module 06 requires a controlled persistence test for dynamic DHCP gateway monitor fields, Module 09 requires a DHCP backend decision because Dnsmasq is already serving LAN DHCP, and Module 10 requires a data/topology decision because the workbook reservations target 10.0.0.x while the current LAN is 192.168.1.0/24.

## 2. Module 04 - Groups and User Manager

### Legacy intent

The pfSense reference Module 04 creates user groups from the `usergroups_previliges` worksheet, then creates users from the `users` worksheet. The legacy group privilege model is broad: it starts from available privileges and removes workbook-defined denied privileges. This is not a simple allow-list. It is closer to "grant broad access except these denied items."

Observed desired groups:

| Group | Workbook denied privileges |
| --- | ---: |
| old_network_adm_grp | 26 |
| network_adm_grp | 1 |

Observed desired user:

| User | Group | Full name | Password logged? |
| --- | --- | --- | --- |
| network_admin | network_adm_grp | Network Admin | No, redacted |

### OPNsense privilege schema

Read-only API endpoint used: `/api/auth/priv/search`.

Live OPNsense privilege catalog count: 143.

Examples from the live schema include:

| OPNsense privilege ID | OPNsense label |
| --- | --- |
| page-all | All pages |
| user-config-readonly | System: Deny config write |
| page-services-captiveportal | Services: Captive Portal |
| page-services-dnsresolver | Services: Unbound DNS: General |

The live privilege schema is different from pfSense legacy privilege names such as `WebCfg - ...` and `User - ...`. Some entries have plausible semantic equivalents. Some have only broad candidates. Some have no observed equivalent.

### Mapping table

| Legacy pfSense privilege | OPNsense candidate | Match type | Evidence | Safe? |
| --- | --- | --- | --- | --- |
| User - Config: Deny Config Write | user-config-readonly / System: Deny config write | SEMANTIC_MATCH | Live privilege label directly represents deny config write semantics. | Yes |
| User - System: Copy files (scp) | None observed | NO_MATCH | No live OPNsense privilege with equivalent SCP copy semantics was found in `/api/auth/priv/search`. | No |
| WebCfg - All pages | page-all / All pages | SEMANTIC_MATCH | Live privilege label is equivalent at the broad all-pages level. | Yes |
| WebCfg - Services: Captive Portal | page-services-captiveportal / Services: Captive Portal | SEMANTIC_MATCH | Live privilege exposes Captive Portal page access. | Yes |
| Captive Portal subpage privileges such as Allowed Hosts, Allowed IPs, Edit MAC Addresses, File Manager, Vouchers | page-services-captiveportal | POSSIBLE_MATCH | OPNsense appears to expose broader Captive Portal privilege rather than the same fine-grained pfSense legacy subpage names. | No without approval |
| WebCfg - Services: Cron package | None observed | NO_MATCH | No equivalent OPNsense privilege found in the live catalog. | No |
| WebCfg - Services: FreeRADIUS | None observed | NO_MATCH | No equivalent OPNsense privilege found in the live catalog. | No |
| WebCfg - Status: Captive Portal and voucher status privileges | None observed | NO_MATCH | No equivalent status/voucher privileges found in the live catalog. | No |
| WebCfg - System: User Manager / Add Privileges / Settings / Password Manager | None observed | NO_MATCH | No exact or defensible semantic equivalent found in the live catalog. | No |

Mapping summary from evidence file:

| Match type | Count |
| --- | ---: |
| SEMANTIC_MATCH | 4 |
| POSSIBLE_MATCH | 11 |
| NO_MATCH | 12 |

### Ambiguous/unmapped privileges

The blocker is genuine. Substituting broader OPNsense privileges would change the security model and could grant more access than the legacy deny-list intended. The current implementation correctly treats unmapped legacy privilege text as a conflict and refuses production writes.

### Final status

`REQUIRES_USER_DECISION`

### Exact next action

A mentor/user must approve a privilege strategy before any production user/group write:

1. Use broad OPNsense privileges where fine-grained legacy privileges no longer exist, or
2. Reduce/alter group privilege intent for OPNsense, or
3. Leave user/group automation blocked until an equivalent privilege policy is manually defined.

No automatic substitution should be made.

## 3. Module 06 - Gateway Monitor IPs

### Live gateway state

Read-only API endpoints used:

- `/api/routing/settings/search_gateway`
- `/api/routing/settings/get_gateway`
- `/api/routing/settings/get_gateway/WAN_DHCP`
- `/api/routing/settings/get_gateway/OPT1_DHCP`

Current production gateways:

| Gateway | Interface | Dynamic | Current monitor | monitor_disable | Desired monitor |
| --- | --- | --- | --- | --- | --- |
| WAN_DHCP | wan | true | empty | 1 | 59.95.160.1 |
| OPT1_DHCP | opt1 | true | empty | 1 | 8.8.4.4 |

The live API exposes `monitor` and `monitor_disable` fields for these gateways. However, both gateways are DHCP/dynamic objects.

### Dynamic gateway behavior

OPNsense documentation and observed API schema show that DHCP gateways are dynamic gateway objects, commonly named like `WAN_DHCP`, and derive runtime gateway details from interface/DHCP state. The module can build a candidate `set_gateway/{uuid}` payload, but read-only evidence cannot prove whether the monitor IP field persists after DHCP renewal, gateway refresh, or interface reload.

### Persistence conclusion

Persistence is not conclusively proven. The current project has only production `wan`, `lan`, and `opt1` interfaces and no safe isolated DHCP gateway on which to run a write/reload persistence test.

### Why live test was not safe in this checkpoint

The requested monitor updates target production WAN gateways. A valid persistence test would require a POST, reconfigure, read-back, and then some form of DHCP/gateway refresh verification. That is outside this checkpoint's read-only rules and could affect routing/monitoring behavior on live WAN paths.

### Final status

`BLOCKED_WITH_EVIDENCE`

### Exact next action

Authorize a separate controlled production persistence test for Module 06, or provide a non-production DHCP interface/gateway for lifecycle verification. The current implementation should remain blocked until this is proven.

## 4. Module 09 - DHCP Server

### Current Dnsmasq state

Read-only evidence shows Dnsmasq is running and configured for LAN DHCP:

| Backend | State | Evidence |
| --- | --- | --- |
| Dnsmasq DNS/DHCP | Running | `/api/core/service/search` reported dnsmasq running. |
| Dnsmasq LAN IPv4 range | Active | `192.168.1.41-192.168.1.245` on LAN. |
| Dnsmasq LAN IPv6 range | Present | `::1000-::2000` on LAN. |

### Current Kea state

| Kea item | Current state |
| --- | --- |
| Kea service status | disabled |
| Kea DHCPv4 enabled | 0 |
| Kea interfaces | none selected |
| Kea DHCPv4 subnet count | 0 |
| Kea reservations | 0 |

### Desired Kea plan from configuration

| Field | Desired value |
| --- | --- |
| Interface | lan |
| Subnet | 192.168.1.0/24 |
| Pool | 192.168.1.220-192.168.1.250 |
| Router | 192.168.1.1 |
| DNS servers | 8.8.8.8, 8.8.4.4, 4.2.2.2 |
| Lifetime | 31536000 |

### Conflict analysis

The desired Kea pool overlaps the active Dnsmasq LAN pool from `192.168.1.220` through `192.168.1.245`. OPNsense documentation identifies Dnsmasq, Kea, and ISC DHCP as alternate DHCP services that cannot safely serve the same interface at the same time. Enabling Kea while Dnsmasq DHCP is active on LAN risks competing DHCP replies on the management network.

### Supported migration sequence

A safe future migration should be explicitly approved and staged. The recommended sequence is:

1. Capture pre-write snapshots of Dnsmasq settings, Kea settings, services, LAN interface, and current leases if available.
2. Configure Kea fully while keeping service activation controlled.
3. Disable/stop Dnsmasq DHCP for the target interface only when the replacement Kea configuration is ready.
4. Enable/reconfigure Kea.
5. Read back Kea general settings and subnet settings.
6. Verify only one DHCP backend is active for LAN.
7. Verify management connectivity and WebGUI/API reachability.
8. Roll back by restoring the captured Dnsmasq/Kea state if verification fails.

Exact API write ordering should be handled in a separate controlled-write task, not in this read-only checkpoint.

### Management-path risk

LAN is `192.168.1.1/24` and is the management interface. DHCP service changes may affect clients that rely on DHCP leases. The firewall itself should remain reachable at the static LAN IP, but client renewal behavior, DNS option delivery, and DHCP conflicts can affect access from managed hosts. For that reason, a DHCP backend switch needs explicit approval and rollback.

### Prerequisite checklist

| Check | Status |
| --- | --- |
| Dnsmasq conflict understood | Complete |
| Kea configuration schema verified | Complete |
| LAN subnet verified | Complete |
| DHCP pool verified | Complete |
| DNS servers verified | Complete |
| router verified | Complete |
| lease timers verified | Complete with caveat: Kea exposes `valid_lifetime`; pfSense `deftime` and `maxtime` are not separate equivalent fields in the verified Kea schema. |
| service transition sequence verified | Requires controlled write design/approval |
| management-path risk understood | Complete |
| rollback procedure defined | Design only |
| read-back verification defined | Design only |
| idempotency verified | Dry-run only |

### Final status

`REQUIRES_USER_DECISION`

### Exact next action

Decide whether OPNsense automation should:

1. Keep Dnsmasq as the DHCP backend and adapt Modules 09/10 to Dnsmasq APIs, or
2. Migrate LAN DHCP from Dnsmasq to Kea using a separately approved controlled write and rollback plan.

No DHCP production write should occur before that decision.

## 5. Module 10 - DHCP Static Mappings

### Exact mapping counts

Workbook data read through the project data-fetching path:

| Metric | Count |
| --- | ---: |
| Raw non-empty `DHCPs` rows | 219 |
| Desired static mappings with serial numbers | 71 |
| Unique conflicting mappings | 71 |
| Validation error count | 72 |

### Address-range analysis

All 71 desired mappings are in the `10.0.0.x` range. Current OPNsense LAN is `192.168.1.0/24`. Current Kea has zero subnets, so there is no matching Kea subnet UUID for either `192.168.1.0/24` or `10.0.0.0/24`.

Sample desired mappings:

| S.No | MAC | IP | Hostname/Client hint |
| --- | --- | --- | --- |
| 20 | 00:22:4d:ad:bd:03 | 10.0.0.20 | proxmoxA |
| 21 | 2c:4d:54:d7:0d:c2 | 10.0.0.21 | proxmoxj |
| 25 | 2c:4d:54:55:d0:12 | 10.0.0.25 | Legend |
| 30 | 4a:1c:c8:80:dd:7d | 10.0.0.30 | xamppserver |
| 203 | 00:27:13:6b:37:8a | 10.0.0.203 | StaffLap |

### Legacy topology evidence

The pfSense reference configuration and prior validation logs contain evidence of `192.168.1.x` static mappings for the same general project environment, while the current OPNsense workbook contains `10.0.0.x` reservations. The workbook itself does not provide enough interface/subnet metadata to prove whether these mappings belong to LAN, to a future VLAN, or to a different topology.

### Current OPNsense topology

| Item | Current state |
| --- | --- |
| LAN | 192.168.1.1/24 |
| Kea subnets | none |
| Kea reservations | none |
| Dnsmasq DHCP | active on LAN with 192.168.1.41-192.168.1.245 |
| 10.0.0.0/24 interface/subnet | Not proven in current read-only evidence |

### Conflict-count semantics

The previous `71 mappings / 72 conflicts` result does not mean 72 unique mappings are broken. It means:

| Conflict type | Count |
| --- | ---: |
| mapping_outside_lan_subnet | 71 |
| missing_kea_subnet | 1 |

Therefore:

| Metric | Count |
| --- | ---: |
| Unique desired mappings | 71 |
| Unique conflicting mappings | 71 |
| Total validation errors | 72 |

The implementation now reports these separately through `conflict_summary`, `unique_conflicting_mapping_count`, and `validation_error_count` in the evidence/reporting path.

### Whether 10.0.0.x is explainable

It is not explainable safely from the current source of truth. The project must not silently transform `10.0.0.x` mappings into `192.168.1.x`, and it must not create a `10.0.0.0/24` DHCP scope merely to fit the workbook.

### Final status

`REQUIRES_USER_DECISION`

### Required user decision

Choose one of these paths:

1. The workbook is stale and should be corrected to the current LAN/subnet design through an approved workbook update, or
2. The `10.0.0.0/24` mappings are intentional and a matching interface/subnet/VLAN must be defined before Module 10 can write them, or
3. Module 10 should target Dnsmasq reservations instead of Kea reservations if the team decides to keep Dnsmasq as the DHCP backend.

## 6. Dependency Graph

```text
Module 04
   independent

Module 06
   independent

Module 09
   -> Module 10
```

`09 -> 10` is a hard dependency because static DHCP mappings/reservations need a known DHCP backend and a matching subnet identity. With Kea, Module 10 requires a verified subnet UUID. With Dnsmasq, Module 10 would require a different backend implementation and reservation schema. Module 10 cannot be production-written until Module 09's backend decision is resolved.

No other Modules 01-10 need to be modified as part of this read-only checkpoint. Modules 11+ were not touched.

## 7. Safety Verification

Safety settings at checkpoint completion:

```text
dry_run = true
api.read_only = true
all approval gates = false
```

Explicit safety confirmations:

| Safety item | Result |
| --- | --- |
| Production writes | 0 |
| pfSense reference modifications | 0 |
| Workbook modifications | 0 |
| OPNsense users/groups modified | 0 |
| Privileges modified | 0 |
| Gateway monitors modified | 0 |
| DNS Resolver modified | 0 |
| DNS overrides modified | 0 |
| Kea enabled/disabled | No |
| Dnsmasq enabled/disabled | No |
| DHCP subnets/mappings modified | 0 |
| Firewall/routing/interface state modified | 0 |
| Modules 11+ modifications | 0 |

Evidence file:

`docs/api_samples/modules04_06_09_10_blocker_investigation_evidence.json`

## 8. Test Results

| Test | Result |
| --- | --- |
| `py -m compileall .` | PASS |
| `py -m unittest discover -s tests -v` | PASS, 124 tests |
| `py .\composite_run.py` | PASS, safe dry-run/read-only composite |

Composite remained in safe mode. It produced dry-run/read-only plans and blockers only; it did not perform production writes.

## Final Decision Table

| Module | Final Status | Evidence | Production Write? | Next Action |
| --- | --- | --- | --- | --- |
| 04 | REQUIRES_USER_DECISION | 143 live OPNsense privileges; legacy denied list has 4 semantic matches, 11 possible/broader matches, and 12 no matches. | NO | Approve an explicit pfSense-to-OPNsense privilege policy before user/group writes. |
| 06 | BLOCKED_WITH_EVIDENCE | WAN_DHCP and OPT1_DHCP are live dynamic DHCP gateways; monitor fields are exposed but persistence through DHCP/gateway refresh is unproven read-only. | NO | Run a separate controlled persistence test or provide a non-production DHCP gateway. |
| 09 | REQUIRES_USER_DECISION | Dnsmasq DHCP is active on LAN; Kea is disabled with zero subnets; desired Kea pool overlaps active Dnsmasq range. | NO | Decide Dnsmasq-first vs approved Dnsmasq-to-Kea migration. |
| 10 | REQUIRES_USER_DECISION | 71 desired mappings are 10.0.0.x while current LAN is 192.168.1.0/24 and Kea has no matching subnet UUID. | NO | Decide whether workbook data is stale, belongs to another subnet/VLAN, or should target Dnsmasq. |

## Recommended Next Step

Resolve the DHCP backend and subnet/data decision first. Module 09 directly controls whether Module 10 should use Kea or Dnsmasq and whether the 10.0.0.x mappings are valid for the current topology.
