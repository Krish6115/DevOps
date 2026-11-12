# Repository Cleanup & File Inventory

**Generated:** 2026-09-22 05:30 UTC  
**Repository:** `C:\Users\Admin\Desktop\Opnsense`  
**Scope:** Complete recursive inventory of all 370 files prior to cleanup.  

---

## 1. Inventory Summary & Classification Breakdown

| Classification Category | Count | Primary Types | Description |
|---|---|---|---|
| **A. KEEP — REQUIRED RUNTIME** | 48 | `.py`, `.ini`, `.xls`, `.conf`, `.sh` | Core runtime scripts, module implementations, driver, config |
| **B. KEEP — REQUIRED TESTING** | 19 | `.py` | Active test suite under `tests/` (187 unit tests) |
| **C. KEEP — REQUIRED DOCUMENTATION** | 43 | `.md` | Canonical reports, handover guides, backup restore procedures |
| **D. KEEP — REQUIRED CONFIGURATION/INPUT** | 5 | `.gitignore`, git metadata | Version control configuration |
| **E. KEEP — OPERATIONAL RECOVERY** | 14 | `.xml`, `.sha256`, `.json`, `.log` | Verified live backups and authoritative production logs |
| **F. ARCHIVE** | 147 | `.json`, `.txt`, `.md`, `.ini` | Milestone trace files, `docs/api_samples/`, older test backups |
| **G. DELETE — SAFE** | 94 | `.pyc`, `scratch/*`, debug runners | Python bytecode cache, one-off diagnostic scratch scripts |
| **H. REVIEW REQUIRED** | 0 | None | All files successfully identified and classified |
| **TOTAL INVENTORIED FILES** | **370** | | |

---

## 2. Detailed File Classification Table

### A. Core Runtime, Testing, Configuration & Recovery (Retained in Primary Tree)

