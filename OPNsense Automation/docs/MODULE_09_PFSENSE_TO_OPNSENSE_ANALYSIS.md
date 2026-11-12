# Module 09 - DHCP Server: pfSense to OPNsense Analysis

## Source-of-truth purpose
Legacy pfSense Module 09 configured DHCP server lease timing on the LAN DHCP page.

## Exact pfSense behavior
- GUI page: `/services_dhcp.php`
- Field `deftime`: `31536000`
- Field `maxtime`: `31536001`
- Save through WebGUI
- Wait for success message

The legacy Module 09 did not create static mappings, DNS overrides, VLAN scopes, or multiple DHCP scopes.

## OPNsense mapping
The live OPNsense system uses Kea DHCPv4. Equivalent DHCP behavior requires more explicit state than the legacy pfSense page exposed:
- enable Kea DHCPv4
- select the configured DHCP interface (`lan`)
- create/identify the LAN subnet object
- configure pool, router, DNS, and lease lifetime fields using the verified Kea `subnet4` schema

## Verified API/model
Read-only live API and OPNsense documentation confirm:
- `GET /api/kea/dhcpv4/get`
- `GET /api/kea/dhcpv4/getSubnet`
- `GET /api/kea/dhcpv4/searchSubnet`
- planned write endpoints: `set`, `addSubnet`, `setSubnet/{uuid}`, `delSubnet/{uuid}`, `service/reconfigure`

## Current live state
- Kea service: disabled
- selected DHCP interfaces: none
- Kea subnet count: 0
- Kea reservation count: 0

## Desired state source
- Lease timers come directly from legacy Module 09 and `config.ini`.
- LAN subnet, pool, router, and DNS values come from current OPNsense `config.ini` and are required by Kea to implement the same DHCP server behavior.

## Safety classification
Schema is verified for planning, but no production write has been performed. A live write test against LAN is unsafe without explicit production approval because LAN is the management path.

## Final classification
DRY_RUN_READY.
