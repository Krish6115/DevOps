# OPNsense Automation — Canonical Project Structure

**Generated:** 2026-09-22 05:40 UTC  
**Repository:** `C:\Users\Admin\Desktop\Opnsense`  
**Status:** Post-Cleanup Canonical Structure  

---

## 1. Directory Tree Overview

```
Opnsense/
│
├── composite_run.py           # Master sequential orchestrator for Modules 01–25
├── config.ini                 # Central system configuration & safety approval gates
├── pf_opn_xls.xls             # Authoritative spreadsheet input (DHCP, users, aliases, rules)
├── README.md                  # Comprehensive administrator & developer guide
├── requirements.txt           # Python dependency definitions
├── .gitignore                 # Version control exclusion rules
│
├── libs/                      # Production automation library (Modules 01–25)
│   ├── __init__.py            # Library package initialization
│   ├── a_00_includes_config.py      # Configuration parser, dataclass schema, validation
│   ├── a_00_includes_datafetcher.py # Excel & Google Sheets data extractor with subnet translation
│   ├── a_00_includes_driver.py      # Selenium WebDriver factory (GUI fallback/bootstrap)
│   ├── a_00_includes_functions.py   # OPNsense REST API client, logging, context builder
│   ├── a_01_initialBootstrap.py     # Module 01: API connectivity & firmware preflight
│   ├── a_02_basicSettings.py        # Module 02: Hostname, domain, timezone, interface mappings
│   ├── a_03_installPackages.py      # Module 03: Plugin package management (os-*)
│   ├── a_04_groupsUserManager.py    # Module 04: RBAC groups, users, and privilege separation
│   ├── a_05_gatewayGroups.py        # Module 05: Multi-WAN failover gateway groups
│   ├── a_06_gatewayMonitorIPs.py    # Module 06: Gateway ICMP probe targets via dpinger
│   ├── a_07_dnsResolver.py          # Module 07: Unbound core resolver, DNSSEC, interfaces
│   ├── a_08_dnsOverrides.py         # Module 08: Static local DNS host overrides
│   ├── a_09_dhcpServer.py           # Module 09: Kea DHCPv4 LAN subnet & allocation pool
│   ├── a_10_dhcpMappings.py         # Module 10: Kea DHCP static host reservations (71 hosts)
│   ├── a_11_freeRadius.py           # Module 11: FreeRADIUS service & Captive Portal client
│   ├── a_12_freeRadiusMAC.py        # Module 12: Transparent MAC authentication accounts
│   ├── a_13_freeRadiusUsers.py      # Module 13: Named user credentials with secure hashing
│   ├── a_14_watchdog.py             # Module 14: Monit autonomous process watchdog & auto-heal
│   ├── a_15_DynDNS.py               # Module 15: os-ddclient dynamic DNS integration
│   ├── a_16_WOL.py                  # Module 16: Wake-on-LAN static host mappings
│   ├── a_17_opnsenseBlocklists.py   # Module 17: Native Unbound DNSBL filtering & blocklists
│   ├── a_18_limiters.py             # Module 18: Traffic Shaper pipes & dummynet bandwidth caps
│   ├── a_19_fwAliasesRulesNAT.py    # Module 19: Firewall aliases, filter rules, dual-WAN NAT
│   ├── a_20_captivePortalZone.py    # Module 20: Captive Portal zone on LAN interface
│   ├── a_21_captivePortalMAC.py     # Module 21: Captive Portal MAC pass-through allowlist
│   ├── a_22_captivePortalIP.py      # Module 22: Captive Portal management IP bypass allowlist
│   ├── a_23_captivePortalSettings.py# Module 23: RADIUS linkage & daily accounting cleanup cron
│   ├── a_24_dashboardSettings.py    # Module 24: System telemetry inspection & dashboard layout
│   ├── a_25_installPowerRestore.py  # Module 25: Cold-boot recovery watchdog (configd/cron)
│   ├── freeradius_common.py         # Shared FreeRADIUS payload and approval utilities
│   ├── gateway_identity.py          # Multi-WAN runtime gateway discovery & naming resolver
│   ├── module05_production_writer.py# Resilient production writer for gateway group tiers
│   ├── module05_schema_verifier.py  # Gateway group schema validator
│   ├── module06_dynamic_gateway_persistence.py # Gateway monitor IP persistence harness
│   ├── modules21_25_common.py       # Shared helper routines for Captive Portal and cron
│   ├── opnsense_backup.py           # Native configuration backup & validation engine
│   ├── schema_verification.py       # Structural schema verification helpers
│   └── webgui_verifier.py           # WebGUI state read-back verifier
│
├── tests/                     # 187-test automated unit and integration suite
│   ├── test_api_client.py
│   ├── test_backup.py
│   ├── test_config.py
│   ├── test_module02_planning.py
│   ├── test_module05_production_dry_run.py
│   ├── test_module05_production_writer.py
│   ├── test_module05_schema_verifier.py
│   ├── test_module06_dynamic_gateway_persistence.py
│   ├── test_module06_gateway_monitor_ips.py
│   ├── test_module09_kea_schema.py
│   ├── test_module15_dyndns.py
│   ├── test_module17_blocklists.py
│   ├── test_modules_01_03.py
│   ├── test_modules_04_06.py
│   ├── test_modules_07_10.py
│   ├── test_modules_11_13.py
│   ├── test_modules_14_20.py
│   ├── test_modules_21_25.py
│   └── test_phase2_schema_verification.py
│
├── docs/                      # Authoritative technical documentation and audit reports
│   ├── CLEANUP_INVENTORY.md   # Complete 370-file pre-cleanup classification table
│   ├── CLEANUP_CHANGELOG.md   # Exact audit record of deleted, archived, and kept files
│   ├── FINAL_PROJECT_STRUCTURE.md # This canonical structure definition
│   ├── MODULE_01_25_IMPACT_GUIDE.md # 14-section operational guide for every module
│   ├── NEW_FIREWALL_BASELINE.md     # Observed baseline of the target firewall
│   ├── NEW_FIREWALL_MODULE_EXECUTION_REPORT.md # Detailed before/after execution report
│   ├── NEW_FIREWALL_IMPACT_AUDIT_REPORT.md     # Final audit and classification report
│   ├── FINAL_PROJECT_HANDOVER_REPORT.md        # Comprehensive migration handover
│   ├── FINAL_PRODUCTION_COMPOSITE_REPORT.md    # Multi-checkpoint production audit
│   ├── OPNSENSE_BACKUP_RESTORE_PROCEDURE.md    # Standard operating procedure for backup/restore
│   ├── OPNSENSE_BACKUP_IMPLEMENTATION.md       # Backup architecture and endpoint design
│   ├── OPNSENSE_BACKUP_VALIDATION_REPORT.md    # Verification report of native backup mechanism
│   ├── OPNSENSE_BACKUP_RESEARCH.md             # Research notes on OPNsense backup endpoints
│   ├── OPNsense_Migration_Master_Specification.md # Desired-state architecture
│   ├── INTERFACE_MAPPING.md                    # Hardware to logical interface map
│   ├── GATEWAY_MAPPING.md                      # Gateway naming and tier hierarchy
│   ├── PACKAGE_CAPABILITY_MAPPING.md           # Plugin requirement definitions
│   └── archive/                                # Archived trace files, api samples, and raw dumps
│       ├── api_samples/       # Raw JSON endpoint discovery samples
│       ├── PHASE1/            # Early Phase 1 exploration artifacts
│       └── milestone_dumps/   # Intermediate text and configuration diff logs
│
├── data/                      # Supporting scripts and configuration templates
│   ├── powerrestore.sh        # Recovery script for unexpected power interruptions
│   └── actions_powerrestore.conf # OPNsense configd action definition
│
├── backups/                   # Validated native OPNsense configuration backups
│   ├── 20260922_045939_opnsense_config.xml       # Pre-automation baseline backup
│   ├── 20260922_045939_opnsense_config.sha256    # Cryptographic checksum
│   ├── 20260922_045939_opnsense_config_metadata.json # Structural verification metadata
│   ├── 20260922_050311_opnsense_config.*         # Composite Run 1 preflight backup
│   ├── 20260922_050321_opnsense_config.*         # Composite Run 2 preflight backup
│   └── archive/               # Older intermediate test backups (035552, 041918, etc.)
│
├── logs/                      # Active and authoritative production logs
│   ├── opnsense_automation.log# Active rotational runtime application log
│   ├── new_firewall_full_composite.log     # Composite Run 1 live execution log
│   ├── new_firewall_full_composite_rerun.log # Composite Run 2 100% NO_OP idempotency log
│   ├── new_firewall_module_execution.json  # Machine-readable execution record
│   ├── final_composite_production.log      # Milestone production log
│   ├── final_composite_production_rerun.log# Milestone rerun log
│   ├── final_live_readonly_state.json      # Direct API live state snapshot
│   └── archive/               # Intermediate milestone dry-run and test logs
│
└── tools/                     # Operational execution and audit utilities
    ├── step_by_step_runner.py # Step-by-step module-by-module execution with diffing
    └── run_full_automation_sequence.py # End-to-end automation sequence runner
```

