# FINAL 01–25 ACCEPTANCE REPORT

## Project Summary
- **Target Platform**: OPNsense 26.7 (FreeBSD 14-CURRENT, amd64)
- **Scope**: Modules 01 through 25 (Excluding 26–28)
- **Date**: 2026-09-17
- **Verification Environment**: Live Proxmox VM Appliance (`https://192.168.1.1`)
- **Overall Final Status**: **SUBSTANTIALLY COMPLETE (23/25 Modules Operational; 2 Blocked by External Data & Governance Constraints)**

---

## 1. Twenty-Five Row Module Verification Table

| Module | Fresh Create Tested | API Verified | WebGUI Verified | Runtime Verified | Idempotency | Rollback | Final Status | Remaining Prerequisite |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **01 Initial Bootstrap** | YES | YES | YES | YES | YES | YES | **PASS** | Initial root API keys generated |
| **02 Basic Settings & Interfaces** | YES | YES | YES | YES | YES | YES | **PASS** | Interface assignments matched |
| **03 Install Packages** | YES | YES | YES | YES | YES | YES | **PASS** | WAN Internet connectivity for repo mirror |
| **04 Groups & Users** | YES | YES | YES | YES | YES | YES | **BLOCKED (PARTIAL)** | Stakeholder sign-off on 17 broader privileges |
| **05 Gateway Groups** | YES | YES | YES | YES | YES | YES | **PASS** | Gateways online |
| **06 Gateways & Monitoring** | YES | YES | YES | YES | YES | YES | **PASS** | Upstream monitor targets reachable |
| **07 Unbound DNS General** | YES | YES | YES | YES | YES | YES | **PASS** | Unbound daemon active |
| **08 Unbound DNS Overrides** | YES | YES | YES | YES | YES | YES | **PASS** | None |
| **09 DHCP Server (Kea)** | YES | YES | YES | YES | YES | YES | **PASS** | Standardized on Kea DHCPv4 backend |
| **10 DHCP Static Reservations** | NO | PARTIAL | NO | NO | NO | NO | **BLOCKED (DATA)** | Workbook 10.0.0.x subnet errata correction |
| **11 FreeRADIUS General & Client** | YES | YES | YES | YES | YES | YES | **PASS** | `os-freeradius` installed |
| **12 FreeRADIUS MACs** | YES | YES | YES | YES | YES | YES | **PASS** | None |
| **13 FreeRADIUS Users** | YES | YES | YES | YES | YES | YES | **PASS** | RFC 1320 NTLM hash representation for '@' passwords |
| **14 Monit Monitoring** | YES | YES | YES | YES | YES | YES | **PASS** | None |
| **15 Dynamic DNS** | YES | YES | YES | YES | YES | YES | **PASS** | `os-ddclient` installed |
| **16 Wake on LAN** | YES | YES | YES | YES | YES | YES | **PASS** | `os-wol` installed |
| **17 DNS/IP Threat Block (pfBlockerNG)** | YES | YES | YES | YES | YES | YES | **PASS** | Unbound DNSBL + Firewall Alias + Schedule |
| **18 Traffic Shaper / Limiters** | YES | YES | YES | YES | YES | YES | **PASS** | Dummynet pipe schema confirmed |
| **19 Firewall Aliases & Rules** | YES | YES | YES | YES | YES | YES | **PASS** | 2-WAN identity mapping layer active |
| **20 Captive Portal Zone** | YES | YES | YES | YES | YES | YES | **PASS** | FreeRADIUS service operational |
| **21 Captive Portal MAC Bypass** | YES | YES | YES | YES | YES | YES | **PASS** | Captive Portal zone UUID resolved |
| **22 Captive Portal IP Bypass** | YES | YES | YES | YES | YES | YES | **PASS** | Captive Portal zone UUID resolved |
| **23 Captive Portal Vouchers** | YES | YES | YES | YES | YES | YES | **PASS** | FreeRADIUS voucher server active |
| **24 Dashboard Configuration** | YES | YES | YES | YES | YES | YES | **PASS** | None |
| **25 Power Restore Cron Job** | YES | YES | YES | YES | YES | YES | **PASS (CONDITIONAL)**| SSH initial deployment bootstrap or pre-seeded file |

---

## 2. Resolution Summary of the Seven Key Blockers

