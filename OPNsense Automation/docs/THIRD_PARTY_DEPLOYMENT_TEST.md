# Third-Party Deployment Test — Fresh OPNsense Assessment

**Date:** 2026-09-17  
**Test Objective:** Evaluate whether a third-party operator with a freshly installed OPNsense 26.7 appliance can execute the automated provisioning suite (Modules 01–25) from end-to-end using only the documented bootstrap credentials, `config.ini`, and project workbook inputs without manual WebGUI configuration.

---

## 1. Third-Party Deployment Test Question

> **"Can a new user take a fresh OPNsense installation and run Modules 01–25 using the documented bootstrap inputs and project data without manually entering every module's settings in the WebGUI?"**

---

## 2. Definitive Test Answer

# **NO**

*(The system achieves automated provisioning for 12 core modules, but true complete fresh-install deployment is blocked by specific upstream input data discrepancies, unresolved business decisions, and genuine platform differences between pfSense and OPNsense).*

---

## 3. Enumerated Reasons for "NO" (The Exact Blockers)

1. **Module 10 (DHCP Static Reservations — Input Data Defect):**
   - **Reason:** All 71 static reservations in the workbook (`DHCPs` sheet) specify IP addresses in `10.0.0.x`, whereas the actual operational LAN interface is configured as `192.168.1.1/24`. Kea DHCPv4 strictly rejects host reservations outside the subnet boundary. The automation cannot manufacture synthetic IP replacements.

2. **Module 13 (FreeRADIUS Users — Platform Schema Constraint / Input Data):**
   - **Reason:** 17 of the 28 user accounts in the workbook have passwords containing the `@` character (e.g. `chetan@123`). OPNsense's FreeRADIUS MVC model (`User.xml`) regex explicitly rejects `@` with `Text does not validate`. These passwords must be updated in the workbook before OPNsense will accept the user records.

3. **Module 09 (DHCP Daemon Collision — Architectural Business Decision):**
   - **Reason:** The live appliance has Dnsmasq actively serving DHCP on LAN (`192.168.1.41-245`), while Kea DHCPv4 is disabled. An operator must formally approve whether to standardize on Kea (and automatically disable Dnsmasq DHCP) or standardize on Dnsmasq.

4. **Module 04 (Users / Groups Privileges — Granular RBAC Decision):**
   - **Reason:** While user and group objects are created and verified, pfSense page-based privileges do not map 1:1 to OPNsense Phalcon MVC ACL tokens. Automatic assignment of privileges is safely withheld until stakeholders approve the mapped permission set.

5. **Module 17 (pfBlockerNG — Platform Architectural Difference):**
   - **Reason:** pfBlockerNG is a FreeBSD/pfSense-specific package that does not exist in OPNsense. A third party cannot install it; stakeholders must approve replacing it with native OPNsense Unbound DNSBL blocklists and scheduled firewall rules.

6. **Module 19 (Firewall / Aliases / NAT — Legacy Identity Resolution):**
   - **Reason:** The workbook rules and NAT entries refer to legacy ISP names (`ADSL_8MBPS_AIRTEL`, `VDSL_40MBPS_AIRTEL`, `ADSL_4MBPS_BSNL`). While a normalization layer can map Airtel to WAN/OPT1, formal sign-off is required to retire the legacy BSNL WAN reference.

7. **Module 25 (Power Restore — Removed WebGUI Vector & Cron Security Architecture):**
   - **Reason:** Legacy pfSense downloaded arbitrary bash scripts from an internal forum URL (`office.example.com`, which is currently offline) via WebGUI `/diag_command.php`. OPNsense has intentionally removed `/diag_command.php` for security, and OPNsense's cron subsystem enforces registered system actions in `/usr/local/opnsense/service/conf/actions.d/`. File deployment requires SSH bootstrap credentials.

---

## 4. What IS Fully Automated and Operational on Fresh OPNsense

The following subsystems can be provisioned cleanly by the automation on a fresh installation:
- **Module 01 (Bootstrap):** System status, hostname, domain, and API connectivity.
- **Module 02 (Interfaces):** Hardware interface mapping validation (`wan`, `lan`, `vtnet2`).
- **Module 03 (Packages):** Automated installation and verification of `os-freeradius`, `os-ddclient`, `os-wol`.
- **Module 04 (Users & Groups):** Creation of administrative groups (`old_network_adm_grp`, `network_adm_grp`) and user `network_admin`.
- **Module 05 (Gateway Groups):** Multi-WAN failover/load-balancing groups with dynamic gateway UUID resolution.
- **Module 06 (Gateway Monitors):** Live ICMP probe monitor IPs configured and verified with active telemetry.
- **Module 07 (DNS Resolver):** Unbound DNS server interfaces, DHCP registration, and forwarding.
- **Module 08 (DNS Host Overrides):** Host override records created and validated.
- **Module 11 (FreeRADIUS Base):** Service initialization, auth logging, and RADIUS client creation using secure environment secret.
- **Module 12 (FreeRADIUS MACs):** 17 MAC authentication accounts created and verified.
- **Module 14 (Watchdog / Monit):** Native core Monit daemon discovery and readiness.
- **Module 15 (Dynamic DNS):** DDClient configuration discovery.
- **Module 16 (Wake on LAN):** WOL host management API discovery.
- **Module 18 (Limiters / Shaper):** Speed limiters loaded with WAN speeds from configuration.
- **Module 24 (Dashboard):** Core system dashboard reachability.

---

## 5. Prerequisites for Achieving 100% Third-Party Fresh Deployment

To transition the deployment answer from **NO** to **YES**, the following four external actions must be executed:

1. **Update Workbook Passwords:** Replace `@` in the 17 FreeRADIUS user passwords with allowed special characters (`_`, `.`, `!`, `$`).
2. **Update Workbook DHCP Subnet:** Align the 71 static IP reservations in the `DHCPs` sheet with the active `192.168.1.0/24` subnet.
3. **Sign Off on Architectural Decisions:**
   - Standardize DHCP on Kea (and permit automation to remove the Dnsmasq LAN range).
   - Standardize DNS blocking on native OPNsense Unbound DNSBL.
   - Authorize `network_admin` ACL permissions.
   - Authorize 2-WAN normalization for legacy firewall rules.
4. **Deploy Power Restore Action via SSH:** Deploy the power restore script and action definition file to `/usr/local/opnsense/service/conf/actions.d/` as part of the initial server bootstrap.