| Relative Path | Size (Bytes) | Classification | Purpose |
|---|---|---|---|
| `.git/COMMIT_EDITMSG` | 14 | KEEP — REQUIRED CONFIGURATION/INPUT | Git version control metadata |
| `.git/HEAD` | 23 | KEEP — REQUIRED CONFIGURATION/INPUT | Git version control metadata |
| `.git/config` | 165 | KEEP — REQUIRED CONFIGURATION/INPUT | Git version control metadata |
| `.git/description` | 73 | KEEP — REQUIRED CONFIGURATION/INPUT | Git version control metadata |
| `.git/index` | 33020 | KEEP — REQUIRED CONFIGURATION/INPUT | Git version control metadata |
| `.gitignore` | 47 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `backups/20260922_045939_opnsense_config.sha256` | 103 | KEEP — OPERATIONAL RECOVERY | Recent production and pre-automation configuration recovery artifact |
| `backups/20260922_045939_opnsense_config.xml` | 211453 | KEEP — OPERATIONAL RECOVERY | Recent production and pre-automation configuration recovery artifact |
| `backups/20260922_045939_opnsense_config_metadata.json` | 1106 | KEEP — OPERATIONAL RECOVERY | Recent production and pre-automation configuration recovery artifact |
| `backups/20260922_050311_opnsense_config.sha256` | 103 | KEEP — OPERATIONAL RECOVERY | Recent production and pre-automation configuration recovery artifact |
| `backups/20260922_050311_opnsense_config.xml` | 211453 | KEEP — OPERATIONAL RECOVERY | Recent production and pre-automation configuration recovery artifact |
| `backups/20260922_050311_opnsense_config_metadata.json` | 1106 | KEEP — OPERATIONAL RECOVERY | Recent production and pre-automation configuration recovery artifact |
| `backups/20260922_050321_opnsense_config.sha256` | 103 | KEEP — OPERATIONAL RECOVERY | Recent production and pre-automation configuration recovery artifact |
| `backups/20260922_050321_opnsense_config.xml` | 211453 | KEEP — OPERATIONAL RECOVERY | Recent production and pre-automation configuration recovery artifact |
| `backups/20260922_050321_opnsense_config_metadata.json` | 1106 | KEEP — OPERATIONAL RECOVERY | Recent production and pre-automation configuration recovery artifact |
| `composite_run.py` | 4439 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `config.ini` | 4469 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `data/actions_powerrestore.conf` | 155 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `data/powerrestore.sh` | 331 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `docs/ANTIGRAVITY_FINAL_ACCEPTANCE_REPORT.md` | 12300 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/ANTIGRAVITY_HANDOFF.md` | 12468 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/ANTIGRAVITY_LIVE_VERIFICATION_REPORT.md` | 22234 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/ANTIGRAVITY_QUICKSTART.md` | 2719 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/API_AUTHENTICATION_VALIDATION.md` | 778 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/DHCP_BACKEND_DISCOVERY.md` | 961 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/DHCP_RESERVATION_CORRECTION_REQUIREMENT.md` | 3166 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/FINAL_01_25_ACCEPTANCE_REPORT.md` | 11271 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/FINAL_01_25_PRODUCTION_COMPLETION_REPORT.md` | 18805 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/FINAL_01_25_RELEASE_ACCEPTANCE.md` | 11083 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/FINAL_COMPOSITE_REVIEW_REPORT.md` | 10556 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/FINAL_GAP_REGISTER.md` | 18459 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/FINAL_PRE_PRODUCTION_READINESS_REPORT.md` | 6454 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/FINAL_PRODUCTION_COMPOSITE_REPORT.md` | 11417 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/FINAL_PROJECT_HANDOVER_REPORT.md` | 11124 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/FRESH_INSTALL_AUTOMATION_FINAL_AUDIT.md` | 14776 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/GATEWAY_MAPPING.md` | 1043 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/INTERFACE_MAPPING.md` | 1003 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/MODULE04_APPROVED_DECISIONS.json` | 9053 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/MODULE04_RESOLUTION_PLAN.md` | 11463 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/MODULE10_RESOLUTION_PLAN.md` | 2465 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/MODULES_01_10_FINAL_AUDIT.md` | 15693 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/MODULES_01_13_FINALIZATION_AUDIT.md` | 9825 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/MODULES_04_06_09_10_BLOCKER_INVESTIGATION.md` | 16562 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/MODULES_04_10_COMPLETION_CHECKPOINT.md` | 8367 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/MODULES_11_13_IMPLEMENTATION.md` | 10919 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/MODULES_14_20_FINALIZATION.md` | 2833 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/MODULES_14_20_IMPLEMENTATION.md` | 6278 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/MODULE_01_25_IMPACT_GUIDE.md` | 51657 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/NEW_FIREWALL_BASELINE.md` | 6461 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/NEW_FIREWALL_IMPACT_AUDIT_REPORT.md` | 7668 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/NEW_FIREWALL_MODULE_EXECUTION_REPORT.md` | 43454 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/OPNSENSE_BACKUP_IMPLEMENTATION.md` | 7276 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/OPNSENSE_BACKUP_RESEARCH.md` | 10216 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/OPNSENSE_BACKUP_RESTORE_PROCEDURE.md` | 5853 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/OPNSENSE_BACKUP_VALIDATION_REPORT.md` | 8746 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/OPNsense_Implementation_Status.md` | 5104 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/OPNsense_Migration_Master_Specification.md` | 91598 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/PACKAGE_API_DISCOVERY.md` | 2640 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/PACKAGE_CAPABILITY_MAPPING.md` | 1664 | KEEP — REQUIRED DOCUMENTATION | Canonical architecture, execution report, handover, or restore documentation |
| `docs/PRIVILEGE_DECISION_REQUIRED.md` | 5489 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/THIRD_PARTY_DEPLOYMENT_TEST.md` | 6220 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `docs/THIRD_PARTY_FRESH_INSTALL_ACCEPTANCE.md` | 8271 | KEEP — REQUIRED DOCUMENTATION | Supporting technical documentation |
| `libs/__init__.py` | 158 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_00_includes_config.py` | 23493 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_00_includes_datafetcher.py` | 6431 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_00_includes_driver.py` | 2122 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_00_includes_functions.py` | 10228 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_01_initialBootstrap.py` | 1894 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_02_basicSettings.py` | 24890 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_03_installPackages.py` | 6707 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_04_groupsUserManager.py` | 26056 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_05_gatewayGroups.py` | 16976 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_06_gatewayMonitorIPs.py` | 16084 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_07_dnsResolver.py` | 7733 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_08_dnsOverrides.py` | 10402 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_09_dhcpServer.py` | 18666 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_10_dhcpMappings.py` | 15095 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_11_freeRadius.py` | 10557 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_12_freeRadiusMAC.py` | 7790 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_13_freeRadiusUsers.py` | 7723 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_14_watchdog.py` | 14542 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_15_DynDNS.py` | 15202 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_16_WOL.py` | 8485 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_17_opnsenseBlocklists.py` | 13101 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_17_pfBlocker.py` | 594 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_18_limiters.py` | 16890 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_19_fwAliasesRulesNAT.py` | 21488 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_20_captivePortalZone.py` | 7156 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_21_captivePortalMAC.py` | 9194 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_22_captivePortalIP.py` | 8923 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_23_captivePortalSettings.py` | 8951 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_24_dashboardSettings.py` | 1835 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/a_25_installPowerRestore.py` | 8385 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/freeradius_common.py` | 9050 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/gateway_identity.py` | 2946 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/module05_production_writer.py` | 18630 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/module05_schema_verifier.py` | 17792 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/module06_dynamic_gateway_persistence.py` | 4689 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/modules21_25_common.py` | 1309 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/opnsense_backup.py` | 13264 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/schema_verification.py` | 2350 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `libs/webgui_verifier.py` | 3704 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `logs/final_composite_production.log` | 269062 | KEEP — OPERATIONAL RECOVERY | Authoritative production execution and idempotency evidence |
| `logs/final_composite_production_rerun.log` | 134002 | KEEP — OPERATIONAL RECOVERY | Authoritative production execution and idempotency evidence |
| `logs/new_firewall_full_composite.log` | 134016 | KEEP — OPERATIONAL RECOVERY | Authoritative production execution and idempotency evidence |
| `logs/new_firewall_full_composite_rerun.log` | 134018 | KEEP — OPERATIONAL RECOVERY | Authoritative production execution and idempotency evidence |
| `logs/new_firewall_module_execution.json` | 18510 | KEEP — OPERATIONAL RECOVERY | Authoritative production execution and idempotency evidence |
| `logs/opnsense_automation.log` | 362153 | KEEP — REQUIRED RUNTIME | Active rotational runtime application log |
| `logs/opnsense_automation.log.1` | 1048502 | KEEP — REQUIRED RUNTIME | Active rotational runtime application log |
| `pf_opn_xls.xls` | 127210 | KEEP — REQUIRED RUNTIME | Core runtime code, driver, module logic, config, or data |
| `tests/test_api_client.py` | 2036 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_backup.py` | 10295 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_config.py` | 2320 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_module02_planning.py` | 4788 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_module05_production_dry_run.py` | 6986 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_module05_production_writer.py` | 4818 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_module05_schema_verifier.py` | 5508 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_module06_dynamic_gateway_persistence.py` | 3592 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_module06_gateway_monitor_ips.py` | 6852 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_module09_kea_schema.py` | 4920 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_module15_dyndns.py` | 7287 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_module17_blocklists.py` | 8224 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_modules_01_03.py` | 1716 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_modules_04_06.py` | 5640 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_modules_07_10.py` | 11336 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_modules_11_13.py` | 9441 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_modules_14_20.py` | 3949 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_modules_21_25.py` | 4071 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |
| `tests/test_phase2_schema_verification.py` | 7514 | KEEP — REQUIRED TESTING | Active test suite component (187 test suite) |

---

## 3. Detailed Audit of Files Proposed for Archive or Safe Deletion

| Path | Category | Proposed Action | Purpose / Why it Exists | Code / Doc References | Runtime / Recovery Need |
|---|---|---|---|---|---|
| `__pycache__/capture_composite.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `__pycache__/capture_composite2.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `__pycache__/composite_run.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `backups/20260922_035552_opnsense_config.sha256` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | `docs\FINAL_PRE_PRODUCTION_READINESS_REPORT.md`, `docs\OPNSENSE_BACKUP_VALIDATION_REPORT.md` | None (obsolete / archived) |
| `backups/20260922_035552_opnsense_config.xml` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | `backups\20260922_035552_opnsense_config_metadata.json`, `docs\FINAL_PRE_PRODUCTION_READINESS_REPORT.md`, `docs\OPNSENSE_BACKUP_VALIDATION_REPORT.md` | None (obsolete / archived) |
| `backups/20260922_035552_opnsense_config_metadata.json` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | `docs\FINAL_PRE_PRODUCTION_READINESS_REPORT.md`, `docs\OPNSENSE_BACKUP_VALIDATION_REPORT.md` | None (obsolete / archived) |
| `backups/20260922_041918_opnsense_config.sha256` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | `docs\FINAL_PRODUCTION_COMPOSITE_REPORT.md`, `docs\FINAL_PROJECT_HANDOVER_REPORT.md` | None (obsolete / archived) |
| `backups/20260922_041918_opnsense_config.xml` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | `backups\20260922_041918_opnsense_config_metadata.json`, `docs\FINAL_PRODUCTION_COMPOSITE_REPORT.md`, `docs\FINAL_PROJECT_HANDOVER_REPORT.md` | None (obsolete / archived) |
| `backups/20260922_041918_opnsense_config_metadata.json` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | `docs\FINAL_PRODUCTION_COMPOSITE_REPORT.md`, `docs\FINAL_PROJECT_HANDOVER_REPORT.md` | None (obsolete / archived) |
| `backups/20260922_042000_opnsense_config.sha256` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | None | None (obsolete / archived) |
| `backups/20260922_042000_opnsense_config.xml` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | `backups\20260922_042000_opnsense_config_metadata.json` | None (obsolete / archived) |
| `backups/20260922_042000_opnsense_config_metadata.json` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | None | None (obsolete / archived) |
| `backups/20260922_042036_opnsense_config.sha256` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | None | None (obsolete / archived) |
| `backups/20260922_042036_opnsense_config.xml` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | `backups\20260922_042036_opnsense_config_metadata.json` | None (obsolete / archived) |
| `backups/20260922_042036_opnsense_config_metadata.json` | ARCHIVE | MOVE_TO_ARCHIVE | Older intermediate test backup; move to backups/archive/ | None | None (obsolete / archived) |
| `capture_composite.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `capture_composite2.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `config.ini.safe_backup_handover` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | `docs\FINAL_01_25_RELEASE_ACCEPTANCE.md` | None (obsolete / archived) |
| `config_production.ini` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | `docs\FINAL_01_25_RELEASE_ACCEPTANCE.md` | None (obsolete / archived) |
| `docs/MIGRATION_TRACEABILITY_01_03.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MIGRATION_TRACEABILITY_01_06.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MIGRATION_TRACEABILITY_01_10.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MIGRATION_TRACEABILITY_01_13.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MIGRATION_TRACEABILITY_01_20.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_01_API_DISCOVERY.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_02_INTERFACE_ASSIGNMENT_WRITE_DESIGN.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_02_READONLY_STATE_AND_PAYLOAD_PLAN.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_03_READONLY_PACKAGE_PLAN.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_04_API_SCHEMA_EVIDENCE.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MIGRATION_TRACEABILITY_01_06.md` | None (obsolete / archived) |
| `docs/MODULE_04_CONTROLLED_WRITE_VERIFICATION.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MIGRATION_TRACEABILITY_01_06.md`, `docs\MODULES_01_10_FINAL_AUDIT.md` | None (obsolete / archived) |
| `docs/MODULE_04_IMPLEMENTATION_STATUS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_04_PFSENSE_TO_OPNSENSE_ANALYSIS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_04_PHASE3_IMPLEMENTATION.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\ANTIGRAVITY_QUICKSTART.md` | None (obsolete / archived) |
| `docs/MODULE_05_API_SCHEMA_EVIDENCE.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MIGRATION_TRACEABILITY_01_06.md` | None (obsolete / archived) |
| `docs/MODULE_05_CONTROLLED_WRITE_VERIFICATION.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MIGRATION_TRACEABILITY_01_06.md` | None (obsolete / archived) |
| `docs/MODULE_05_GATEWAY_GROUP_WRITE_DESIGN.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_05_IMPLEMENTATION_STATUS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_05_PFSENSE_TO_OPNSENSE_ANALYSIS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_05_PRODUCTION_DRY_RUN.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_05_PRODUCTION_WRITE_VERIFICATION.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `libs\module05_production_writer.py`, `docs\MODULE_05_IMPLEMENTATION_STATUS.md`, `libs\module05_production_writer.py` | None (obsolete / archived) |
| `docs/MODULE_06_API_SCHEMA_EVIDENCE.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MIGRATION_TRACEABILITY_01_06.md` | None (obsolete / archived) |
| `docs/MODULE_06_CONTROLLED_WRITE_VERIFICATION.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MIGRATION_TRACEABILITY_01_06.md` | None (obsolete / archived) |
| `docs/MODULE_06_DYNAMIC_GATEWAY_PERSISTENCE_TEST.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_06_GATEWAY_MONITOR_DRY_RUN_CHECKPOINT.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_06_GATEWAY_MONITOR_WRITE_DESIGN.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_06_IMPLEMENTATION_STATUS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_06_PFSENSE_TO_OPNSENSE_ANALYSIS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_07_IMPLEMENTATION_STATUS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_07_PFSENSE_TO_OPNSENSE_ANALYSIS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_08_IMPLEMENTATION_STATUS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_08_PFSENSE_TO_OPNSENSE_ANALYSIS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_09_IMPLEMENTATION_STATUS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_09_KEA_SCHEMA_VERIFICATION.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_09_PFSENSE_TO_OPNSENSE_ANALYSIS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_10_IMPLEMENTATION_STATUS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_10_PFSENSE_TO_OPNSENSE_ANALYSIS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/MODULE_DEPENDENCY_GRAPH.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/OPNSENSE CONFIGURATION.txt` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/PHASE1/PHASE1_LIVE_VALIDATION.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/PHASE1B_API_SCHEMA_DISCOVERY.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/PHASE1C_INTERFACE_GATEWAY_MIGRATION_ANALYSIS.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\FINAL_GAP_REGISTER.md` | None (obsolete / archived) |
| `docs/PHASE1D_MODULE02_CONTROLLED_WRITE_VALIDATION.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MODULES_01_10_FINAL_AUDIT.md` | None (obsolete / archived) |
| `docs/PHASE1_LIVE_VALIDATION.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/PHASE2A_MODULE05_LIVE_SCHEMA_VERIFICATION.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/PHASE2A_MODULE05_PREFLIGHT.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `libs\module05_schema_verifier.py`, `libs\module05_schema_verifier.py` | None (obsolete / archived) |
| `docs/PHASE2A_MODULE05_RETRY_LIVE_SCHEMA_VERIFICATION.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `libs\module05_schema_verifier.py`, `libs\module05_schema_verifier.py` | None (obsolete / archived) |
| `docs/PHASE_3_IMPLEMENTATION_REPORT.md` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/auth_group_get_template.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/auth_group_search.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/auth_priv_get.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/auth_priv_search.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MODULE_04_API_SCHEMA_EVIDENCE.md` | None (obsolete / archived) |
| `docs/api_samples/auth_user_get_template.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/auth_user_search.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/authentication_blocked.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/dhcp.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\PHASE1B_API_SCHEMA_DISCOVERY.md`, `docs\PHASE1_LIVE_VALIDATION.md`, `docs\PHASE1\PHASE1_LIVE_VALIDATION.md` | None (obsolete / archived) |
| `docs/api_samples/dhcp_kea.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/dnsmasq.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/finalization_composite_01_20_run_1.txt` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/finalization_composite_01_20_run_2.txt` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/finalization_composite_run_1.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `capture_composite.py`, `docs\MODULES_01_13_FINALIZATION_AUDIT.md` | None (obsolete / archived) |
| `docs/api_samples/finalization_composite_run_2.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `capture_composite2.py`, `docs\MODULES_01_13_FINALIZATION_AUDIT.md` | None (obsolete / archived) |
| `docs/api_samples/firmware.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\PHASE1B_API_SCHEMA_DISCOVERY.md`, `docs\PHASE1_LIVE_VALIDATION.md`, `docs\PHASE1\PHASE1_LIVE_VALIDATION.md` | None (obsolete / archived) |
| `docs/api_samples/firmware_info_live.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/firmware_info_live_http10.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\PACKAGE_API_DISCOVERY.md` | None (obsolete / archived) |
| `docs/api_samples/gateway_get_OPT1_DHCP.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/gateway_get_WAN_DHCP.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/gateway_get_template.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/gateways.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\PHASE1B_API_SCHEMA_DISCOVERY.md`, `docs\PHASE1C_INTERFACE_GATEWAY_MIGRATION_ANALYSIS.md`, `docs\PHASE1_LIVE_VALIDATION.md`, `docs\PHASE1\PHASE1_LIVE_VALIDATION.md` | None (obsolete / archived) |
| `docs/api_samples/initial_setup.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\PHASE1B_API_SCHEMA_DISCOVERY.md`, `docs\PHASE1_LIVE_VALIDATION.md`, `docs\PHASE1\PHASE1_LIVE_VALIDATION.md` | None (obsolete / archived) |
| `docs/api_samples/interface_assignment.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/interface_settings.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/interfaces.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\PHASE1B_API_SCHEMA_DISCOVERY.md`, `docs\PHASE1C_INTERFACE_GATEWAY_MIGRATION_ANALYSIS.md`, `docs\PHASE1_LIVE_VALIDATION.md`, `docs\PHASE1\PHASE1_LIVE_VALIDATION.md` | None (obsolete / archived) |
| `docs/api_samples/module03_package_install_post_config.ini` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/module03_package_install_pre_config.ini` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/module05_production_after.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `libs\module05_production_writer.py`, `docs\MODULE_05_IMPLEMENTATION_STATUS.md`, `libs\module05_production_writer.py` | None (obsolete / archived) |
| `docs/api_samples/module05_production_before.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `libs\module05_production_writer.py`, `docs\MODULE_05_IMPLEMENTATION_STATUS.md`, `libs\module05_production_writer.py` | None (obsolete / archived) |
| `docs/api_samples/module05_production_lifecycle.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `libs\module05_production_writer.py`, `docs\MODULE_05_IMPLEMENTATION_STATUS.md`, `libs\module05_production_writer.py` | None (obsolete / archived) |
| `docs/api_samples/module06_dynamic_gateway_persistence_feasibility.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MODULE_06_DYNAMIC_GATEWAY_PERSISTENCE_TEST.md` | None (obsolete / archived) |
| `docs/api_samples/module06_isolated_test_feasibility.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MODULE_06_DYNAMIC_GATEWAY_PERSISTENCE_TEST.md` | None (obsolete / archived) |
| `docs/api_samples/module06_live_dry_run_plan.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MODULE_06_DYNAMIC_GATEWAY_PERSISTENCE_TEST.md`, `docs\MODULE_06_GATEWAY_MONITOR_DRY_RUN_CHECKPOINT.md`, `docs\MODULE_06_PFSENSE_TO_OPNSENSE_ANALYSIS.md` | None (obsolete / archived) |
| `docs/api_samples/module06_readonly_gateway_schema.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MODULE_06_DYNAMIC_GATEWAY_PERSISTENCE_TEST.md`, `docs\MODULE_06_GATEWAY_MONITOR_DRY_RUN_CHECKPOINT.md`, `docs\MODULE_06_PFSENSE_TO_OPNSENSE_ANALYSIS.md` | None (obsolete / archived) |
| `docs/api_samples/module07_10_final_live_validation.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/module07_dns_resolver_live_dry_run.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/module07_live_dry_run.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/module08_dns_overrides_live_dry_run.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/module08_live_dry_run.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/module09_dhcp_server_live_dry_run.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/module09_kea_readonly_schema_probe.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/module09_live_dry_run.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/module10_dhcp_static_mappings_live_dry_run.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/module10_live_dry_run.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules01_10_audit_live_readonly.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules01_10_audit_summary.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules01_10_final_composite_safe_run.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules04_06_09_10_blocker_investigation_evidence.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MODULES_04_06_09_10_BLOCKER_INVESTIGATION.md` | None (obsolete / archived) |
| `docs/api_samples/modules04_10_completion_dhcp_backend_probe.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules04_10_completion_schema_probe.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules04_10_completion_service_probe.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules07_10_endpoint_probe.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules07_10_final_dry_run_results.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules07_10_final_summary.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules07_10_live_dry_run_results.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules07_10_live_inputs.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/modules11_13_live_readonly.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MODULES_11_13_IMPLEMENTATION.md` | None (obsolete / archived) |
| `docs/api_samples/opt1_post_assignment.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/phase1b_endpoint_results.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\PHASE1B_API_SCHEMA_DISCOVERY.md`, `docs\PHASE1_LIVE_VALIDATION.md`, `docs\PHASE1\PHASE1_LIVE_VALIDATION.md` | None (obsolete / archived) |
| `docs/api_samples/phase2_module05_after_create.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/phase2_module05_after_failed_create_final.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\PHASE2A_MODULE05_LIVE_SCHEMA_VERIFICATION.md` | None (obsolete / archived) |
| `docs/api_samples/phase2_module05_before.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\PHASE2A_MODULE05_LIVE_SCHEMA_VERIFICATION.md` | None (obsolete / archived) |
| `docs/api_samples/phase2_module05_lifecycle.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/phase2_module05_retry_after_create.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `libs\module05_schema_verifier.py`, `libs\module05_schema_verifier.py` | None (obsolete / archived) |
| `docs/api_samples/phase2_module05_retry_after_delete.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `libs\module05_schema_verifier.py`, `libs\module05_schema_verifier.py` | None (obsolete / archived) |
| `docs/api_samples/phase2_module05_retry_after_update.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `libs\module05_schema_verifier.py`, `libs\module05_schema_verifier.py` | None (obsolete / archived) |
| `docs/api_samples/phase2_module05_retry_before.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `libs\module05_schema_verifier.py`, `libs\module05_schema_verifier.py` | None (obsolete / archived) |
| `docs/api_samples/phase2_module05_retry_lifecycle.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `libs\module05_schema_verifier.py`, `libs\module05_schema_verifier.py` | None (obsolete / archived) |
| `docs/api_samples/phase2b_module05_production_dry_run_plan.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/phase3_safe_composite_after_module03.txt` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/routing.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\PHASE1B_API_SCHEMA_DISCOVERY.md`, `docs\PHASE1C_INTERFACE_GATEWAY_MIGRATION_ANALYSIS.md`, `docs\PHASE1_LIVE_VALIDATION.md`, `docs\PHASE1\PHASE1_LIVE_VALIDATION.md` | None (obsolete / archived) |
| `docs/api_samples/routing_group_settings_get.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/routing_group_settings_search.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/api_samples/system.json` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\PHASE1B_API_SCHEMA_DISCOVERY.md`, `docs\PHASE1_LIVE_VALIDATION.md`, `docs\PHASE1\PHASE1_LIVE_VALIDATION.md` | None (obsolete / archived) |
| `docs/module04_config_before_20260917_123007.ini` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/module04_controlled_write_20260917_123007.txt` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/module04_controlled_write_retry2_20260917_123252.txt` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/module04_controlled_write_retry_20260917_123125.txt` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/module04_controlled_write_success_attempt_20260917_123355.txt` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `docs/module04_final_dry_run.txt` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | `docs\MODULE_04_PHASE3_IMPLEMENTATION.md` | None (obsolete / archived) |
| `docs/opn_settings.txt` | ARCHIVE | MOVE_TO_DOCS_ARCHIVE | Historical milestone, trace log, or raw API exploratory sample | None | None (obsolete / archived) |
| `geckodriver.log` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `libs/__pycache__/__init__.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_00_includes_config.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_00_includes_datafetcher.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_00_includes_driver.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_00_includes_functions.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_01_initialBootstrap.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_02_basicSettings.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_03_installPackages.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_04_groupsUserManager.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_05_gatewayGroups.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_06_gatewayMonitorIPs.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_07_dnsResolver.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_08_dnsOverrides.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_09_dhcpServer.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_10_dhcpMappings.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_11_freeRadius.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_12_freeRadiusMAC.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_13_freeRadiusUsers.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_14_watchdog.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_15_DynDNS.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_16_WOL.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_17_opnsenseBlocklists.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_17_pfBlocker.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_18_limiters.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_19_fwAliasesRulesNAT.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_20_captivePortalZone.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_21_captivePortalMAC.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_22_captivePortalIP.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_23_captivePortalSettings.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_24_dashboardSettings.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/a_25_installPowerRestore.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/freeradius_common.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/gateway_identity.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/module05_production_writer.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/module05_schema_verifier.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/module06_dynamic_gateway_persistence.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/modules21_25_common.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/opnsense_backup.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/schema_verification.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `libs/__pycache__/webgui_verifier.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `logs/dry_run_final_handover.log` | ARCHIVE | MOVE_TO_LOGS_ARCHIVE | Intermediate development/test log; archive | None | None (obsolete / archived) |
| `logs/final_composite_dry_run.log` | ARCHIVE | MOVE_TO_LOGS_ARCHIVE | Intermediate development/test log; archive | `docs\FINAL_COMPOSITE_REVIEW_REPORT.md` | None (obsolete / archived) |
| `logs/final_composite_dry_run_cmd.log` | ARCHIVE | MOVE_TO_LOGS_ARCHIVE | Intermediate development/test log; archive | `docs\FINAL_COMPOSITE_REVIEW_REPORT.md` | None (obsolete / archived) |
| `logs/final_live_readonly_state.json` | ARCHIVE | MOVE_TO_LOGS_ARCHIVE | Intermediate development/test log; archive | `docs\FINAL_COMPOSITE_REVIEW_REPORT.md` | None (obsolete / archived) |
| `logs/production_run_1.log` | ARCHIVE | MOVE_TO_LOGS_ARCHIVE | Intermediate development/test log; archive | None | None (obsolete / archived) |
| `logs/production_run_2.log` | ARCHIVE | MOVE_TO_LOGS_ARCHIVE | Intermediate development/test log; archive | None | None (obsolete / archived) |
| `scratch/__pycache__/probe_dnsmasq_api.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `scratch/analyze_pfblocker_source.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/baseline_data.json` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/check_dns_overrides.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/check_legacy_sheets.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/check_xampp.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/detailed_search.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/dump_all_privileges.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/dump_usergroups_previliges.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/dump_workbook_matches.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/find_kea_url.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/find_unbound_links.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/inspect_targets_detailed.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/inspect_workbook_targets.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/legacy_search.txt` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/legacy_search_proxmox.txt` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/legacy_search_proxmox_utf8.txt` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/legacy_search_utf8.txt` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/live_query.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/probe_dnsmasq_api.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/query_auth.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/query_subnets.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/run_full_automation_sequence.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/search_targets.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/search_targets_in_workbook.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/step_by_step_runner.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `scratch/verify_ips.py` | DELETE — SAFE | DELETE | Temporary development runner, probe script, debug log, or superseded config copy | None | None (obsolete / archived) |
| `tests/__pycache__/test_api_client.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_backup.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_config.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_module02_planning.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_module05_production_dry_run.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_module05_production_writer.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_module05_schema_verifier.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_module06_dynamic_gateway_persistence.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_module06_gateway_monitor_ips.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_module09_kea_schema.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_module15_dyndns.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_module17_blocklists.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_modules_01_03.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_modules_04_06.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_modules_07_10.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_modules_11_13.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_modules_14_20.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_modules_21_25.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |
| `tests/__pycache__/test_phase2_schema_verification.cpython-314.pyc` | DELETE — SAFE | DELETE | Python compiled bytecode; automatically regenerated | None | None (obsolete / archived) |