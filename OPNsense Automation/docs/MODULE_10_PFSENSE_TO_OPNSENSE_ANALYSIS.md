# Module 10 - DHCP Static Mappings: pfSense to OPNsense Analysis

## Legacy pfSense behavior
Module 10 reads workbook sheet `DHCPs` and creates DHCP static mappings. Identity is MAC address.

## OPNsense equivalent
OPNsense Kea reservations require an existing subnet UUID. The module uses Kea reservation search/template endpoints and builds reservation plans keyed by MAC address.

## Preserved intent
- Workbook-driven static reservation creation
- MAC-address identity
- Hostname/client-id/IP/description handling

## Safety improvements
- Invalid MAC blocked
- Invalid IP blocked
- Duplicate desired MAC blocked
- Duplicate desired IP blocked
- Existing MAC with different IP blocked
- Mapping outside configured subnet blocked
- Mapping inside dynamic pool blocked
- Missing Kea subnet UUID blocks production reservation planning

## Current blocker
The live Kea DHCP configuration has zero subnets, so there is no subnet UUID for reservations. Workbook static mapping addresses also do not fit the current configured LAN subnet.

## Final classification
BLOCKED_DEPENDENCY.
