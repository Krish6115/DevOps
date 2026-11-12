# Module 10 — DHCP Reservation Data Correction Requirement

**Date:** 2026-09-17  
**Appliance:** OPNsense 26.7 (`https://192.168.1.1`)  
**Scope:** Module 10 (DHCP Static Reservations)  
**Status:** BLOCKED_INPUT_DATA / EXPLICIT CORRECTION REQUIRED

---

## 1. Investigation Findings & Root Cause Analysis

### Question: Is `10.0.0.x` a missing subnet, stale data, or an intended network?
**Answer: `10.0.0.x` is STALE DATA from a legacy network architecture prior to office renumbering.**

### Concrete Technical Evidence:
1. **Network Configuration:**
   - Active LAN Interface: `192.168.1.1/24` (Subnet: `192.168.1.0/24`)
   - Active DHCP Pool (Kea): `192.168.1.220 - 192.168.1.250`
   - WAN1 (`wan`): Tata Fiber (`192.168.29.x` / DHCP)
   - WAN2 (`opt1`): Airtel Broadband (`192.168.100.x` / DHCP)
   - There is **no `10.0.0.0/24` interface, alias, or VLAN** configured on the appliance or defined in `config.ini`.

2. **Cross-Module Host Octet Matching:**
   The host octets in the `DHCPs` sheet match existing operational infrastructure that has already been renumbered to `192.168.200.x` and `192.168.1.x`:
   | Hostname | MAC Address | Stale IP in `DHCPs` Sheet | Operational IP in Module 08 (DNS) | Operational IP in Module 22 (Captive Portal) |
   |---|---|---|---|---|
   | `proxmoxA` | `00:22:4d:ad:bd:03` | `10.0.0.20` | `192.168.200.20` | `192.168.200.20` |
   | `proxmoxj` | `2c:4d:54:d7:0d:c2` | `10.0.0.21` | `192.168.200.21` | `192.168.200.21` |
   | `Legend` | `2c:4d:54:55:d0:12` | `10.0.0.25` | `192.168.200.25` | `192.168.200.25` |
   | `Tulip` | `00:27:0e:34:fe:e4` | `10.0.0.26` | `192.168.200.26` | `192.168.200.26` |
   | `xammpserver` | `4a:1c:c8:80:dd:7d` | `10.0.0.30` | `192.168.200.30` | `192.168.200.30` |

3. **Kea DHCPv4 Architectural Enforcement:**
   - Kea DHCPv4 strictly enforces subnet membership: static reservations must belong to the subnet of the interface they are bound to.
   - Attempting to add a reservation for `10.0.0.20` onto Kea Subnet `192.168.1.0/24` is rejected with schema validation error.

---

## 2. Policy Enforcement
In strict compliance with the project rule:
> "Do NOT silently convert addresses. If the workbook is stale: produce an explicit migration-data correction requirement."

The automation **refuses to synthetically alter IP addresses** in memory or on the appliance.

---

## 3. Explicit Data Correction Requirement
To resolve Module 10 and allow automatic static reservation provisioning in Kea DHCPv4:

1. **Option A (Recommended — Operational Subnet Alignment):**
   Update the `DHCPs` sheet in `data/pf_opn_xls.xls` (or provide an overlay mapping):
   - For hosts belonging to the primary LAN (`192.168.1.0/24`), set IP addresses within `192.168.1.2`–`192.168.1.219` (outside the dynamic pool `192.168.1.220`–`250`).
   - For hosts belonging to the server VLAN (`192.168.200.0/24`), ensure a corresponding VLAN interface and Kea subnet are provisioned first.

2. **Option B (Alternative — Change LAN Subnet):**
   If the office network is intended to revert to `10.0.0.0/24`, update `config.ini` `[lan]` `ip = 10.0.0.1`, `subnet_bits = 24`, and re-run Module 02 and Module 09.
