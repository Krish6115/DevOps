# Sample Data

This directory contains the demo Excel workbook used by the automation.

## pf_sample.xlsx

The workbook contains one sheet per feature with sample/demo rows.
Copy it to the project root as `pf.xls` before running `main.py`:

```bash
cp sample_data/pf_sample.xlsx pf.xls
```

## Sheet Structure

| Sheet Name | Purpose | Key Columns |
|---|---|---|
| `users` | pfSense user accounts | sno, username, password, groups, fullname |
| `usergroups_previliges` | Group privilege mappings | sno, groupname, privilege |
| `dns_overrides` | Local DNS host overrides | sno, host, domain, ip |
| `DHCPs` | DHCP static MAC→IP mappings | sno, mac, ip, hostname, description, group |
| `aliases` | Firewall aliases | sno, name, type, description, ipaddresses, valueDescrs |
| `fw_rules` | Firewall rules | sno, action, interface, protocol, src_*, dst_*, gateway, pipes, description |
| `NATs` | Port-forward (NAT) rules | sno, interface, protocol, src_*, dst_*, nat_ip, nat_port, description |
| `freeradius_MACs` | RADIUS MAC-auth clients | sno + client fields |
| `freeradius_users` | RADIUS user accounts | sno + user fields |
| `captiveportal_MACs` | Captive portal MAC bypass list | sno + MAC fields |
| `captiveportal_ipaddrs` | Captive portal IP bypass list | sno + IP fields |
| `watchdogservices` | Services to monitor/restart | sno, service |
| `WOLs` | Wake-on-LAN entries | sno, interface, mac, description |

## Notes

- Row 1 in each sheet is the header row and is skipped by the data fetcher.
- The `sno` (serial number) column is used to identify valid rows — empty `sno` rows are skipped.
- All demo data uses RFC-5737 documentation addresses (192.0.2.x, 198.51.100.x, 203.0.113.x) and example.com domains.
