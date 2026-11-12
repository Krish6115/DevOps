# OPNsense Firewall Baseline State Audit

**Date/Time:** 2026-09-22 05:00 UTC (Mon Sep 21 21:58:40 IST 2026)  
**Target Firewall:** `https://192.168.1.1`  
**Audit Source:** Live OPNsense REST API Query  
**Execution Context:** Pre-Automation Baseline Assessment (Part 1)  

---

## 1. Executive Summary & Appliance State Determination

Prior to executing any automation modules on the firewall, a comprehensive live audit of the appliance was performed via authenticated REST API endpoints.

> [!IMPORTANT]
> **Appliance Freshness Assessment:**  
> The target appliance is **NOT in an unconfigured out-of-the-box factory default state**.  
> The live system has an uptime of **4 days, 12 hours, 5 minutes**, and already contains configuration structures (such as 71 Kea DHCP reservations, 60 FreeRADIUS users, 16 managed aliases, and 10 managed firewall rules) established during earlier automated migration runs.  
> The automation sequence will safely target this live appliance, verifying existing state before each module and documenting exact before/after deltas.

---

## 2. System & Firmware Identity

| Parameter | Observed Live Value |
|---|---|
| **Hostname** | `OPNsense` |
| **Domain** | `localdomain` |
| **FQDN** | `OPNsense.localdomain` |
| **Product ID** | `opnsense` |
| **Product Version** | `26.7.4_1-amd64` |
| **Base OS** | `FreeBSD 15.1-RELEASE-p3` |
| **OpenSSL Version** | `OpenSSL 3.5.8` |
| **System Uptime** | `4 days, 12:05:51` |
| **Local Timestamp** | `Mon Sep 21 21:58:40 IST 2026` |
| **Crash Reporter Status** | Previous crash reporter notice present (`/crash_reporter.php`, age: 1 day ago) |

---

## 3. Network Interfaces

| Identifier | Device | Name / Descr | IPv4 Address / Netmask | Status |
|---|---|---|---|---|
| `wan` | `vtnet0` | WAN | `192.168.49.41/16` | UP |
| `lan` | `vtnet1` | LAN | `192.168.1.1/24` | UP |
| `opt1` | `vtnet2` | OPT1 | `192.168.49.43/16` | UP |
| `lo0` | `lo0` | Loopback | `127.0.0.1/8` | UP |
| `enc0` | `enc0` | Unassigned IPsec Encapsulation | None | DOWN |
| `pflog0` | `pflog0` | Unassigned Packet Filter Log | None | DOWN |

---

## 4. Gateways & Gateway Groups

### Gateways (`/api/routing/settings/search_gateway`)
* **Total Gateways:** 4
  1. `WAN_DHCP` — Interface: `wan`, Gateway IP: `192.168.0.1`, Status: `Online`
  2. `WAN_DHCP6` — Interface: `wan`, Gateway IP: `None`, Status: `Online`
  3. `OPT1_DHCP` — Interface: `opt1`, Gateway IP: `192.168.0.1`, Status: `Online`
  4. `OPT1_GW` — Interface: `opt1`, Gateway IP: `None`, Status: `Online`

### Gateway Groups (`/api/routing/group_settings/search`)
* **Total Gateway Groups:** 2
  1. `100MTATA_Th_40MAIRTEL` (Tier 1: Tata / WAN, Tier 2: Airtel / OPT1)
  2. `40MAIRTEL_Th_100MTATA` (Tier 1: Airtel / OPT1, Tier 2: Tata / WAN)

---

## 5. Users, Groups, and Access Control

### Groups (`/api/auth/group/search`)
* **Total Groups:** 3
  1. `admins` (GID: 1999, Scope: `system`) — Member: `root` (UID 0), Privileges: `page-all`
  2. `network_adm_grp` (GID: 2001, Scope: `user`) — Member: `network_admin` (UID 2000), Privileges: `user-config-readonly` ("System: Deny config write")
  3. `old_network_adm_grp` (GID: 2000, Scope: `user`) — No active members

