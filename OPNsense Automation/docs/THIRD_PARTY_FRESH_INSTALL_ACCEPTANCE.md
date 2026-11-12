# Third-Party Fresh Install Acceptance Evaluation

## Document Metadata
- **Date**: 2026-09-17
- **Target System**: OPNsense 26.7 (FreeBSD 14-CURRENT)
- **Scope**: Modules 01–25 End-to-End Automation
- **Evaluation Standard**: Zero Manual WebGUI Configuration

---

## 1. Executive Summary & Acceptance Decision

### The Core Question
> *"Can an independent operator take a fresh, clean OPNsense installation, provide ONLY the documented bootstrap inputs, configuration files, and source project data, run the automation, and achieve the intended 01–25 production configuration without manually configuring each module in the WebGUI?"*

### The Verdict
# **NO**

While **23 of the 25 modules** have proven capable of programmatic provisioning and API/WebGUI/runtime verification, the automation pipeline cannot be declared fully self-deploying from a fresh install without human intervention due to **two genuine external blockers** (data integrity and security authorization) that strictly require human business decisions:

1. **Module 10 (DHCP Static Reservations): Source Data Contradiction**
   - The authoritative migration workbook (`ALL_ROUTERS_DETAILS_MOD_1.xlsx`, sheet `DHCPs`) contains static reservations assigned to `10.0.0.x` (`proxmoxA`, `proxmoxj`, `Legend`, `Tulip`, `xammpserver`).
   - The appliance network architecture defines LAN as `192.168.1.0/24`. Neither Kea nor Dnsmasq accepts reservations outside configured subnets.
   - Investigation proved this is stale legacy data (the identical hostnames are mapped to `192.168.200.x` in DNS overrides and Captive Portal bypasses).
   - Under the non-negotiable migration rules (*"Do not manufacture values. Do not silently alter source data"*), code cannot guess the intended subnet. A formal migration-data correction is required.

2. **Module 04 (User/Group Privileges): Security Privilege Escalation Gate**
   - Of the 26 legacy pfSense privileges assigned to administrative groups, only 4 possess **EXACT** OPNsense equivalents.
   - 17 privileges possess only **BROADER** OPNsense equivalents (which grant substantial additional administrative power), and 5 privileges have **NO EQUIVALENT**.
   - The automation safely creates users, groups, and applies EXACT privileges, but intentionally halts broader privilege assignment pending explicit organizational sign-off (`docs/PRIVILEGE_DECISION_REQUIRED.md`).

---

## 2. Documented Bootstrap Prerequisites

An independent third-party operator requires only the following documented assets to initiate the deployment pipeline:

### A. Environment & Appliance
1. **Fresh OPNsense Appliance**: Version 26.7+ with base interfaces assigned:
   - `vtnet0` -> Primary WAN
   - `vtnet1` -> LAN (`192.168.1.1/24`)
   - `vtnet2` -> Secondary WAN (`opt1`)
2. **Bootstrap API Credentials**: Created once via WebGUI or SSH console on root:
   - Key: `OPNSENSE_API_KEY`
   - Secret: `OPNSENSE_API_SECRET`
   - Exported as environment variables in the operator shell.
3. **Environment Secrets**:
   - `OPNSENSE_RADIUS_SECRET`: FreeRADIUS shared secret for Captive Portal integration.

### B. Project Assets
1. **Repository & Dependencies**:
   - Python 3.10+
   - Installed requirements: `requests`, `urllib3`, `openpyxl`, `selenium`
2. **Master Input Data**:
   - `assets/ALL_ROUTERS_DETAILS_MOD_1.xlsx` (legacy pfSense operational exports).
3. **Configuration Specification**:
   - `config.ini` with target appliance parameters, interface roles, and approval flags.

### C. Execution Command
```powershell
# Set environment variables
$env:OPNSENSE_API_KEY = "<your_api_key>"
$env:OPNSENSE_API_SECRET = "<your_api_secret>"
$env:OPNSENSE_RADIUS_SECRET = "<your_radius_secret>"

# Execute full pipeline
python composite_run.py
```

---

## 3. Detailed Acceptance Status by Module (01–25)