---

## 2. Directory Purposes & Retention Rules

| Directory / File | Purpose | Retention Policy |
|---|---|---|
| `composite_run.py` | Orchestrates sequential execution of Modules 01–25 | **PERMANENT CORE** |
| `config.ini` | Master runtime configuration and safety approval gates | **PERMANENT CORE** |
| `pf_opn_xls.xls` | Primary business input workbook containing network datasets | **PERMANENT CORE** |
| `libs/` | Contains all module automation logic and helper libraries | **PERMANENT CORE** |
| `tests/` | Unit and integration test suite (187 test cases) | **PERMANENT CORE** |
| `docs/` | Authoritative technical, architectural, and handover reports | **PERMANENT CORE** |
| `data/` | Auxiliary shell scripts and configd action files | **PERMANENT CORE** |
| `backups/` | Native OPNsense configuration XML backups and SHA256 hashes | **PERMANENT RECOVERY** (Archives older test runs) |
| `logs/` | Authoritative live execution logs and JSON records | **PERMANENT AUDIT** (Archives intermediate dry runs) |
| `tools/` | Reusable operational utilities (step-by-step diff runner) | **OPERATIONAL UTILITY** |
| `backups/archive/` | Historical test backups from early validation passes | **ARCHIVE** |
| `logs/archive/` | Intermediate dry-run logs and rotated logs | **ARCHIVE** |
| `docs/archive/` | Raw JSON dumps and historical trace documents | **ARCHIVE** |