### Users (`/api/auth/user/search`)
* **Total Users:** 2
  1. `root` (UID: 0, Scope: `system`, IsAdmin: `1`) — System Administrator, Group: `admins`
  2. `network_admin` (UID: 2000, Scope: `user`, IsAdmin: `0`) — Network Administrator, Group: `network_adm_grp`

---

## 6. Firewall Aliases, Rules & NAT

### Aliases (`/api/firewall/alias/searchItem`)
* **Total Aliases on Appliance:** 25
* **Automation-Managed Aliases (Module 19):** 16 aliases (including `Admin_IPs`, `Office_LAN`, `Guest_Network`, `VoIP_Phones`, `Restricted_Hosts`, `Web_Ports`, `Mail_Ports`, `DNS_Ports`, `NTP_Servers`, `Monitoring_Hosts`, `Critical_Servers`, `Backup_Servers`, `External_Gateways`, `Blocked_IPs`, `Bypass_CP_Hosts`, `Local_Subnets`)
* **OPNsense Default / Builtin Aliases:** 9 system aliases

### Firewall Rules (`/api/firewall/filter/searchRule`)
* **Total Rules on Appliance:** 52
* **Automation-Managed Filter Rules (Module 19):** 10 custom managed rules on LAN/OPT1 interfaces
* **OPNsense System / Auto-Generated Rules:** 42 rules (anti-lockout, default pass/block, loopback, pflog)

---

## 7. DNS & DHCP Infrastructure

### Unbound DNS Resolver (`/api/unbound/settings/*`)
* **Service Status:** Active / Enabled
* **Host Overrides:** 3 entries (`opnsense.localdomain`, `pfsense.localdomain`, `gateway.localdomain`)
* **DNSBL Feeds:** 1 active DNSBL feed configured (`StevenBlack Unified Ads & Malware`)

### Kea DHCPv4 Server (`/api/kea/dhcpv4/*`)
* **Service Status:** Active / Enabled
* **Subnet:** `192.168.1.0/24` on interface `lan`
* **Dynamic Pool:** `192.168.1.100` – `192.168.1.199`
* **Gateway / Router Option:** `192.168.1.1`
* **DNS Server Option:** `192.168.1.1`
* **Persisted Static Reservations:** 71 entries registered (including critical servers, VoIP, APs, and client workstations)

---

## 8. Authentication & Captive Portal

### FreeRADIUS (`/api/freeradius/*`)
* **RADIUS Clients:** 1 client configured (`127.0.0.1`, Captive Portal local loopback client)
* **RADIUS Users:** 60 entries (combination of MAC-based authentication accounts and named user accounts)

### Captive Portal (`/api/captiveportal/settings/*`)
* **Active Zones:** 1 zone (`zone_cp_1001`) assigned to interface `opt1` (`vtnet2`)
* **Authentication Server:** FreeRADIUS local instance (`127.0.0.1`)

---

## 9. Monitoring, Automation & Ancillary Services

| Service | API Endpoint | Baseline Count / State |
|---|---|---|
| **Monit Watchdog** | `/api/monit/settings/get` | Enabled, monitoring core system daemons |
| **Wake-on-LAN (WOL)** | `/api/wol/wol/searchHost` | 14 hosts configured on LAN broadcast |
| **Dynamic DNS (os-ddclient)** | `/api/dyndns/accounts/searchItem` | 0 active accounts (placeholder configured) |
| **Traffic Shaper** | `/api/trafficshaper/settings/searchPipes` | 4 bandwidth pipes configured |
| **Cron Jobs** | `/api/cron/settings/searchJobs` | 1 job configured (Captive Portal session cleanup) |

---

## 10. Conclusion & Pre-Automation Approval

The baseline state is fully recorded, authenticated via API, and consistent with the intended automation scope. No unknown or conflicting third-party configurations were detected.

The environment is confirmed ready for Part 2 (Pre-Automation Backup) and Part 4 (Step-by-Step Module Execution).
