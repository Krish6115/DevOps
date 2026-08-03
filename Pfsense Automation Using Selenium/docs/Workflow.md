# Workflow Guide

## Prerequisites

Before running the automation, ensure the following are set up:

1. **pfSense installed** on target hardware or VM (tested on pfSense 2.8.1)
2. **Firefox** installed on the machine running the script
3. **GeckoDriver** placed in the project root (see [Installation](../README.md#installation))
4. **Python 3.8+** with all dependencies from `requirements.txt`
5. **config.ini** filled in (copied from `config.example.ini`)
6. **pf.xls** in the project root (copied from `sample_data/pf_sample.xlsx` or your own data)

---

## Execution Flow

### Step 1 — Initial Login

`main.py` navigates to `http://<LANInterfaceIP>:<LANInterfacePort>/` and logs in using credentials from `config.ini`.

### Step 2 — Module 01: Initial Wizard Setup

Detects if the pfSense first-run wizard has been completed. If not, it:
- Sets hostname and domain
- Configures primary and secondary DNS servers
- Sets the timezone
- Configures the WAN interface (static IP or DHCP)
- Sets the admin password
- Reboots the appliance

### Step 3 — Module 02: Basic Settings

Configures core system settings:
- DHCP server range on LAN
- Disables automatic update checks
- Sets WebGUI protocol and port
- Adjusts firewall table size
- Configures DNS servers and gateway binding
- Disables IPv6
- Sets hardware optimization flags
- Assigns and configures WAN interfaces and gateways

### Step 4 — Module 03: Package Installation

Installs pfSense packages listed in `config.ini` under `PackagesToInstall`:
- `freeradius3` — RADIUS authentication server
- `cron` — Cron job manager
- `service_watchdog` — Automatic service restart
- `pfblockerng` — DNS/IP-based content filtering

### Step 5 — Module 04: Groups and User Manager

Reads `usergroups_previliges` and `users` sheets from `pf.xls`:
- Creates user groups with specific privilege sets
- Creates user accounts and assigns them to groups

### Step 6 — Module 05 & 06: Gateway Groups and Monitor IPs

- Creates WAN failover/load-balancing gateway groups
- Assigns monitor IP addresses to each gateway for health checking

### Step 7 — Modules 07–10: DNS and DHCP

- **Module 07**: Enables DNS Resolver
- **Module 08**: Adds DNS host overrides (local hostname mappings)
- **Module 09**: Configures DHCP server settings
- **Module 10**: Adds DHCP static MAC-to-IP mappings from `pf.xls`

### Step 8 — Modules 11–13: FreeRADIUS

- **Module 11**: Installs and configures the FreeRADIUS package interface
- **Module 12**: Adds MAC-based authentication clients
- **Module 13**: Adds RADIUS users

### Step 9 — Modules 14–18: Additional Features

- **Module 14**: Configures Service Watchdog entries
- **Module 15**: Sets up Dynamic DNS (DynDNS/FreeDNS)
- **Module 16**: Configures Wake-on-LAN entries
- **Module 17**: Configures pfBlockerNG feeds and categories
- **Module 18**: Creates traffic limiters (bandwidth throttling)

### Step 10 — Module 19: Firewall Rules, Aliases, and NAT

Reads from `pf.xls` sheets:
- `aliases` — Creates IP/network aliases
- `fw_rules` — Creates firewall rules per interface
- `NATs` — Creates port-forward (NAT) rules

### Step 11 — Modules 20–23: Captive Portal

- **Module 20**: Creates the Captive Portal zone
- **Module 21**: Adds MAC address allowlist entries
- **Module 22**: Adds IP address allowlist entries
- **Module 23**: Configures the portal authentication settings

### Step 12 — Modules 26–28: Advanced Networking

- **Module 26**: VLAN segmentation (reads `vlan.ini`)
- **Module 27**: DHCP PXE Boot configuration (reads `pxe.ini`)
- **Module 28**: VPN automation — OpenVPN peer-to-peer tunnels (reads `vpn.ini`)

### Step 13 — Final Steps

- **Module 24**: Configures dashboard widget layout
- **Module 25**: Deploys the Power Restore script to pfSense

---

## Running Individual Modules

To run a single module in isolation (for debugging or incremental deployment):

```python
# Example: run only the DHCP mappings module
from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

getUrl("http://" + LANInterfaceIP + ":" + LANInterfacePort + "/")
loginToWebGUI(adminUsername, adminPassword, True)

from libs.a_10_dhcpMappings import *

driver.quit()
```

---

## Data Format (pf.xls Sheets)

| Sheet Name | Columns | Description |
|---|---|---|
| `users` | sno, username, password, groups, fullname | pfSense user accounts |
| `usergroups_previliges` | sno, groupname, privilege | Group privilege assignments |
| `dns_overrides` | sno, host, domain, ip | Local DNS host overrides |
| `DHCPs` | sno, mac, ip, hostname, description, group | DHCP static mappings |
| `aliases` | sno, name, type, description, ipaddresses, valueDescrs | Firewall aliases |
| `fw_rules` | sno, action, interface, protocol, src_invt, src_type, src_addr, src_port, dst_invt, dst_type, dst_addr, dst_port, gateway, inpipe, outpipe, description | Firewall rules |
| `NATs` | sno, interface, protocol, src_type, src_addr, src_port, dst_type, dst_addr, dst_port, nat_ip, nat_port, description | Port forward NAT rules |
| `freeradius_MACs` | sno, (RADIUS client columns) | RADIUS MAC auth clients |
| `freeradius_users` | sno, (RADIUS user columns) | RADIUS user accounts |
| `captiveportal_MACs` | sno, (MAC allowlist columns) | Captive portal MAC bypass |
| `captiveportal_ipaddrs` | sno, (IP allowlist columns) | Captive portal IP bypass |
| `watchdogservices` | sno, service | Watchdog-monitored services |
| `WOLs` | sno, interface, mac, description | Wake-on-LAN entries |

See `sample_data/pf_sample.xlsx` for the exact column layout with headers.
