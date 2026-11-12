# Migration Traceability - Helpers + Modules 01-03

## Helpers

| pfSense Source | OPNsense Target | Change | Reason | Verification |
|---|---|---|---|---|
| `a_00_includes_config.py` | `libs/a_00_includes_config.py` | Globals replaced by normalized dataclasses while preserving core config concepts | Avoid hidden platform assumptions | Unit tests validate config parsing and errors |
| `a_00_includes_datafetcher.py` | `libs/a_00_includes_datafetcher.py` | Workbook/Google Sheets retained; no OPNsense payload logic added | Keep data source platform-independent | Unit tests planned for workbook fixtures |
| `a_00_includes_driver.py` | `libs/a_00_includes_driver.py` | Lazy Selenium creation | API-first architecture must not start Firefox on import | Driver test verifies lazy behavior indirectly |
| `a_00_includes_functions.py` | `libs/a_00_includes_functions.py` | Replaced pfSense GUI helpers with logging, API client, RunContext, shared result types | OPNsense implementation should not inherit pfSense page semantics | API client unit tests |

## Module 01 - Initial Bootstrap

| pfSense Behavior | OPNsense Component | Change | Reason | Verification |
|---|---|---|---|---|
| pfSense setup wizard `wizard.php?xml=setup_wizard.xml` | `a_01_initialBootstrap.py` | Verify management/API reachability only in this phase | OPNsense bootstrap flow differs and API may need pre-existing credentials | Mock/unit tests; live API verification pending |
| Wizard applies WAN/DNS/admin password | Future verified OPNsense bootstrap flow | Not implemented yet | Prevent circular dependency and lockout risk | UNVERIFIED - MUST VERIFY ON LIVE OPNSENSE |

## Module 02 - Basic Settings

| pfSense Behavior | OPNsense Component | Change | Reason | Verification |
|---|---|---|---|---|
| Multi-page Selenium writes to DHCP, admin, firewall, network, gateways, DNS | `a_02_basicSettings.py` | Validate and discover state; writes blocked until payload verification | This module can break WebGUI/routing | Mock/unit tests; live API discovery pending |
| Gateway creation through interface GUI | OPNsense routing API candidate | No destructive recreation | Preserve default route and connectivity | UNVERIFIED - MUST VERIFY ON LIVE OPNSENSE |
| WebGUI protocol/port mutation | Future verified admin API/GUI fallback | Not enabled yet | Management lockout risk | UNVERIFIED - MUST VERIFY ON LIVE OPNSENSE |
| DHCP lease baseline | Future backend adapter | Backend detection required | Kea/Dnsmasq/legacy differ | UNVERIFIED - MUST VERIFY ON LIVE OPNSENSE |

## Module 03 - Package / Plugin Installation

| pfSense Behavior | OPNsense Component | Change | Reason | Verification |
|---|---|---|---|---|
| `installPackage()` searches pfSense package manager by package name | `a_03_installPackages.py` | Capability mapping to configured OPNsense package names | pfSense package names are not portable | Unit tests for no-package and package flow |
| Install every `PackagesToInstall` item | `[package_capability.*]` config | Require explicit verified mapping | Avoid installing wrong plugins | Live repository verification pending |
| Selenium package install | Firmware API | Use documented API endpoints | OPNsense supports firmware package API | Mock tests; live API pending |

## pfSense Project Safety

No files under `C:\Users\Admin\Desktop\pfSense_Installer\pfsense\Current_Script` were modified for this phase.
