# Module 09 - Kea DHCP Schema Verification

## Classification
KEA_SCHEMA_VERIFIED_BUT_TEST_WRITE_UNSAFE

## Evidence sources
- Live OPNsense read-only API responses
- OPNsense API documentation for Kea DHCPv4 resources
- OPNsense Kea manual field descriptions

## Live read-only endpoints tested
- `GET /api/kea/dhcpv4/get`
- `GET /api/kea/dhcpv4/getSubnet`
- `GET /api/kea/dhcpv4/searchSubnet`
- `GET /api/kea/dhcpv4/getOption`
- `GET /api/kea/dhcpv4/searchOption`
- `GET /api/kea/dhcpv4/getReservation`
- `GET /api/kea/dhcpv4/searchReservation`
- `GET /api/kea/service/status`

## Verified subnet4 template fields
The live `getSubnet` template exposes:
- `subnet`
- `pools`
- `valid_lifetime`
- `description`
- `next_server`
- `option_data_autocollect`
- `option_data`
- `match-client-id`
- allocator/DDNS-related optional fields

The live `option_data` object exposes:
- `routers`
- `domain_name_servers`
- `domain_name`
- `domain_search`
- `static_routes`
- `classless_static_route`
- `ntp_servers`
- `time_servers`
- `tftp_server_name`
- `boot_file_name`

## Canonical dry-run payload intent
General Kea payload:
- `dhcpv4.general.enabled = 1`
- LAN selected, WAN/OPT1 not selected
- `dhcpv4.general.valid_lifetime = 31536000`
- preserve existing unrelated general settings

Subnet payload:
- `subnet4.subnet = 192.168.1.0/24`
- `subnet4.pools = 192.168.1.220-192.168.1.250`
- `subnet4.valid_lifetime = 31536000`
- `subnet4.option_data.routers = 192.168.1.1`
- `subnet4.option_data.domain_name_servers = config DNS servers`
- `subnet4.option_data.domain_name = localdomain`

## Write endpoints documented but not executed
- `POST /api/kea/dhcpv4/set`
- `POST /api/kea/dhcpv4/addSubnet`
- `POST /api/kea/dhcpv4/setSubnet/{uuid}`
- `POST /api/kea/dhcpv4/delSubnet/{uuid}`
- `POST /api/kea/service/reconfigure`

## Safety conclusion
Schema is verified strongly enough for dry-run planning, but a live write test is unsafe without an isolated DHCP test interface. No production writes were executed.