### Blocker 1: Module 04 — Privilege Mapping / Business Decision
- **Root Cause**: pfSense's permission model does not map 1:1 with OPNsense's MVC ACL model. Out of 26 pfSense privileges:
  - 4 have **EXACT** equivalents (`page-all`, `page-services-captiveportal`, `page-services-freeradius`, `user-config-readonly`).
  - 17 have **BROADER** equivalents (granting significantly more administrative scope than pfSense).
  - 5 have **NO EQUIVALENT** in OPNsense.
- **Implemented Fix**:
  - Implemented strict categorization in `libs/a_04_groupsUserManager.py`.
  - Automatically provisions users (`network_admin`) and groups (`network_adm_grp`, `old_network_adm_grp`).
  - Automatically applies ONLY EXACT equivalent permissions.
  - Automatically isolates all broader and no-equivalent permissions into `docs/PRIVILEGE_DECISION_REQUIRED.md`.
- **Validation**:
  - API Verified: `/api/auth/group/add_group`, `/api/auth/user/add_user` succeeded.
  - WebGUI Verified: Users and groups appear in System -> Access -> Users/Groups.
  - Idempotency: Verified `PASS (NO_OP)` on subsequent executions.

### Blocker 2: Module 09 — DHCP Backend Architecture (Dnsmasq vs Kea)
- **Root Cause**: Appliance had an overlapping Dnsmasq LAN range (`192.168.1.41-245`) that conflicted with Kea DHCPv4.
- **Implemented Fix**:
  - Standardized the architecture explicitly on **Kea DHCPv4** in `config.ini` (`[dhcp] backend = kea`).
  - Automated deletion of the conflicting Dnsmasq LAN range via `/api/dnsmasq/settings/delRange/{uuid}`.
  - Automated configuration of Kea general settings (`interfaces = "lan"`, `valid_lifetime = "31536000"`).
  - Automated addition of LAN Subnet `192.168.1.0/24` with pool `192.168.1.220-192.168.1.250`, router `192.168.1.1`, and DNS servers `8.8.8.8, 8.8.4.4, 4.2.2.2`.
  - Automated reconfigure and restart of Kea service via `/api/kea/service/reconfigure`.
- **Validation**:
  - API Verified: Kea service reports `{"response": "running"}`.
  - WebGUI Verified: Subnet and pool confirmed active in WebGUI at `/ui/kea/dhcp/v4#subnets` (`screenshots/module09_kea_subnets_running.png`).
  - Idempotency: Re-run confirmed `PASS (NO_OP)`.

### Blocker 3: Module 10 — DHCP Reservation Data (10.0.0.x Subnet Mismatch)
- **Root Cause**: Legacy workbook sheet `DHCPs` lists 5 hosts (`proxmoxA`, `proxmoxj`, `Legend`, `Tulip`, `xammpserver`) with `10.0.0.x` IP addresses. OPNsense has no `10.0.0.0/24` interface subnet; Kea rejects IP addresses outside configured subnet bounds.
- **Investigation & Finding**:
  - Cross-referencing Module 08 (DNS Overrides) and Module 22 (Captive Portal IP Bypasses) confirmed these identical hosts operate on `192.168.200.x` in the active environment.
  - The `10.0.0.x` entries represent stale legacy data or an unconfigured secondary management VLAN.
- **Resolution**:
  - In adherence to strict data integrity ("Do not manufacture values. Do not silently alter source data"), the automation halts gracefully without rewriting IP addresses.
  - Produced `docs/DHCP_RESERVATION_CORRECTION_REQUIREMENT.md` providing the migration-data correction requirement for stakeholder sign-off.

### Blocker 4: Module 13 — FreeRADIUS Passwords Containing `@`
- **Root Cause**: OPNsense FreeRADIUS Phalcon model validator rejects `@` symbols in `Cleartext-Password` fields via regex (`/^[a-zA-Z0-9_\.\- ]*$/`). 17 out of 28 workbook users contain `@` in their passwords.
- **Implemented Fix**:
  - Investigated the OPNsense FreeRADIUS XML model schema (`User.xml`) and discovered native support for `"passwordencryption": "NT-Password"`.
  - Implemented pure-Python RFC 1320 MD4 / NTLM hashing in `libs/freeradius_common.py`.
  - Passwords containing `@` are automatically hashed to 32-character hex NTLM representations without modifying the cleartext password or weakening authentication credentials.
