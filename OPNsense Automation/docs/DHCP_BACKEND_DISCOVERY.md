# DHCP Backend Discovery

Date: 2026-09-01
Target: OPNsense CE 26.7
Mode: read-only API discovery

## Endpoints Tested

| Endpoint | Status | Notes |
|---|---:|---|
| `/api/kea/dhcpv4/get` | PASS | Returned `dhcpv4` model |
| `/api/dnsmasq/settings/get` | PASS | Returned `dnsmasq` model |
| `/api/dhcpv4/service/status` | FAIL | 404 endpoint not found |

## Findings

OPNsense 26.7 exposes Kea DHCPv4 configuration through `/api/kea/dhcpv4/get`. Dnsmasq DNS/DHCP settings are also exposed through `/api/dnsmasq/settings/get`.

Observed Kea state: `dhcpv4.general.enabled = 0`.

## Migration Impact

Modules 09 and 10 must detect the active DHCP backend before applying DHCP server or static mapping changes. They must not assume pfSense 2.3.x ISC DHCP form behavior.

## Next Required Work

Before write automation, capture or confirm the correct save/apply endpoints for the selected DHCP backend and validate payload shape using dry-run generated payloads.