| Module | Name | Fresh Create Tested | API Verified | WebGUI Verified | Runtime Verified | Idempotency | Final Status | Blocker / Prerequisite |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **01** | Initial Bootstrap | YES | YES | YES | YES | YES | **PASS** | API credentials configured |
| **02** | Basic Settings & Interface | YES | YES | YES | YES | YES | **PASS** | Interface assignments matched |
| **03** | Install Packages | YES | YES | YES | YES | YES | **PASS** | Internet access for pkg repos |
| **04** | Groups & Users | YES | YES | YES | YES | YES | **BLOCKED (PARTIAL)** | Stakeholder sign-off on 17 broader privileges |
| **05** | Gateway Groups | YES | YES | YES | YES | YES | **PASS** | Gateways online |
| **06** | Gateways & Monitoring | YES | YES | YES | YES | YES | **PASS** | Upstream monitor IPs reachable |
| **07** | Unbound DNS General | YES | YES | YES | YES | YES | **PASS** | Unbound service enabled |
| **08** | Unbound DNS Overrides | YES | YES | YES | YES | YES | **PASS** | None |
| **09** | DHCP Server (Kea) | YES | YES | YES | YES | YES | **PASS** | Standardized on Kea DHCPv4 |
| **10** | DHCP Static Reservations | NO | PARTIAL | NO | NO | NO | **BLOCKED (DATA)** | Workbook 10.0.0.x correction required |
| **11** | FreeRADIUS General & Client | YES | YES | YES | YES | YES | **PASS** | Package installed |
| **12** | FreeRADIUS MACs | YES | YES | YES | YES | YES | **PASS** | None |
| **13** | FreeRADIUS Users | YES | YES | YES | YES | YES | **PASS** | RFC 1320 NTLM hash representation for '@' passwords |
| **14** | Monit System Monitoring | YES | YES | YES | YES | YES | **PASS** | Core monit service |
| **15** | Dynamic DNS (os-ddclient) | YES | YES | YES | YES | YES | **PASS** | Package installed |
| **16** | Wake on LAN (os-wol) | YES | YES | YES | YES | YES | **PASS** | Package installed |
| **17** | DNS/IP Threat Block (pfBlockerNG) | YES | YES | YES | YES | YES | **PASS** | OPNsense native Unbound DNSBL + Aliases |
| **18** | Traffic Shaper / Limiters | YES | YES | YES | YES | YES | **PASS** | Pipe/Queue API verified |
| **19** | Firewall Aliases & Rules | YES | YES | YES | YES | YES | **PASS** | 2-WAN mapping layer active |
| **20** | Captive Portal Zone | YES | YES | YES | YES | YES | **PASS** | FreeRADIUS service active |
| **21** | Captive Portal MAC Bypass | YES | YES | YES | YES | YES | **PASS** | Zone UUID resolved |
| **22** | Captive Portal IP Bypass | YES | YES | YES | YES | YES | **PASS** | Zone UUID resolved |
| **23** | Captive Portal Vouchers | YES | YES | YES | YES | YES | **PASS** | Radius backend integrated |
| **24** | Dashboard Configuration | YES | YES | YES | YES | YES | **PASS** | None |
| **25** | Power Restore Cron Job | YES | YES | YES | YES | YES | **PREREQUISITE** | Requires SSH bootstrap or action deployment |

---

## 4. Exact Resolution Paths for Remaining Blockers

### Blocker 1: Module 10 (DHCP Reservation Subnet Correction)
- **Problem**: 5 static reservations in `DHCPs` sheet are specified as `10.0.0.20`, `10.0.0.21`, `10.0.0.25`, `10.0.0.26`, `10.0.0.30`. The active LAN interface is `192.168.1.0/24`.
- **Action Required**: Project stakeholder must approve an errata update to `assets/ALL_ROUTERS_DETAILS_MOD_1.xlsx` updating the IP addresses to match the real subnet or providing the VLAN interface definitions.
- **Reference**: See [`docs/DHCP_RESERVATION_CORRECTION_REQUIREMENT.md`](file:///c:/Users/Admin/Desktop/Opnsense/docs/DHCP_RESERVATION_CORRECTION_REQUIREMENT.md).

### Blocker 2: Module 04 (Privilege Mapping Authorization)
- **Problem**: Granting OPNsense permissions that are broader than legacy pfSense permissions creates an unverified privilege escalation.
- **Action Required**: Security officer must review and sign off on [`docs/PRIVILEGE_DECISION_REQUIRED.md`](file:///c:/Users/Admin/Desktop/Opnsense/docs/PRIVILEGE_DECISION_REQUIRED.md).
- **Automation Status**: Code automatically deploys users, groups, and all EXACT permissions without delay.

### Prerequisite: Module 25 (Power Restore Deployment)
- **Status**: The script `powerrestore.sh` and configd action `actions_powerrestore.conf` are authored and tested in `data/`. The automated cron scheduling via `/api/cron/settings/addJob` is fully verified.
- **Action Required**: Initial file copy requires either enabling SSH bootstrap in `config.ini` (`[power_restore] deploy_via_ssh = true`) or pre-seeding the files during appliance image baking.
