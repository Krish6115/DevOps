# Module 09 - DHCP Server Implementation Status

## Status
DRY_RUN_READY for Module 09 planning. No production write has been performed.

## Inputs
- `config.ini` LAN and DHCP settings
- Live OPNsense Kea DHCPv4 API state
- Live Kea subnet template from `GET /api/kea/dhcpv4/getSubnet`

## Verified live backend
- Backend: Kea DHCPv4
- Service state: disabled
- Selected DHCP interfaces: none
- Current Kea subnets: 0
- Current general valid lifetime: 4000

## Desired state from legacy intent
Legacy pfSense Module 09 only set DHCP lease timers on `/services_dhcp.php`:
- `deftime = 31536000`
- `maxtime = 31536001`
- save/apply

OPNsense desired state expands this safely into the minimum Kea objects required for that intent:
- Enable Kea DHCPv4
- Select LAN only
- Create LAN subnet `192.168.1.0/24`
- Pool `192.168.1.220-192.168.1.250`
- Gateway/router option `192.168.1.1`
- DNS servers from `config.ini`
- Valid lifetime `31536000`

## Verified API endpoints
- `GET /api/kea/dhcpv4/get`
- `GET /api/kea/dhcpv4/getSubnet`
- `GET /api/kea/dhcpv4/searchSubnet`
- Planned write endpoints only: `addSubnet`, `setSubnet/{uuid}`, `set`, `service/reconfigure`

## Dry-run result
`DRY_RUN_READY`

Live result summary:
- Conflicts: 0
- Warnings: 2
- Planned changes: enable Kea, select LAN, update valid lifetime, create LAN subnet
- Writes performed: 0

## Controlled write test status
`UNSAFE_TO_CREATE_TEST_KEA_SUBNET`

Reason: no isolated non-production DHCP interface/subnet is configured. Testing against LAN would touch the production management path.

## Production readiness
Not production-ready. It is ready for a future explicitly approved controlled write phase.
