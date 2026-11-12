# Module 02 Read-Only State and Payload Plan

Date: 2026-09-01
Module: `libs/a_02_basicSettings.py`
Mode: authenticated GET-only dry-run

## Current State Sources

- Interfaces: `/api/interfaces/overview/interfaces_info`
- Interface settings: `/api/interfaces/settings/get`
- Routing settings: `/api/routing/settings/get`
- Gateway search: `/api/routing/settings/search_gateway`

## Desired State From `config.ini`

| Field | Desired Value |
|---|---|
| Hostname | `opnsense` |
| Domain | `localdomain` |
| Timezone | `Asia/Kolkata` |
| IPv6 enabled | `false` |
| LAN | `lan`, `192.168.1.1/24` |
| WAN IDs | `wan,opt1` |
| Gateways | `WAN_DHCP,FIBER_40MBPS_AIRTEL_DHCP` |
| DNS | `8.8.8.8,8.8.4.4,4.2.2.2` |
| DHCP backend | `auto` |

## Current Live State

| Area | Current Value |
|---|---|
| WAN | `wan` on `vtnet0`, DHCP, `192.168.49.41/16`, up |
| LAN | `lan` on `vtnet1`, `192.168.1.1/24`, up |
| Extra NIC | `vtnet2`, unassigned, up |
| IPv4 gateway | `WAN_DHCP`, gateway `192.168.0.1`, Online |
| IPv6 gateway | `WAN_DHCP6`, Online |
| Static routing model | `gateways.gateway_item` empty |

## Fields That Would Change In A Future Write Phase

No payload was sent in Phase 1B.

Potential future changes after approval:

- Assign `vtnet2` as `opt1`, if this is confirmed as the intended second WAN.
- Create/configure the missing OPT1 gateway only after interface assignment and gateway save/apply endpoint validation.
- Align DNS settings only after confirming the correct OPNsense system/general settings endpoint and payload shape.

## Fields Deliberately Left Untouched

- Existing WAN DHCP settings
- Existing LAN IP and subnet
- Existing default route
- Existing dynamic `WAN_DHCP` gateway
- Existing WebGUI access
- Firewall state
- DHCP backend settings

## Risk Notes

The current `config.ini` describes a WAN + OPT1 target, but the live firewall has not assigned OPT1 yet. Module 02 write automation must not create gateway objects or routing changes before assigning and validating the interface identity.
