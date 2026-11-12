# Gateway Mapping

Date: 2026-09-01
Mode: read-only

## pfSense Desired Gateways

| Gateway | Interface Role | Gateway IP | Monitor IP | Source |
|---|---|---|---|---|
| `WAN_DHCP` | `WAN` | `192.168.0.1` / DHCP dynamic current | `59.95.160.1` | pfSense `config.ini` |
| `FIBER_40MBPS_AIRTEL_DHCP` | `OPT1` | DHCP | `8.8.4.4` | pfSense `config.ini` |

## Live OPNsense Gateways

| Name / UUID | Interface | Device | Gateway | Status | Dynamic |
|---|---|---|---|---|---|
| `WAN_DHCP6` | `wan` | `vtnet0` | dynamic IPv6 | Online | true |
| `WAN_DHCP` | `wan` | `vtnet0` | `192.168.0.1` | Online | true |

## Mapping Status

| Desired Gateway | Live Status | Action |
|---|---|---|
| `WAN_DHCP` | exists | preserve |
| `FIBER_40MBPS_AIRTEL_DHCP` | missing | blocked until OPT1 assignment and OPNsense DHCP gateway behavior are verified |

## Idempotency Rule

Never delete existing gateways. Never overwrite a gateway that exists on another interface. Dynamic gateways must be discovered by gateway search, not only by static routing settings.
