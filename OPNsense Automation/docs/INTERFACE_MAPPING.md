# Interface Mapping

Date: 2026-09-01
Mode: read-only

## pfSense Intended Interfaces

| Role | Display Name | Mode | Source |
|---|---|---|---|
| `WAN` | `FIBER_100MBPS_TATA` | DHCP | pfSense `config.ini` |
| `OPT1` | `FIBER_40MBPS_AIRTEL` | DHCP | pfSense `config.ini` |
| `LAN` | `LAN` | static `192.168.1.1/24` | pfSense `config.ini` |

## Live OPNsense Interfaces

| Identifier | Device | Description | Address | Status | Assigned |
|---|---|---|---|---|---|
| `wan` | `vtnet0` | WAN | `192.168.49.41/16` | up | yes |
| `lan` | `vtnet1` | LAN | `192.168.1.1/24` | up | yes |
| empty | `vtnet2` | Unassigned Interface | none | up | no |

## Proposed Mapping

| pfSense Concept | OPNsense Logical Role | Device | Confidence | Decision |
|---|---|---|---|---|
| `WAN` | `wan` | `vtnet0` | High | confirmed |
| `LAN` | `lan` | `vtnet1` | High | confirmed |
| `OPT1` | `opt1` | `vtnet2` | Medium | candidate; requires write-path and topology approval |

Do not assign `vtnet2` during read-only phases.
