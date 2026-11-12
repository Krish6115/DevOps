# OPNsense Firewall Automation Framework (Modules 01–25)

An enterprise-grade, REST API-driven configuration automation and migration suite for OPNsense firewalls. This project automates core firewall configuration, networking, access control, multi-WAN failover, DNS/DHCP infrastructure, RADIUS authentication, and security services.

---

## 1. Quick Start Guide

### Prerequisites
- Python 3.10+
- Network connectivity to OPNsense management IP (default: `https://192.168.1.1`)
- Administrative API Key and Secret provisioned in OPNsense (`System -> Access -> Users`)

### Environment Setup
Set your credentials in your shell or Windows environment:
```powershell
$env:OPNSENSE_API_KEY = "your_api_key_here"
$env:OPNSENSE_API_SECRET = "your_api_secret_here"
$env:OPNSENSE_RADIUS_SECRET = "your_radius_secret_here"
```

Install Python dependencies:
```powershell
pip install -r requirements.txt
```

---

## 2. Project Architecture & Directory Layout

```
Opnsense/
│
├── composite_run.py           # Primary sequential module orchestrator
├── config.ini                 # Central configuration and safety approval gates
├── pf_opn_xls.xls             # Authoritative workbook input (DHCP, users, aliases, rules)
├── README.md                  # This documentation
├── requirements.txt           # Python package dependencies
├── .gitignore                 # Version control exclusions
│
├── libs/                      # Modular automation implementation library
│   ├── a_00_includes_*.py     # Core drivers, configuration loaders, data fetchers
│   ├── a_01_*.py - a_25_*.py  # Production modules 01 through 25
│   └── opnsense_backup.py     # Native OPNsense configuration backup engine
│
├── tests/                     # 187-test automated unit and integration suite
│
├── docs/                      # Comprehensive technical architecture & execution reports
│   ├── MODULE_01_25_IMPACT_GUIDE.md
│   ├── NEW_FIREWALL_BASELINE.md
│   ├── NEW_FIREWALL_MODULE_EXECUTION_REPORT.md
│   ├── NEW_FIREWALL_IMPACT_AUDIT_REPORT.md
│   ├── OPNSENSE_BACKUP_RESTORE_PROCEDURE.md
│   └── archive/               # Historical development trace logs and raw samples
│
├── data/                      # Supporting scripts and configuration templates
│   ├── powerrestore.sh        # Power recovery shell script for Module 25
│   └── actions_powerrestore.conf # Configd action definition
│
├── backups/                   # Validated native OPNsense configuration backups
│   └── archive/               # Older intermediate test backups
│
└── logs/                      # Active and historical execution logs
    └── archive/               # Intermediate milestone and test run logs
```

---

## 3. Configuration & Safety Gates

All operational behavior is controlled via `config.ini`. By default, the project runs in **Safe Mode**:
```ini
[automation]
dry_run = true
stop_on_error = true

[api]
enabled = true
base_url = https://192.168.1.1
read_only = true
```

### Controlled Write Mode
To execute real configuration writes, an administrator must explicitly:
1. Set `dry_run = false`
2. Set `read_only = false`
3. Set the specific module approval gate to `true` under `[safety]` (e.g., `dhcp_mappings_approved = true`).

---

## 4. Running the Test Suite

Run the complete 187-test suite locally (no live firewall connection required; all endpoints use strict mock harnesses):
```powershell
python -m unittest discover -s tests -q
```
Expected result: `Ran 187 tests in ~1.5s: OK`.

---

## 5. Running the Composite Automation

To execute the entire module sequence (01 through 25):
```powershell
python composite_run.py
```
- In `dry_run = true` / `read_only = true` mode, this performs read-only discovery, preflight validation, and generates detailed plans without altering the firewall.
- In controlled write mode, it enforces preflight backup verification before executing any mutating calls, followed by automatic verification.

---

## 6. Summary of Modules 01–25

