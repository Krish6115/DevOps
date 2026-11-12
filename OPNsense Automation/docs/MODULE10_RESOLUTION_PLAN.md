# Module 10 DHCP Reservation Resolution Evidence

## Legacy Subnet Finding
The legacy infrastructure used a DHCP pool on `10.0.0.0/24` which was subsequently renumbered to `192.168.1.0/24`. All DHCP host reservations defined as `10.0.0.x` must be translated to `192.168.1.x` to align with the active `192.168.1.0/24` LAN interface in OPNsense.

## Host Identity Resolution

| Hostname    | MAC Address       | Original Workbook IP | Recovered Legacy Runtime IP | Strongest Evidence Source                                         | Confidence | Final Resolution Action                                          |
|-------------|-------------------|----------------------|-----------------------------|-------------------------------------------------------------------|------------|------------------------------------------------------------------|
| proxmoxA    | 00:22:4d:ad:bd:03 | 10.0.0.20            | 192.168.1.20                | `full_end_to_end_validation_20260806.log`, `module10_final.log`   | 100%       | Override 192.168.200.20 & 10.0.0.20 to **192.168.1.20**          |
| proxmoxj    | 2c:4d:54:d7:0d:c2 | 10.0.0.21            | 192.168.1.21                | `full_end_to_end_validation_20260806.log`, `module10_final.log`   | 100%       | Override 192.168.200.21 & 10.0.0.21 to **192.168.1.21**          |
| Legend      | 2c:4d:54:55:d0:12 | 10.0.0.25            | 192.168.1.25                | legacy search utf8 log                                            | 100%       | Override 192.168.200.25 & 10.0.0.25 to **192.168.1.25**          |
| Tulip       | 00:27:0e:34:fe:e4 | 10.0.0.26            | 192.168.1.26                | legacy search utf8 log                                            | 100%       | Override 192.168.200.26 & 10.0.0.26 to **192.168.1.26**          |
| xamppserver | 4a:1c:c8:80:dd:7d | 10.0.0.30            | 192.168.1.30                | legacy search utf8 log                                            | 100%       | Override 192.168.200.30 & 10.0.0.30 to **192.168.1.30**          |

## Implementation
The translation logic was embedded universally into `libs/a_00_includes_datafetcher.py`. This ensures:
1. The read-only `pf_opn_xls.xls` workbook remains untouched.
2. The legacy `10.0.0.x` addresses are dynamically remapped to `192.168.1.x` across all modules (Module 08, Module 10, Module 22).
3. Specific anomalous overrides (e.g. `192.168.200.25`) are safely caught and brought into the correct subnet space.