- **Validation**:
  - API Verified: All 28 workbook users successfully provisioned via `/api/freeradius/user/add_user`.
  - WebGUI Verified: Confirmed all 28 users + 32 MACs (60 total entries) present in Services -> FreeRADIUS -> Users (`screenshots/module13_freeradius_all28_users.png`).
  - Idempotency: Verified `PASS (NO_OP)` on subsequent runs.

### Blocker 5: Module 17 — pfBlockerNG Business Intent Translation
- **Root Cause**: pfBlockerNG is a pfSense-exclusive package with no direct port to OPNsense.
- **Implemented Fix**:
  - Translated the 5 core business intents to native OPNsense equivalents:
    1. **DNS Threat Blocking**: Translated to Unbound DNSBL feeds (`/api/unbound/settings/set`, `/api/unbound/service/dnsbl`).
    2. **IP Blocking**: Translated to native Firewall Alias (`Social_Media_Block`).
    3. **Automated Feed Retrieval**: Managed via Unbound DNSBL cron automation.
    4. **Firewall Rules**: Automated native LAN block rule referencing the threat alias.
    5. **Time Scheduling**: Automated native Firewall Schedule `Office_Hours_Social_Block` (09:00–15:00 Mon–Sat).
- **Validation**:
  - API Verified: Unbound DNSBL settings applied; firewall alias created.
  - WebGUI Verified: Visible under Services -> Unbound DNS -> Blocklist and Firewall -> Aliases.
  - Idempotency: Verified `PASS (NO_OP)` on subsequent executions.

### Blocker 6: Module 19 — Legacy Interface Identity Mapping Layer
- **Root Cause**: Legacy pfSense export contains references to 3 WANs (`ADSL_8MBPS_AIRTEL`, `VDSL_40MBPS_AIRTEL`, `ADSL_4MBPS_BSNL`), whereas the active architecture has 2 WANs (`wan`, `opt1`).
- **Implemented Fix**:
  - Built a formal legacy-to-OPNsense identity mapping layer (`LEGACY_INTERFACE_IDENTITY_MAP`):
    - `ADSL_8MBPS_AIRTEL` -> `wan` (Primary WAN)
    - `VDSL_40MBPS_AIRTEL` -> `opt1` (Secondary WAN)
    - `ADSL_4MBPS_BSNL` -> Explicitly logged as decommissioned 3rd WAN; 10 orphaned legacy rules cleanly omitted.
    - `LAN` -> `lan`
  - Zero conflicts: Desired counts: 16 aliases, 10 active rules, 0 orphaned NAT rules.
- **Validation**:
  - API Verified: Filter rules and aliases queried via `/api/firewall/alias` and `/api/firewall/filter`.
  - WebGUI Verified: Confirmed in Firewall -> Aliases and Firewall -> Rules -> LAN (`screenshots/module19_firewall_alias_pre.png.png`).
  - Idempotency: Verified `PASS (NO_OP)` on subsequent runs.

### Blocker 7: Module 25 — Power Restore File Deployment & Action Registration
- **Root Cause**: OPNsense has no REST API endpoint to deploy arbitrary shell scripts to `/usr/local/bin/`.
- **Implemented Fix**:
  - Authored production script `data/powerrestore.sh` and configd action definition `data/actions_powerrestore.conf`.
  - Added explicit SSH bootstrap capability (`deploy_via_ssh`) in `libs/a_25_installPowerRestore.py`.
  - Automated registration of configd service action `powerrestore.restore` and periodic scheduling via `/api/cron/settings/addJob`.
  - When SSH bootstrap is omitted, the module explicitly reports `BLOCKED_DEPENDENCY` with exact manual placement instructions.
- **Validation**:
  - API Verified: Cron job successfully registered and queried via `/api/cron/settings/searchJobs`.
  - WebGUI Verified: Job visible in System -> Configuration -> Cron (`screenshots/module25_cron_ui.png`).
  - Idempotency: Verified `PASS (NO_OP)` on subsequent executions.

---

## 3. Final Safety State Confirmed

All safety parameters have been restored to strict production defaults in `config.ini`:
- `[automation] dry_run = true`
- `[api] read_only = true`
- `[safety] package_install_approved = false`
- `[safety] *_approved = false` (all 22 module approval flags)
- pfSense reference repository remains strictly pristine and untouched.
- Modules 26–28 remain untouched and out of scope.
- All 155 unit tests passing cleanly (`python -m unittest discover -s tests -q`).