| Module | Name | Purpose |
|---|---|---|
| **01** | Initial Bootstrap | API authentication, TLS verification, firmware discovery |
| **02** | Basic Settings | Hostname, domain, timezone, interface mappings (`vtnet0/1/2`) |
| **03** | Install Packages | Plugin installation (`os-freeradius`, `os-ddclient`, `os-wol`) |
| **04** | Groups & Users | RBAC group `network_adm_grp` and user `network_admin` |
| **05** | Gateway Groups | Multi-WAN failover policy routing (`100MTATA_Th_40MAIRTEL`) |
| **06** | Gateway Monitor | Continuous external ICMP probe monitoring via `dpinger` |
| **07** | DNS Resolver | Unbound caching resolver, listening interfaces, DNSSEC |
| **08** | DNS Overrides | Local static A records (`office.example.com`, etc.) |
| **09** | Kea DHCP Server | Kea DHCPv4 daemon on LAN (`192.168.1.0/24`) |
| **10** | Kea Reservations | 71 static MAC-to-IP host reservations |
| **11** | FreeRADIUS Base | FreeRADIUS daemon and Captive Portal client (`192.168.1.1`) |
| **12** | FreeRADIUS MACs | Transparent MAC authentication accounts for headless devices |
| **13** | FreeRADIUS Users | Named user accounts and secure password hashing |
| **14** | Watchdog (Monit) | Autonomous process crash monitoring and auto-restart |
| **15** | Dynamic DNS | `os-ddclient` dynamic IP client |
| **16** | Wake on LAN | Static WOL host database (14 LAN workstations) |
| **17** | Blocklists / DNSBL | Native Unbound DNSBL filtering (StevenBlack, EasyList, AdGuard) |
| **18** | Traffic Shaper | 4 bandwidth limiter pipes via FreeBSD dummynet |
| **19** | Firewall & NAT | 16 aliases, 10 filter rules, dual-WAN NAT rules |
| **20** | Captive Portal Zone | Captive Portal zone `office_zone` on LAN |
| **21** | Portal MAC Allow | MAC pass-through bypass allowlist |
| **22** | Portal IP Allow | Management IP bypass allowlist |
| **23** | Portal Settings | RADIUS authentication link & daily accounting cleanup cron |
| **24** | Dashboard | System telemetry inspection and dashboard validation |
| **25** | Power Restore | Power recovery watchdog action (configd/cron) |

---

## 7. Backup & Disaster Recovery

The project incorporates a native OPNsense configuration backup mechanism (`libs/opnsense_backup.py`).
- Pre-automation and preflight backups are stored in `backups/`.
- Each backup consists of:
  1. `<timestamp>_opnsense_config.xml`: Full running XML configuration.
  2. `<timestamp>_opnsense_config.sha256`: Cryptographic integrity checksum.
  3. `<timestamp>_opnsense_config_metadata.json`: Structural verification metadata (omits all secrets).
- Complete step-by-step restoration procedures are documented in:  
  [`docs/OPNSENSE_BACKUP_RESTORE_PROCEDURE.md`](file:///c:/Users/Admin/Desktop/Opnsense/docs/OPNSENSE_BACKUP_RESTORE_PROCEDURE.md).

---

## 8. Module 25 Platform Boundary

OPNsense MVC REST API design intentionally does not expose arbitrary shell script upload endpoints.
- Deploying `/usr/local/bin/powerrestore.sh` and `/usr/local/opnsense/service/conf/actions.d/actions_powerrestore.conf` requires either:
  1. SSH file deployment (configured via `[ssh]` in `config.ini`), or
  2. Physical/virtual console file placement.
- When SSH is not configured, Module 25 safely completes with `PRODUCTION_COMPLETE_WITH_DOCUMENTED_PLATFORM_LIMITATION`.

---

## 9. Developer & Maintenance Safety Rules

1. **Never modify the pfSense reference project** (`C:\Users\Admin\Desktop\pfSense Installer`).
2. **Never touch or execute Modules 26–28** (strictly out of scope).
3. **Never hard-code secrets or credentials**; always use environment variables (`OPNSENSE_API_KEY`, `OPNSENSE_API_SECRET`, `OPNSENSE_RADIUS_SECRET`).
4. **Always leave the firewall in Safe Mode** (`dry_run = true`, `read_only = true`, all `_approved = false`) when handing over or finishing execution.
