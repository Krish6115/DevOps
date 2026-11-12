# pfSense to OPNsense Migration Specification - Helpers + Modules 01-25

Status: Architecture/design checkpoint only  
Scope: Existing pfSense CE 2.8.1 automation helpers and production Modules 01-25  
Do not use this document as implementation code.

## Source Discipline

Primary source of truth: the current pfSense Python source under `pfsense/Current_Script/libs/`, `composite_run.py`, `config.ini`, and `pf.xls`.

Secondary source of truth: official OPNsense documentation and API documentation:

- OPNsense API structure and auth: https://docs.opnsense.org/development/api.html
- API usage and GUI network-inspection method: https://docs.opnsense.org/development/how-tos/api.html
- Auth/group API inspection example: https://docs.opnsense.org/development/how-tos/api.html
- User and group model: https://docs.opnsense.org/manual/users.html
- Routing/gateway API: https://docs.opnsense.org/development/api/core/routing.html
- Gateway concepts: https://docs.opnsense.org/manual/gateways.html
- Unbound manual: https://docs.opnsense.org/manual/unbound.html
- Kea DHCP manual: https://docs.opnsense.org/manual/kea.html
- Dnsmasq DNS/DHCP manual: https://docs.opnsense.org/manual/dnsmasq.html
- Captive portal API: https://docs.opnsense.org/development/api/core/captiveportal.html
- Captive portal manual: https://docs.opnsense.org/manual/captiveportal.html
- FreeRADIUS manual: https://docs.opnsense.org/manual/how-tos/freeradius.html
- Firewall aliases: https://docs.opnsense.org/manual/aliases.html
- Firewall API: https://docs.opnsense.org/development/api/core/firewall.html
- Traffic shaper API/manual: https://docs.opnsense.org/development/api/core/trafficshaper.html and https://docs.opnsense.org/manual/shaping.html
- Monit API: https://docs.opnsense.org/development/api/core/monit.html
- Cron API: https://docs.opnsense.org/development/api/core/cron.html
- Plugin/package concepts: https://docs.opnsense.org/manual/firmware.html

When this document says `UNVERIFIED - MUST VERIFY ON LIVE OPNSENSE`, the behavior must be proven on the target OPNsense CE VM before coding.

## Executive Summary

The OPNsense migration must preserve business intent, not pfSense page mechanics. The existing automation is Selenium-first and heavily tied to pfSense page URLs, DOM IDs, package XML pages, and GUI apply workflows. OPNsense exposes a large API surface and uses different object models, especially for gateways, traffic shaping, firewall rules, captive portal, Monit, and plugins.

Target strategy:

- Keep `config.ini`, `pf.xls`, and Google Sheets as raw business inputs where possible.
- Add a normalized configuration layer before platform-specific mapping.
- Prefer OPNsense API where officially supported and sufficient.
- Use Selenium only for initial bootstrap or verified API gaps.
- Preserve manual objects by using structured read/diff/update instead of delete/recreate.
- Treat secrets, shell execution, external downloads, and firewall/NAT changes as high-risk.

## Existing Execution Order

`composite_run.py` currently logs in and imports modules in this order:

`01 -> 02 -> 03 -> 04 -> 05 -> 06 -> 09 -> 10 -> 07 -> 08 -> 11 -> 12 -> 13 -> 17 -> 20 -> 21 -> 22 -> 23 -> 14 -> 15 -> 16 -> 18 -> 19 -> 26 -> 27 -> 28 -> 24 -> 25`

This specification covers production Modules 01-25 only. Modules 26-28 are later pfSense enhancements and are not part of this OPNsense migration spec.

# Helper Specifications

## Helper 1 - `a_00_includes_config.py`

Current purpose: Loads `config.ini` once and exposes module-level globals for WAN/LAN, gateway, DNS, admin, package, captive portal, DDNS, and power-restore values.

Current behavior:

- Reads `config.ini` from the process working directory.
- Splits comma/space separated list values with `re.split(r'[,\\s]\\s*', value)`.
- Exposes globals such as `WANInterfaceIDs`, `WANInterfaceNames`, `WANGatewayNames`, `DNSServers`, `PackagesToInstall`, `CaptivePortalPassword`, and power-restore paths.

pfSense assumptions:

- Interface identifiers such as `wan`, `lan`, `opt1`.
- pfSense WebGUI is HTTP on `LANInterfaceIP:LANInterfacePort`.
- Package names are pfSense package names.
- Gateway and interface names map directly to pfSense form field IDs in some modules.

Platform-independent responsibilities:

- Load raw business/environment configuration.
- Provide validated settings to modules.

Problems/technical debt:

- No schema validation.
- No explicit platform field.
- List lengths are validated only in some modules.
- Secrets are stored and imported as plain globals.
- Some fields are pfSense-specific but not marked as such.

OPNsense requirement:

- Keep raw values reusable, but add normalized and platform-specific mapping.
- Introduce validation for list length, IP/CIDR, gateway names, interface identities, package names, ports, and secrets.

Decision: MODIFY.

Target responsibility:

- Load raw config.
- Validate common fields.
- Expose normalized config to a RunContext.
- Preserve pfSense compatibility while adding OPNsense mapping later.

Testing requirements:

- Missing config file.
- Invalid list lengths.
- Invalid IP/CIDR/port.
- Missing secrets.
- pfSense and OPNsense platform modes.

Security:

- Do not log secrets.
- Support future secret injection outside plain `config.ini`.

## Helper 2 - `a_00_includes_datafetcher.py`

Current purpose: Reads tabular automation data from local `pf.xls`/`pf.xlsx` or Google Sheets.

Current behavior:

- If `pf.xls` exists, uses local workbook automatically.
- Else prompts for local/online source.
- `fetchData(dataSection)` maps sheet name to fixed column counts.
- Supports `xlrd`, fallback to `openpyxl`, and Google Sheets.
- Reverses `fw_rules`.
- Default `actionTaken = "update"`.

pfSense assumptions:

- Sheet names and columns are directly consumed by pfSense modules.
- Values like interface names, privilege names, alias types, gateways, rule values, and package expectations are assumed pfSense-compatible.

Platform-independent responsibilities:

- Read raw tabular business data.
- Return clean row arrays.

Problems/technical debt:

- No schema object.
- No headers returned.
- No per-field validation.
- No platform mapping.
- Online spreadsheet ID is hardcoded.
- Sheet-specific column counts are embedded in code.

OPNsense requirement:

- Keep workbook/Google Sheet as reusable raw input.
- Add normalized schemas per sheet.
- Map platform-specific values after normalization.

Decision: MODIFY.

Testing:

- `.xls`, `.xlsx`, Google Sheets.
- Missing sheet.
- Empty row.
- Numeric strings.
- `fw_rules` order.

Security:

- Google credentials and tokens must not be committed or logged.

## Helper 3 - `a_00_includes_driver.py`

Current purpose: Creates Selenium 3 Firefox driver and global `wait`.

Current behavior:

- Uses FirefoxProfile.
- Sets GeckoDriver path under project.
- Uses Firefox executable path `C:\Program Files\Mozilla Firefox\firefox.exe`.
- Sets long Marionette timeout, debug prints, profile prefs, sandbox and graphics prefs.
- Exposes `driver` and `wait`.

pfSense assumptions:

- GUI automation is the primary implementation path.
- Windows client VM, Firefox ESR, Selenium 3.141.0.

Platform-independent responsibilities:

- Browser lifecycle for GUI-only operations.

Problems/technical debt:

- Hardcoded Windows Firefox path.
- Global mutable driver.
- Long implicit and explicit waits can hide failures.
- Not suitable as the main OPNsense API mechanism.

OPNsense requirement:

- Keep for bootstrap or GUI fallback.
- API client should be independent of Selenium.

Decision: MODIFY/SPLIT.

Target responsibility:

- Selenium adapter only.
- API client belongs in a separate OPNsense foundation module.

Testing:

- Firefox launch.
- Login page detection.
- Timeout reporting.
- No accidental second browser session.

Security:

- Avoid printing secrets; startup paths are safe to print.

## Helper 4 - `a_00_includes_functions.py`

Current purpose: Shared Selenium operations, login, waits, package installation, reboot, and cron creation.

Current behavior:

- `ensureOnPage(url, expected_id)` navigates, logs in if needed, reopens requested URL, waits for ID.
- `installPackage(packageName)` uses pfSense package manager pages.
- `add_cron(...)` uses pfSense cron package GUI.
- `applyChangesBtn()` clicks first visible success button with value `Apply Changes`.
- `reboot(port)` uses `diag_reboot.php`.

pfSense assumptions:

- Login form IDs `usernamefld`, `passwordfld`.
- Dashboard ID `widgets-col1`.
- Package manager URLs `pkg_mgr.php`, `pkg_mgr_installed.php`.
- Cron package paths `/packages/cron/cron.php`.
- Button classes/labels match pfSense.

Platform-independent responsibilities:

- None directly, except high-level ideas: navigate, authenticate, apply, verify.

Problems/technical debt:

- Broad Selenium helpers hide platform-specific assumptions.
- Some functions use page text and class names instead of structured status.
- `add_cron` and `installPackage` are pfSense-only despite generic names.

OPNsense requirement:

- Keep pfSense helpers untouched for pfSense.
- Create OPNsense API client and adapters later.
- Only use Selenium helper equivalents for verified GUI-only gaps.

Decision: SPLIT.

Testing:

- Login-required redirect.
- Apply-change detection.
- Package install success/failure.
- Cron duplicate detection.

Security:

- `add_cron` command values must be treated as shell-sensitive.

# Configuration Architecture

Raw input should remain common:

`config.ini` / `pf.xls` / Google Sheets -> DataFetcher -> Normalized Representation -> Platform Mapper -> pfSense Selenium or OPNsense API/Selenium adapter.

Values likely reusable:

- Users, groups, intended privileges after mapping.
- DNS host overrides.
- DHCP mappings.
- FreeRADIUS users and MACs after schema validation.
- WOL targets.
- Alias/rule/NAT business policy after value normalization.

Values needing mapping:

- Interface identifiers.
- Gateway names/UUIDs.
- Package names.
- Privilege IDs.
- Alias types.
- Firewall action/protocol/interface values.
- Captive portal zone/auth model.
- Traffic shaper pipe/queue/rule references.

Values likely pfSense-specific:

- pfSense package names: `freeradius3`, `cron`, `service_watchdog`, `pfblockerng`.
- pfSense WebGUI path names.
- pfSense cron package assumption.
- pfBlockerNG DNSBL category and custom script behavior.

# Module Specifications

## Module 01 - Initial Wizard

### 1. Current pfSense Purpose
Completes the pfSense setup wizard when the dashboard is not already available.

### 2. Source Code
- Python file: `libs/a_01_initialWizardSetup.py`
- Main script body only.
- Helper dependencies: `getUrl`, `loginIfRequired`, `clickBtn`, `fillText`, `selectByValueById`, `reboot`.
- Config dependencies: `LANInterfaceIP`, `LANInterfacePort`, `DNSServers`, `WANInterfaceIPs`, `WANInterfaceSubnetBitCounts`, `WANGatewayIPs`, `adminPassword`.

### 3. Current Inputs
- `config.ini`: LAN GUI IP/port, DNS servers, WAN IP/subnet/gateway, admin password.
- Environment: fresh pfSense WebGUI with setup wizard.
- Hardcoded: hostname `pfsense`, domain `localdomain`, timezone `Asia/Kolkata`, WAN type `Static`.

### 4. Current Outputs / Resulting State
Wizard completed, DNS/timezone/WAN/admin password set, usage dialog dismissed, system rebooted.

### 5. Current pfSense Workflow
Open dashboard -> if `widgets-col1` exists skip -> open `wizard.php?xml=setup_wizard.xml` -> click through wizard -> fill static WAN, DNS, admin password -> finish -> reboot.

### 6. Platform-Independent Business Intent
Bootstrap a new firewall into a manageable baseline state.

### 7. pfSense-Specific Implementation
Uses pfSense setup wizard XML page, IDs such as `hostname`, `primarydnsserver`, `configurationtype`, `newadminpassword`, `usage`, and pfSense reboot page.

### 8. OPNsense Capability
DIFFERENT MODEL. OPNsense has a different initial setup flow and API use requires credentials/API keys already provisioned.

### 9. Proposed OPNsense Implementation
Hybrid. Initial bootstrap may require Selenium or console/manual precondition. Once WebGUI and API credentials exist, switch to API.

### 10. Required Changes From pfSense
- Do not copy pfSense wizard.
- Split into bootstrap login/connectivity and baseline system settings.
- Add OPNsense-specific initial login/password/API-key strategy.

### 11. Data Mapping
`adminPassword` -> bootstrap admin credential -> OPNsense root/admin credential.  
`DNSServers` -> DNS list -> OPNsense system DNS fields/API.  
`WANInterface*` -> interface desired state -> OPNsense interface/routing model.

### 12. Identity / Object Matching
Bootstrap identity is firewall host, not a persisted object. Interfaces must be mapped by device/name after discovery.

### 13. Idempotency
If OPNsense is already configured and reachable, bootstrap should no-op and continue. Do not rerun a first-run wizard blindly.

### 14. Validation
Validate reachable WebGUI, expected admin credentials, LAN URL, DNS server IPs, WAN mode.

### 15. Apply / Reconfigure
UNVERIFIED - MUST VERIFY ON LIVE OPNSENSE.

### 16. Post-Apply Verification
Dashboard reachable, API access possible if configured, WAN/LAN not broken.

### 17. Failure Handling
If login/wizard state unknown, stop and report. Do not guess through setup screens.

### 18. Security Review
Admin password must not be logged.

### 19. Migration Decision
REDESIGN.

### 20. Migration Risk
HIGH because bootstrap can lock out administrators.

### 21. Manual OPNsense Verification Required
Verify first-login workflow and API credential creation on live OPNsense.

### 22. Open Questions
Will the target OPNsense VM already have root credentials and API keys, or must automation create them?

## Module 02 - Basic Settings

### 1. Current pfSense Purpose
Applies broad baseline settings: DHCP range, update check, WebGUI port/protocol, firewall table size, IPv6/network settings, thermal settings, logs, WAN/interface/gateway verification, DNS servers.

### 2. Source Code
- Python file: `libs/a_02_basicSettings.py`
- Functions: `setCheckboxState`, `isPortOpen`, `getActiveWebGuiBaseUrl`, `getGatewayNames`, `ensureInterfaceAssigned`, `ensureWanInterfaceAndGateway`.
- Helpers: Selenium helpers and `applyChangesBtn`.

### 3. Current Inputs
- `config.ini`: LAN IP/port, DHCP range, WAN interface/gateway arrays, DNS servers, admin credentials.
- Environment: WebGUI dashboard and assignable NICs.
- Discovered state: processor text, current gateways, interface assignment page.

### 4. Current Outputs / Resulting State
DHCP range, admin access, SSH, firewall table size, IPv6 disabled, logging size, WAN/OPT interfaces/gateways, DNS servers.

### 5. Current pfSense Workflow
Navigate multiple pfSense pages -> fill forms -> save/apply -> re-login after WebGUI port change -> verify gateways -> save DNS.

### 6. Platform-Independent Business Intent
Build the baseline management, DNS, logging, interface, and gateway configuration.

### 7. pfSense-Specific Implementation
URLs: `services_dhcp.php`, `system_update_settings.php`, `system_advanced_admin.php`, `interfaces_assign.php`, `interfaces.php`, `system.php`. IDs are pfSense DOM fields.

### 8. OPNsense Capability
PARTIAL/FULL by area. OPNsense has APIs for routing/gateways and services, but some admin/system fields may require GUI or API inspection.

### 9. Proposed OPNsense Implementation
SPLIT into bootstrap/admin, interface/gateway, DNS/system, logging.

### 10. Required Changes From pfSense
- Replace page navigation with OPNsense APIs where verified.
- Use gateway UUID/name lookup, not form IDs.
- Do not assume HTTP port behavior.
- Detect DHCP backend before touching DHCP settings.

### 11. Data Mapping
`WANInterfaceID/Name/IP/Subnet` -> normalized interface -> OPNsense interface assignment/config.  
`WANGatewayName/IP` -> normalized gateway -> OPNsense routing gateway object.  
`DNSServers` -> normalized DNS servers -> system DNS settings.

### 12. Identity / Object Matching
Interfaces by discovered device/logical name mapping. Gateways by stable OPNsense UUID after search by name/interface.

### 13. Idempotency
Existing matching settings no-op; missing gateways created; existing gateways updated only if safe. Never delete/recreate default route.

### 14. Validation
Check array lengths, IP/CIDR, gateway reachability, WebGUI URL, DNS list.

### 15. Apply / Reconfigure
Routing changes need routing reconfigure. Other system areas MUST VERIFY ON LIVE OPNSENSE.

### 16. Post-Apply Verification
WebGUI reachable, WAN/LAN up, default route intact, DNS resolution works.

### 17. Failure Handling
If a route/WebGUI change fails, stop before additional modules.

### 18. Security Review
WebGUI and SSH exposure must be explicit and least privilege.

### 19. Migration Decision
SPLIT.

### 20. Migration Risk
CRITICAL.

### 21. Manual OPNsense Verification Required
Verify API coverage for administration, logging, interface assignment, DNS settings.

### 22. Open Questions
Which OPNsense settings still require GUI fallback?

## Module 03 - Install Packages

### 1. Current pfSense Purpose
Installs configured pfSense packages.

### 2. Source Code
- Python file: `libs/a_03_installPackages.py`
- Calls `installPackage(PackageName)` for each `PackagesToInstall`.
- Helper implementation is in `a_00_includes_functions.py`.

### 3. Current Inputs
- `config.ini`: `PackagesToInstall`.
- Environment: pfSense package manager and internet access.

### 4. Current Outputs / Resulting State
Packages installed if not already present.

### 5. Current pfSense Workflow
Open installed packages page -> search package manager -> click Install -> confirm -> wait final output.

### 6. Platform-Independent Business Intent
Ensure required platform capabilities are installed.

### 7. pfSense-Specific Implementation
pfSense package pages and package names.

### 8. OPNsense Capability
FULL for plugins/packages, but names differ and support tiers matter.

### 9. Proposed OPNsense Implementation
API preferred via firmware/plugin mechanisms where verified; Selenium fallback only if package API does not expose required install action.

### 10. Required Changes From pfSense
Create capability-to-package map, not package-name reuse.

### 11. Data Mapping
`freeradius3` -> FreeRADIUS capability -> likely `os-freeradius` plugin.  
`cron` -> scheduling capability -> native Cron API or plugin requirement MUST VERIFY.  
`service_watchdog` -> watchdog capability -> Monit.  
`pfblockerng` -> filtering/blocking capability -> redesign.

### 12. Identity / Object Matching
Plugin by package name after capability mapping.

### 13. Idempotency
Installed plugin no-op. Missing plugin install. Unsupported plugin explicit error.

### 14. Validation
Verify plugin exists in CE repository and internet access.

### 15. Apply / Reconfigure
Package install may require GUI refresh/service start. MUST VERIFY ON LIVE OPNSENSE.

### 16. Post-Apply Verification
Plugin present and related API endpoints accessible.

### 17. Failure Handling
Package failure blocks dependent modules.

### 18. Security Review
Only install approved plugins from trusted repo.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Verify plugin names and availability in target OPNsense CE.

### 22. Open Questions
Which plugins are installed by default vs community packages?

## Module 04 - Groups and User Manager

### 1. Current pfSense Purpose
Creates groups, assigns privileges, creates users, and assigns group membership.

### 2. Source Code
- Python file: `libs/a_04_groupsAndUserManager.py`
- Functions: `waitForTableHeader`, `waitAfterPrivilegeSave`, `ensureGroupManagerList`, `ensureUserManagerList`, `getGroupId`, `getUserExists`, `selectAllOptions`, `deselectOptionByText`, `selectGroupForUser`.
- Workbook sheets: `usergroups_previliges`, `users`.

### 3. Current Inputs
- Excel/Google Sheet `usergroups_previliges`: serial, group name, privilege.
- Excel/Google Sheet `users`: serial, username, password, groups, full name.
- Environment: pfSense local user/group manager.

### 4. Current Outputs / Resulting State
Groups exist, privileges selected, users created and assigned.

### 5. Current pfSense Workflow
Fetch groups/privileges -> create missing group -> open group privileges -> select all then deselect listed values -> save -> fetch users -> create missing users -> assign groups.

### 6. Platform-Independent Business Intent
Provision administrative identity and authorization.

### 7. pfSense-Specific Implementation
Uses pfSense pages `system_groupmanager.php`, `system_groupmanager_addprivs.php`, `system_usermanager.php`; privilege labels are pfSense GUI text.

### 8. OPNsense Capability
FULL. OPNsense has local users, groups, privileges and auth API patterns documented through GUI API inspection.

### 9. Proposed OPNsense Implementation
API preferred.

### 10. Required Changes From pfSense
- Replace privilege label matching with OPNsense ACL privilege IDs.
- Do not log passwords.
- Update existing users/groups by identity, preserve unrelated privileges.

### 11. Data Mapping
`groupname` -> group name -> OPNsense group name.  
`prev_single` -> normalized privilege intent -> OPNsense ACL key.  
`username` -> username -> OPNsense user name.  
`password` -> secret -> user password payload.  
`groups` -> group membership -> OPNsense group UUID/member reference.

### 12. Identity / Object Matching
Group by name. User by username. Privileges by OPNsense ACL key, not display text.

### 13. Idempotency
Existing user/group no-op unless desired fields differ. Conflict if username exists with incompatible ownership or shell constraints.

### 14. Validation
Usernames, groups, privilege mapping, password presence, duplicate users.

### 15. Apply / Reconfigure
Likely save only; API endpoint behavior MUST VERIFY ON LIVE OPNSENSE.

### 16. Post-Apply Verification
Read back group/user and effective privileges.

### 17. Failure Handling
Missing privilege mapping should block, not silently skip.

### 18. Security Review
Passwords are sensitive. Current code prints passwords; target must redact.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
HIGH.

### 21. Manual OPNsense Verification Required
Verify ACL key mapping and API payloads.

### 22. Open Questions
Should privilege input sheet be normalized to roles instead of firewall-specific labels?

## Module 05 - Gateway Groups

### 1. Current pfSense Purpose
Creates or updates gateway groups with tier ordering and down-trigger policy.

### 2. Source Code
- Python file: `libs/a_05_createGatewayGroups.py`
- Functions: `getGatewayGroupEditUrl`, `validateGatewayGroupPage`, `configureGatewayGroup`.
- Config: `GatewayGroupNames`, `GatewayGroupSeqs`, `WANGatewayNames`.

### 3. Current Inputs
Gateway group names and tier sequences from `config.ini`; gateway names created/verified earlier.

### 4. Current Outputs / Resulting State
Gateway groups configured with tiers and trigger `down`.

### 5. Current pfSense Workflow
Open gateway group table -> find edit link by group name -> create/edit -> set each gateway tier -> set trigger -> save/apply.

### 6. Platform-Independent Business Intent
Create failover/load-balancing gateway groups for policy routing.

### 7. pfSense-Specific Implementation
Uses `system_gateway_groups.php`, `system_gateway_groups_edit.php`, gateway names as select IDs.

### 8. OPNsense Capability
PARTIAL/UNVERIFIED. OPNsense supports gateway concepts and routing APIs, but gateway group API endpoint must be verified.

### 9. Proposed OPNsense Implementation
API preferred if gateway group CRUD is verified; otherwise hybrid.

### 10. Required Changes From pfSense
Use structured gateway object lookup and OPNsense group model, not select IDs.

### 11. Data Mapping
`GatewayGroupName` -> group name -> OPNsense gateway group.  
`GatewayGroupSeq` -> per-gateway tier -> OPNsense member/tier value.

### 12. Identity / Object Matching
Gateway group by name/UUID. Gateways by UUID/name mapping.

### 13. Idempotency
No-op if group tiers and trigger match. Update if changed. Conflict on missing gateway.

### 14. Validation
Gateway count equals tier sequence length; gateway objects exist.

### 15. Apply / Reconfigure
Routing/gateway reconfigure likely required. MUST VERIFY ON LIVE OPNSENSE.

### 16. Post-Apply Verification
Read back group members, tiers, trigger.

### 17. Failure Handling
Missing gateway is blocking.

### 18. Security Review
Incorrect gateway groups can break routing.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
HIGH.

### 21. Manual OPNsense Verification Required
Verify gateway group API/model.

### 22. Open Questions
Does OPNsense expose gateway groups in `routing` API or another controller?

## Module 06 - Gateway Monitor IPs

### 1. Current pfSense Purpose
Configures monitor IP targets for existing gateways.

### 2. Source Code
- Python file: `libs/a_06_addGatewayMonitorIPs.py`
- Function: `getGatewayEditUrl`.
- Config: `WANGatewayNames`, `WANGatewayMonitorIPs`.

### 3. Current Inputs
Gateway names and monitor IPs from `config.ini`.

### 4. Current Outputs / Resulting State
Each gateway has configured monitor IP.

### 5. Current pfSense Workflow
Open gateway table -> find row by gateway name -> open edit link -> compare `monitor` field -> update/save/apply.

### 6. Platform-Independent Business Intent
Maintain gateway health-monitor target.

### 7. pfSense-Specific Implementation
Uses `system_gateways.php`, `system_gateways_edit.php`, ID `monitor`.

### 8. OPNsense Capability
LIKELY FULL via routing/gateway API, but exact monitor field must be verified.

### 9. Proposed OPNsense Implementation
API first: fetch gateways, diff monitor field, set gateway, reconfigure.

### 10. Required Changes From pfSense
Replace Selenium page edit with gateway UUID update.

### 11. Data Mapping
`WANGatewayName` -> gateway name -> OPNsense gateway UUID.  
`WANGatewayMonitorIP` -> monitor IP -> OPNsense gateway monitor field.

### 12. Identity / Object Matching
Gateway by UUID after name/interface lookup.

### 13. Idempotency
No-op if monitor target matches. Error if gateway missing. Update only changed monitor field.

### 14. Validation
IP address, list length, gateway existence.

### 15. Apply / Reconfigure
Routing settings `reconfigure` likely required.

### 16. Post-Apply Verification
Read back gateway monitor IP and gateway status.

### 17. Failure Handling
Do not continue to gateway groups/policy routing if monitor gateway lookup fails.

### 18. Security Review
Wrong monitor IP can mark a good gateway down.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Verify exact API field name for monitor IP.

### 22. Open Questions
API ENDPOINT FIELD NOT YET VERIFIED.

## Module 07 - DNS Resolver

### 1. Current pfSense Purpose
Configures Unbound DNS resolver settings only.

### 2. Source Code
- Python file: `libs/a_07_DNSResolver.py`
- Local function: `setCheckboxState`.
- Config: `WANInterfaceIDs`.

### 3. Current Inputs
WAN interface IDs from `config.ini`; hardcoded LAN/loopback and settings.

### 4. Current Outputs / Resulting State
Unbound active interfaces LAN/loopback, outgoing interfaces WANs+LAN, forwarding enabled, DHCP registration enabled, static DHCP registration enabled.

### 5. Current pfSense Workflow
Open `services_unbound.php` -> set multi-selects -> check `forwarding`, `regdhcp`, `regdhcpstatic` -> save -> apply.

### 6. Platform-Independent Business Intent
Configure local DNS resolver to serve LAN and register DHCP/static mappings.

### 7. pfSense-Specific Implementation
Uses pfSense Unbound page and field IDs.

### 8. OPNsense Capability
FULL for Unbound settings, but interface defaults differ and OPNsense docs warn manual interface selection can cause startup issues.

### 9. Proposed OPNsense Implementation
API first using Unbound settings API after field verification.

### 10. Required Changes From pfSense
Map only the five actual settings; do not expand scope.

### 11. Data Mapping
`WANInterfaceIDs` -> outbound interface choices -> OPNsense interface identifiers.  
Hardcoded `lan`, `lo0` -> normalized active interfaces -> OPNsense interface choices.  
`forwarding/regdhcp/regdhcpstatic` -> boolean settings.

### 12. Identity / Object Matching
Single Unbound settings object.

### 13. Idempotency
Read current settings, update only differing fields.

### 14. Validation
Interface names exist; forwarding/DHCP registration compatibility with chosen DHCP backend.

### 15. Apply / Reconfigure
Unbound reconfigure/restart likely required. MUST VERIFY ON LIVE OPNSENSE.

### 16. Post-Apply Verification
Settings read back; DNS queries resolve.

### 17. Failure Handling
If Unbound fails to restart, rollback to previous settings.

### 18. Security Review
Resolver exposure should not include unintended WAN listeners.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Verify fields and whether DHCP registration is supported with selected DHCP backend.

### 22. Open Questions
Does OPNsense target use Kea, Dnsmasq, or ISC compatibility for registration?

## Module 08 - DNS Host Overrides

### 1. Current pfSense Purpose
Creates Unbound DNS host overrides from workbook.

### 2. Source Code
- Python file: `libs/a_08_DNSOverrides.py`
- Function: `getExistingDnsOverrides`.
- Workbook: `dns_overrides`.

### 3. Current Inputs
Sheet columns: serial, FQDN, IP address, unused fourth column.

### 4. Current Outputs / Resulting State
Host override entries added to Unbound.

### 5. Current pfSense Workflow
Optional destructive reset -> fetch workbook -> split FQDN into host/domain -> body-text duplicate detection -> open host edit page -> save -> apply.

### 6. Platform-Independent Business Intent
Maintain DNS host override records.

### 7. pfSense-Specific Implementation
Uses `services_unbound.php`, `services_unbound_host_edit.php`, table trash icons, body text matching.

### 8. OPNsense Capability
FULL with Unbound host override/domain override APIs, endpoint fields MUST VERIFY.

### 9. Proposed OPNsense Implementation
API first.

### 10. Required Changes From pfSense
Use identity `hostname + domain`. Detect collision: same identity different IP must update or fail by policy; no blind overwrite.

### 11. Data Mapping
FQDN -> `hostname`, `domain` -> OPNsense host override fields.  
IP -> address -> OPNsense address field.  
Description -> if present -> description.

### 12. Identity / Object Matching
`hostname + domain`.

### 13. Idempotency
No-op if same IP. Update if same identity changed IP and policy allows. Error for duplicate identity rows.

### 14. Validation
Valid FQDN, IP, duplicate hostname/domain, conflicting IP.

### 15. Apply / Reconfigure
Unbound reconfigure required.

### 16. Post-Apply Verification
Read back object and resolve hostname.

### 17. Failure Handling
API failure blocks DNS override phase but should preserve existing DNS.

### 18. Security Review
DNS overrides can redirect traffic; require change log.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Verify exact Unbound override endpoint and payload.

### 22. Open Questions
Does target use Unbound host overrides or Dnsmasq host entries?

## Module 09 - DHCP Server

### 1. Current pfSense Purpose
Sets DHCP default and maximum lease times only.

### 2. Source Code
- Python file: `libs/a_09_dhcpServer.py`
- No functions.
- Hardcoded values `31536000` and `31536001`.

### 3. Current Inputs
No workbook input; no config input except LAN URL and login.

### 4. Current Outputs / Resulting State
LAN DHCP lease times changed.

### 5. Current pfSense Workflow
Open `services_dhcp.php` -> fill `deftime` and `maxtime` -> save -> apply.

### 6. Platform-Independent Business Intent
Set DHCP lease policy.

### 7. pfSense-Specific Implementation
Assumes pfSense ISC DHCP GUI and LAN scope.

### 8. OPNsense Capability
DIFFERENT MODEL. OPNsense may use Kea, Dnsmasq, or legacy DHCP. Backend detection is required.

### 9. Proposed OPNsense Implementation
API first after backend detection.

### 10. Required Changes From pfSense
Do not call it a full DHCP scope module. Configure only lease-related fields unless design expands intentionally.

### 11. Data Mapping
Hardcoded lease times -> normalized DHCP lease policy -> backend-specific field.

### 12. Identity / Object Matching
DHCP backend + interface/scope.

### 13. Idempotency
No-op if lease times match. Update only target scope.

### 14. Validation
Backend available, scope exists, lease time ordering valid.

### 15. Apply / Reconfigure
Backend-specific reconfigure/restart.

### 16. Post-Apply Verification
Read back lease values; service running.

### 17. Failure Handling
If backend unknown, stop with explicit backend error.

### 18. Security Review
Wrong DHCP service can break client addressing.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Determine active DHCP backend on target.

### 22. Open Questions
Which backend is standard in this OPNsense deployment?

## Module 10 - DHCP Static Mappings

### 1. Current pfSense Purpose
Creates LAN DHCP static mappings.

### 2. Source Code
- Python file: `libs/a_10_dhcpMappings.py`
- Functions: `getExistingStaticMappings`, `applyDhcpChangesIfNeeded`.
- Workbook: `DHCPs`.

### 3. Current Inputs
Sheet columns: serial, MAC, client ID, IP, hostname, description.

### 4. Current Outputs / Resulting State
Static DHCP reservations on LAN.

### 5. Current pfSense Workflow
Optional destructive reset -> fetch workbook -> body-text duplicate detection by MAC or IP -> add mapping page -> save -> apply.

### 6. Platform-Independent Business Intent
Reserve stable client addresses.

### 7. pfSense-Specific Implementation
Uses ISC DHCP page `services_dhcp.php` and `services_dhcp_edit.php?if=lan`.

### 8. OPNsense Capability
FULL/PARTIAL depending on backend. Kea and Dnsmasq object models differ.

### 9. Proposed OPNsense Implementation
API first with backend adapter.

### 10. Required Changes From pfSense
Use MAC as primary identity; validate IP and MAC conflicts; do not page-text search.

### 11. Data Mapping
MAC -> normalized MAC -> backend reservation MAC.  
CID -> client identifier -> backend-specific client-id if supported.  
IP -> reservation address.  
Hostname -> hostname.  
Description -> description/comment.

### 12. Identity / Object Matching
MAC address within interface/scope. IP conflict validation across same scope.

### 13. Idempotency
Same MAC/same values no-op. Same MAC different IP update only if policy allows. Same IP different MAC is conflict.

### 14. Validation
MAC syntax, IP in subnet, IP outside dynamic pool if required, duplicate rows.

### 15. Apply / Reconfigure
Backend-specific reconfigure.

### 16. Post-Apply Verification
Read reservation; optional DHCP lease test.

### 17. Failure Handling
Conflict blocks before any write.

### 18. Security Review
Reservations can impersonate critical hosts if MAC/IP wrong.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Verify backend reservation API.

### 22. Open Questions
Should reservation IPs be allowed inside dynamic pool for target backend?

## Module 11 - FreeRADIUS Base Configuration

### 1. Current pfSense Purpose
Configures FreeRADIUS base settings, auth/acct listeners, and captive portal RADIUS client.

### 2. Source Code
- Python file: `libs/a_11_freeRadius.py`
- Function: `setCheckboxState`.
- Config: `LANInterfaceIP`, `LANInterfacePort`, `CaptivePortalPassword`.

### 3. Current Inputs
Config values and installed `freeradius3` package.

### 4. Current Outputs / Resulting State
Auth flags enabled, MAC auth enabled, listeners on `*:1812` and `*:1813`, client `captive_portal` with shared secret.

### 5. Current pfSense Workflow
Open package XML edit pages -> fill settings/listener/client forms -> submit.

### 6. Platform-Independent Business Intent
Enable RADIUS service for captive portal authentication/accounting.

### 7. pfSense-Specific Implementation
Package XML URLs `freeradiussettings.xml`, `freeradiusinterfaces.xml`, `freeradiusclients.xml`.

### 8. OPNsense Capability
FULL/LIKELY via `os-freeradius`, but exact listener/base payloads must be verified.

### 9. Proposed OPNsense Implementation
API preferred; split service settings, listeners, clients.

### 10. Required Changes From pfSense
Replace fixed package XML IDs with API object lookup and diff.

### 11. Data Mapping
`LANInterfaceIP` -> NAS/client address.  
`CaptivePortalPassword` -> shared secret.  
Ports 1812/1813 -> listener definitions.

### 12. Identity / Object Matching
Client by shortname or IP. Listener by IP + port + type.

### 13. Idempotency
No-op if same listener/client exists. Update changed client secret only by explicit policy.

### 14. Validation
Secret present, IP valid, port uniqueness.

### 15. Apply / Reconfigure
FreeRADIUS service reconfigure/restart required.

### 16. Post-Apply Verification
API read back plus service running.

### 17. Failure Handling
If service restart fails, do not continue to MAC/user portal auth.

### 18. Security Review
Shared secret sensitive. Redact logs.

### 19. Migration Decision
SPLIT.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Verify FreeRADIUS API payloads.

### 22. Open Questions
Does OPNsense FreeRADIUS expose equivalent MAC-auth setting?

## Module 12 - FreeRADIUS Authorized MACs

### 1. Current pfSense Purpose
Creates FreeRADIUS authorized MAC records and related limits.

### 2. Source Code
- Python file: `libs/a_12_freeRadiusMAC.py`
- Functions: `getExistingFreeRadiusMacs`, `applyFreeRadiusMacChangesIfNeeded`.
- Workbook: `freeradius_MACs`.

### 3. Current Inputs
MAC, description, session timeout, login time, amount of time, traffic amount, max bandwidth up/down.

### 4. Current Outputs / Resulting State
FreeRADIUS authorized MAC entries.

### 5. Current pfSense Workflow
Optional delete loop -> fetch body text -> add records via package XML form -> apply.

### 6. Platform-Independent Business Intent
Allow MAC-based RADIUS authentication with usage policies.

### 7. pfSense-Specific Implementation
Uses `freeradiusauthorizedmacs.xml` package pages.

### 8. OPNsense Capability
PARTIAL/LIKELY. FreeRADIUS plugin exists; exact authorized-MAC object model must be verified.

### 9. Proposed OPNsense Implementation
API preferred if object exists; otherwise redesign as FreeRADIUS user/check/reply attributes.

### 10. Required Changes From pfSense
Normalize MACs, structured duplicate detection, update changed attributes.

### 11. Data Mapping
MAC -> normalized MAC identity.  
Limits -> FreeRADIUS attributes if supported.  
Description -> comment.

### 12. Identity / Object Matching
MAC address, possibly with realm/NAS if OPNsense model requires it.

### 13. Idempotency
Same MAC same attributes no-op. Same MAC different attributes update/review. Duplicate rows error.

### 14. Validation
MAC format, numeric limits, nonnegative bandwidth/time.

### 15. Apply / Reconfigure
FreeRADIUS reload/reconfigure required.

### 16. Post-Apply Verification
Read back entry; optional `radtest` if available.

### 17. Failure Handling
Reject invalid MAC before writes.

### 18. Security Review
MAC auth is weak security and should be documented as convenience/access-control, not strong identity.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Verify whether MAC auth entries are first-class API objects.

### 22. Open Questions
Is scope/NAS part of identity?

## Module 13 - FreeRADIUS Users

### 1. Current pfSense Purpose
Creates FreeRADIUS users and policy limits.

### 2. Source Code
- Python file: `libs/a_13_freeRadiusUsers.py`
- Functions: `getExistingFreeRadiusUsers`, `applyFreeRadiusUserChangesIfNeeded`.
- Workbook: `freeradius_users`.

### 3. Current Inputs
Username, password, simultaneous connection value, description, session timeout, login time, amount of time, traffic amount, max bandwidth up/down.

### 4. Current Outputs / Resulting State
FreeRADIUS users.

### 5. Current pfSense Workflow
Optional delete loop -> page text duplicate detection -> add user via package XML form -> apply.

### 6. Platform-Independent Business Intent
Provision RADIUS users with access limits.

### 7. pfSense-Specific Implementation
Uses `freeradius.xml` package pages and pfSense field IDs.

### 8. OPNsense Capability
FULL/LIKELY through FreeRADIUS plugin; exact attributes must be verified.

### 9. Proposed OPNsense Implementation
API preferred.

### 10. Required Changes From pfSense
Remove plaintext password logging. Handle password updates carefully. Use structured identity.

### 11. Data Mapping
Username -> user identity.  
Password -> secret.  
Policy limits -> FreeRADIUS attributes if supported.  
Simultaneous connection -> currently unused; decide whether to map or drop with notice.

### 12. Identity / Object Matching
Username.

### 13. Idempotency
Existing username same attributes no-op. Changed non-secret attributes update. Password update explicit.

### 14. Validation
Username, password presence, numeric limits, duplicate rows.

### 15. Apply / Reconfigure
FreeRADIUS reload/reconfigure required.

### 16. Post-Apply Verification
Read back user without exposing password; optional auth test.

### 17. Failure Handling
One bad user should be reported; batch behavior should be configured.

### 18. Security Review
Current code prints password. Target must redact secrets everywhere.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
HIGH.

### 21. Manual OPNsense Verification Required
Verify user API and password handling.

### 22. Open Questions
Which policy attributes are supported by OPNsense plugin?

## Module 14 - Service Watchdog

### 1. Current pfSense Purpose
Adds services to service watchdog and enables notification checkboxes.

### 2. Source Code
- Python file: `libs/a_14_watchdog.py`
- Functions: `getExistingWatchdogServices`.
- Workbook: `watchdogservices`.

### 3. Current Inputs
Sheet columns: serial, service name.

### 4. Current Outputs / Resulting State
Watchdog service entries and notify options.

### 5. Current pfSense Workflow
Open watchdog page -> skip if service name found -> add missing service from dropdown -> save -> enable all notify checkboxes.

### 6. Platform-Independent Business Intent
Monitor critical services and restart/notify when down.

### 7. pfSense-Specific Implementation
Depends on pfSense `service_watchdog` package and pages `services_servicewatchdog.php`.

### 8. OPNsense Capability
DIFFERENT MODEL. OPNsense has Monit API for service monitoring and service-control APIs.

### 9. Proposed OPNsense Implementation
REPLACE with Monit policy configuration.

### 10. Required Changes From pfSense
Separate service control from watchdog policy. Map service names to Monit tests/services.

### 11. Data Mapping
Workbook service name -> normalized monitored service -> Monit service/test/alert objects.

### 12. Identity / Object Matching
Monit object by service/test name and monitored service identifier.

### 13. Idempotency
No-op if Monit objects match; update only changed policy.

### 14. Validation
Service exists, Monit enabled, alert settings configured.

### 15. Apply / Reconfigure
Monit reconfigure/restart.

### 16. Post-Apply Verification
Monit status and service status.

### 17. Failure Handling
Unsupported service should be explicit skip or failure by policy.

### 18. Security Review
Restart policies can impact availability.

### 19. Migration Decision
REPLACE.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Verify Monit API object model and service IDs.

### 22. Open Questions
Which pfSense watchdog services map cleanly to OPNsense service names?

## Module 15 - Dynamic DNS

### 1. Current pfSense Purpose
Creates/configures one FreeDNS dynamic DNS entry.

### 2. Source Code
- Python file: `libs/a_15_DynDNS.py`
- No workbook usage.
- Config: `dynamicDNSHost`, `dynamicDNSEmail`, `dynamicDNSKey`.

### 3. Current Inputs
Hostname, account email, key/password-like credential.

### 4. Current Outputs / Resulting State
Dynamic DNS entry on WAN with verbose logging.

### 5. Current pfSense Workflow
Open `services_dyndns_edit.php` -> select provider `freedns` and interface `wan` -> fill host/user/key -> save.

### 6. Platform-Independent Business Intent
Maintain a public hostname that follows WAN address changes.

### 7. pfSense-Specific Implementation
Provider value `freedns`, field IDs `type`, `interface`, `host`, `username`, `passwordfld`.

### 8. OPNsense Capability
PARTIAL/FULL through `os-ddclient`; provider schema may differ.

### 9. Proposed OPNsense Implementation
API preferred using DDNS/ddclient plugin.

### 10. Required Changes From pfSense
Provider mapping layer; secret handling; update existing entry by identity.

### 11. Data Mapping
Host -> hostname/FQDN.  
Email -> provider username/account.  
Key/password -> provider secret.  
Interface -> normalized WAN interface.

### 12. Identity / Object Matching
Provider + hostname + interface.

### 13. Idempotency
Existing matching account no-op; changed values update; credential update redacted.

### 14. Validation
Provider supported, hostname valid, secret present, interface exists.

### 15. Apply / Reconfigure
ddclient reconfigure/restart.

### 16. Post-Apply Verification
Status/update result from plugin if available.

### 17. Failure Handling
Provider unsupported blocks module.

### 18. Security Review
Credentials must not be printed or stored in logs.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Verify provider schema for FreeDNS.

### 22. Open Questions
Does target still require FreeDNS or a new provider?

## Module 16 - Wake-on-LAN

### 1. Current pfSense Purpose
Stores Wake-on-LAN target definitions.

### 2. Source Code
- Python file: `libs/a_16_WOL.py`
- Function: `getExistingWOLs`.
- Workbook: `WOLs`.

### 3. Current Inputs
Serial, interface, MAC, description.

### 4. Current Outputs / Resulting State
Saved WOL entries. It does not send wake packets.

### 5. Current pfSense Workflow
Open WOL list -> skip if MAC exists -> open edit page -> select interface, fill MAC/description -> save -> apply.

### 6. Platform-Independent Business Intent
Maintain target inventory for Wake-on-LAN operations.

### 7. pfSense-Specific Implementation
Uses `services_wol.php` and `services_wol_edit.php`.

### 8. OPNsense Capability
FULL through WOL plugin API if installed.

### 9. Proposed OPNsense Implementation
API preferred.

### 10. Required Changes From pfSense
Separate stored target management from packet sending.

### 11. Data Mapping
Interface -> normalized interface -> OPNsense interface.  
MAC -> normalized MAC.  
Description -> description.

### 12. Identity / Object Matching
MAC plus interface if OPNsense allows duplicate MAC across interfaces.

### 13. Idempotency
No-op if target exists; update description/interface by policy.

### 14. Validation
MAC syntax, interface exists.

### 15. Apply / Reconfigure
Usually save only; MUST VERIFY ON LIVE OPNSENSE.

### 16. Post-Apply Verification
Read back WOL target list.

### 17. Failure Handling
Invalid MAC blocks row.

### 18. Security Review
Wake packet capability should require least privilege.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
LOW.

### 21. Manual OPNsense Verification Required
Verify WOL plugin installed/API enabled.

### 22. Open Questions
Should OPNsense migration also implement wake dispatch, or only stored targets as current code does?

## Module 17 - pfBlockerNG

### 1. Current pfSense Purpose
Enables pfBlockerNG/DNSBL, runs update/reload, downloads a custom DNSBL script, and schedules cron jobs for category blocking.

### 2. Source Code
- Python file: `libs/a_17_pfBlocker.py`
- Function: `setCheckboxState`.
- Helpers: `ensureOnPage`, `add_cron`.
- Hardcoded external URL/IP and commands.

### 3. Current Inputs
Config: LAN/WAN interfaces. Hardcoded: `192.168.1.247`, `Social_Block`, base64 domain string, cron schedules.

### 4. Current Outputs / Resulting State
pfBlockerNG enabled, DNSBL/TLD enabled, category action adjusted if available, force update/reload run, custom script installed, cron jobs added.

### 5. Current pfSense Workflow
Open pfBlockerNG general -> set interfaces -> DNSBL page -> category page -> update page -> reload page -> diag command downloads script -> cron schedule.

### 6. Platform-Independent Business Intent
DNS/IP filtering and time-based category blocking.

### 7. pfSense-Specific Implementation
pfBlockerNG pages, DNSBL category form, diag shell command, custom PHP script, pfSense cron package.

### 8. OPNsense Capability
PARTIAL/DIFFERENT MODEL. No direct pfBlockerNG equivalent is assumed. Native aliases, Unbound/Dnsmasq blocking, CrowdSec or other plugins may satisfy pieces only after verification.

### 9. Proposed OPNsense Implementation
REDESIGN/SPLIT into feed management, DNS blocking, schedule/toggle logic.

### 10. Required Changes From pfSense
Do not port pfBlockerNG screens. Define business rules and map to native/plugin capabilities.

### 11. Data Mapping
Currently mostly hardcoded; target requires config-driven feed/category/rule definitions.

### 12. Identity / Object Matching
Depends on redesigned object: alias name, feed URL, DNS blocklist name, schedule name.

### 13. Idempotency
Current is RED. Target must diff feeds, aliases, schedules, and not redownload unverified scripts.

### 14. Validation
Feed URLs, schedule syntax, category names, plugin availability.

### 15. Apply / Reconfigure
Depends on selected mechanism; MUST VERIFY ON LIVE OPNSENSE.

### 16. Post-Apply Verification
Blocklist active, update job status, DNS query test.

### 17. Failure Handling
Feed failure should not corrupt firewall/DNS state.

### 18. Security Review
Current external script download and shell execution is high-risk.

### 19. Migration Decision
REDESIGN/SPLIT.

### 20. Migration Risk
HIGH.

### 21. Manual OPNsense Verification Required
Verify exact replacement capability and plugin availability.

### 22. Open Questions
What is the actual business requirement behind `chngDNSBL.php`?

## Module 18 - Traffic Limiters

### 1. Current pfSense Purpose
Creates upload/download limiters, queues, and floating match rules per WAN.

### 2. Source Code
- Python file: `libs/a_18_limiters.py`
- Functions: `getExistingLimiters`, `getExistingFloatingRules`.
- Config: WAN names, upload/download speeds, gateways.

### 3. Current Inputs
WAN interfaces, speeds, gateway names.

### 4. Current Outputs / Resulting State
Limiter pipes/queues and floating LAN rules with gateway and pipe references.

### 5. Current pfSense Workflow
Create pipes -> create queues -> apply -> create floating rules -> apply.

### 6. Platform-Independent Business Intent
Apply per-gateway bandwidth policy and traffic shaping.

### 7. pfSense-Specific Implementation
Uses pfSense limiter pages and firewall floating rules with `dnpipe`/`pdnpipe`.

### 8. OPNsense Capability
FULL but different model. OPNsense traffic shaping has pipes, queues, and rules with API support.

### 9. Proposed OPNsense Implementation
API only preferred.

### 10. Required Changes From pfSense
Use OPNsense TrafficShaper API UUIDs and object relationships; do not rely on name-in-page matching.

### 11. Data Mapping
Upload/download speed -> pipe bandwidth.  
WAN name -> object name suffix.  
Queue mask -> OPNsense queue/rule fields.  
Gateway -> firewall/routing reference if needed.

### 12. Identity / Object Matching
Pipe by deterministic name. Queue by name + parent pipe. Rule by deterministic description/fingerprint.

### 13. Idempotency
No-op if matching; update changed bandwidth; preserve unrelated shaper objects.

### 14. Validation
Speed units, interface/gateway existence, duplicate object names.

### 15. Apply / Reconfigure
Traffic shaper reconfigure and firewall reload where rules are involved.

### 16. Post-Apply Verification
Read pipe/queue/rule state and test traffic path if possible.

### 17. Failure Handling
If queue creation fails, do not create referencing rules.

### 18. Security Review
Bad shaping can disrupt production traffic.

### 19. Migration Decision
REPLACE.

### 20. Migration Risk
HIGH.

### 21. Manual OPNsense Verification Required
Verify API payload relationships and UUID references.

### 22. Open Questions
Should shaping be implemented through shaper rules or firewall rule shaping fields?

## Module 19 - Firewall Aliases, Rules and NAT

### 1. Current pfSense Purpose
Creates firewall aliases, firewall rules, and NAT port forwards from workbook data.

### 2. Source Code
- Python file: `libs/a_19_fwAliasesRulesNAT.py`
- Functions: `selectByTextOrValue`, `selectInterface`, `getExistingAliases`, `_visible_page_text`, `_contains_all`, `firewallRuleExists`, `natRuleExists`.
- Workbook: `aliases`, `fw_rules`, `NATs`.

### 3. Current Inputs
Aliases, firewall rules, NAT rules from workbook; config interface/gateway/shaper names.

### 4. Current Outputs / Resulting State
Aliases, rules, NAT port forwards.

### 5. Current pfSense Workflow
Optional destructive reset -> create aliases -> apply -> create firewall rules -> apply -> create NAT rules -> apply.

### 6. Platform-Independent Business Intent
Provision firewall policy objects.

### 7. pfSense-Specific Implementation
pfSense pages, field IDs, body-text duplicate detection, table column assumptions, optional delete-all.

### 8. OPNsense Capability
FULL through firewall and alias APIs, but rule ordering/UUID references must be handled.

### 9. Proposed OPNsense Implementation
API only with desired-state diff engine.

### 10. Required Changes From pfSense
No delete-all/recreate. Use stable object identities, UUID references, ordered rule diff, conflict detection.

### 11. Data Mapping
Alias type/name/address -> normalized alias -> OPNsense alias.  
Rule fields -> normalized policy rule -> OPNsense filter rule.  
NAT fields -> normalized port forward -> OPNsense NAT rule.

### 12. Identity / Object Matching
Aliases by name. Rules by deterministic description/fingerprint plus managed tag. NAT by interface/protocol/destination/redirect/description fingerprint.

### 13. Idempotency
No-op on match; update changed managed objects; conflict with unmanaged object requires review.

### 14. Validation
Alias refs, ports, protocols, interfaces, gateways, shaper refs, NAT target IPs, rule order.

### 15. Apply / Reconfigure
Firewall reload/apply required.

### 16. Post-Apply Verification
Read back aliases/rules/NAT; firewall reload success; WebGUI/WAN/LAN reachable.

### 17. Failure Handling
Transaction plan first. Apply aliases before dependent rules. Rollback strategy required for critical changes.

### 18. Security Review
CRITICAL. Wrong rule/NAT can expose or block networks.

### 19. Migration Decision
REPLACE.

### 20. Migration Risk
CRITICAL.

### 21. Manual OPNsense Verification Required
Verify rule ordering API and NAT model.

### 22. Open Questions
How will managed vs manual firewall objects be tagged?

## Module 20 - Captive Portal Zone

### 1. Current pfSense Purpose
Creates captive portal zone.

### 2. Source Code
- Python file: `libs/a_20_captivePortalZone.py`
- Config: `CaptivePortalZoneName`.

### 3. Current Inputs
Zone name from config.

### 4. Current Outputs / Resulting State
Captive portal zone exists.

### 5. Current pfSense Workflow
Open zone edit page -> fill zone and description -> submit -> treat already-exists text as idempotent.

### 6. Platform-Independent Business Intent
Define a captive portal policy domain/zone.

### 7. pfSense-Specific Implementation
Uses `services_captiveportal_zones_edit.php`.

### 8. OPNsense Capability
FULL via Captive Portal settings API.

### 9. Proposed OPNsense Implementation
API only preferred.

### 10. Required Changes From pfSense
Use zone search by name and UUID; update safe fields.

### 11. Data Mapping
Zone name -> zone name. Description -> zone description.

### 12. Identity / Object Matching
Zone name -> UUID.

### 13. Idempotency
Existing same zone no-op; changed description update; duplicate names error.

### 14. Validation
Zone name format and uniqueness.

### 15. Apply / Reconfigure
Captive portal service reconfigure may be required.

### 16. Post-Apply Verification
Search zone and get zone by UUID.

### 17. Failure Handling
Missing/duplicate zone blocks Modules 21-23.

### 18. Security Review
Zone name itself low risk; later auth/firewall high risk.

### 19. Migration Decision
MODIFY.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Verify zone API payload.

### 22. Open Questions
Does OPNsense require interface assignment at zone creation or later?

## Module 21 - Captive Portal MAC Pass-Through

### 1. Current pfSense Purpose
Adds MAC pass-through entries for captive portal zone.

### 2. Source Code
- Python file: `libs/a_21_captivePortalMAC.py`
- Functions: `getExistingCaptivePortalMacs`, `normalizeMac`, `applyCaptivePortalMacChangesIfNeeded`.
- Workbook: `captiveportal_MACs`.

### 3. Current Inputs
MAC and description.

### 4. Current Outputs / Resulting State
MAC bypass entries in captive portal zone.

### 5. Current pfSense Workflow
Optional destructive reset -> fetch body text -> add MAC if not present -> apply.

### 6. Platform-Independent Business Intent
Allow specific devices through captive portal without normal login.

### 7. pfSense-Specific Implementation
Uses `services_captiveportal_mac.php` and edit pages.

### 8. OPNsense Capability
UNVERIFIED - MUST VERIFY ON LIVE OPNSENSE. Captive portal API docs expose zones, sessions, templates, vouchers, but separate MAC pass-through CRUD is not confirmed here.

### 9. Proposed OPNsense Implementation
Hybrid/API if object model exists; otherwise redesigned policy alternative.

### 10. Required Changes From pfSense
Verify OPNsense capability. Use zone UUID + normalized MAC identity.

### 11. Data Mapping
MAC -> normalized MAC. Description -> comment if supported.

### 12. Identity / Object Matching
Zone UUID + MAC.

### 13. Idempotency
No-op if same MAC in same zone. Duplicate MAC with different description update/review.

### 14. Validation
MAC format, zone exists, duplicate rows.

### 15. Apply / Reconfigure
Captive portal reconfigure likely.

### 16. Post-Apply Verification
Read back entry or verify policy behavior.

### 17. Failure Handling
If no equivalent exists, block Module 21 and redesign; do not silently skip.

### 18. Security Review
MAC bypass weakens portal controls.

### 19. Migration Decision
REDESIGN.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Find MAC pass-through model/API/GUI behavior.

### 22. Open Questions
Does OPNsense support MAC pass-through per zone?

## Module 22 - Captive Portal IP Pass-Through

### 1. Current pfSense Purpose
Adds IP pass-through entries for captive portal zone.

### 2. Source Code
- Python file: `libs/a_22_captivePortalIP.py`
- Functions: `getExistingCaptivePortalIPs`, `applyCaptivePortalIPChangesIfNeeded`.
- Workbook: `captiveportal_ipaddrs`.

### 3. Current Inputs
IP address and description.

### 4. Current Outputs / Resulting State
IP bypass entries in captive portal zone.

### 5. Current pfSense Workflow
Optional destructive reset -> body-text duplicate detection -> add IP -> apply.

### 6. Platform-Independent Business Intent
Allow specific IP addresses through captive portal.

### 7. pfSense-Specific Implementation
Uses `services_captiveportal_ip.php` and edit pages.

### 8. OPNsense Capability
UNVERIFIED - MUST VERIFY ON LIVE OPNSENSE.

### 9. Proposed OPNsense Implementation
Hybrid/API if supported; otherwise replace with firewall/portal policy design.

### 10. Required Changes From pfSense
Use zone UUID + IP/CIDR identity and conflict validation.

### 11. Data Mapping
IP -> normalized host/CIDR. Description -> comment.

### 12. Identity / Object Matching
Zone UUID + IP/CIDR.

### 13. Idempotency
No-op if same IP in zone. Same IP in multiple zones must be policy-reviewed.

### 14. Validation
IP/CIDR syntax, subnet relation, duplicates.

### 15. Apply / Reconfigure
Captive portal reconfigure likely.

### 16. Post-Apply Verification
Read back entry or traffic test.

### 17. Failure Handling
Do not create firewall bypass as an unverified replacement.

### 18. Security Review
IP bypass can expose unmanaged hosts.

### 19. Migration Decision
REDESIGN.

### 20. Migration Risk
MEDIUM.

### 21. Manual OPNsense Verification Required
Verify IP pass-through capability.

### 22. Open Questions
Are CIDRs supported or only host IPs?

## Module 23 - Captive Portal Settings and Vouchers

### 1. Current pfSense Purpose
Enables captive portal zone, configures RADIUS MAC auth/accounting, enables vouchers, creates voucher roll, and adds maintenance cron.

### 2. Source Code
- Python file: `libs/a_23_captivePortalSettings.py`
- Functions: `setCheckboxState`, `selectRadioByValue`, `setSelectValue`.
- Config: `CaptivePortalZoneName`, `CaptivePortalPassword`.

### 3. Current Inputs
Zone name, RADIUS secret, hardcoded interface `lan`, voucher roll values, cron command.

### 4. Current Outputs / Resulting State
Portal enabled on LAN, auth method `radmac`, accounting enabled, MAC format `ietf`, vouchers enabled with generated keys and roll, cron removes RADIUS daily counters.

### 5. Current pfSense Workflow
Open zone settings -> set fields -> save -> voucher page -> generate keys if missing -> save -> create voucher roll if missing -> add cron.

### 6. Platform-Independent Business Intent
Configure captive portal authentication, accounting, voucher access, and maintenance.

### 7. pfSense-Specific Implementation
pfSense captive portal pages and RADIUS MAC auth fields; cron command path `/var/log/radacct/datacounter/daily`.

### 8. OPNsense Capability
PARTIAL/DIFFERENT MODEL. OPNsense has Captive Portal API for zones/templates/vouchers/sessions/service, but exact RADIUS MAC auth parity and maintenance paths must be verified.

### 9. Proposed OPNsense Implementation
SPLIT into zone settings, auth/RADIUS, vouchers, templates, maintenance cron.

### 10. Required Changes From pfSense
Use Captive Portal API, zone UUIDs, voucher API, Cron API. Do not copy pfSense radacct paths blindly.

### 11. Data Mapping
Zone name -> zone UUID.  
Interface `lan` -> normalized interface -> OPNsense interface.  
Secret -> RADIUS secret if supported.  
Voucher roll -> voucher provider/group payload.

### 12. Identity / Object Matching
Zone by UUID. Voucher group by provider + group/description. Cron by command fingerprint.

### 13. Idempotency
No-op if settings and voucher group match. Generate keys only when absent. Do not duplicate cron.

### 14. Validation
Zone exists, RADIUS service configured, interface exists, voucher values valid.

### 15. Apply / Reconfigure
Captive portal service reconfigure/restart; cron apply.

### 16. Post-Apply Verification
Zone settings read back, service running, voucher group present, auth test if possible.

### 17. Failure Handling
If RADIUS auth unsupported, stop with design blocker.

### 18. Security Review
RADIUS secret sensitive. Captive portal bypass/auth can impact access control.

### 19. Migration Decision
SPLIT.

### 20. Migration Risk
HIGH.

### 21. Manual OPNsense Verification Required
Verify RADIUS MAC auth support and voucher API payloads.

### 22. Open Questions
Does OPNsense captive portal support the same unattended FreeRADIUS MAC auth workflow?

## Module 24 - Dashboard Settings

### 1. Current pfSense Purpose
Verifies dashboard reachability and optionally detects widget storage.

### 2. Source Code
- Python file: `libs/a_24_dashboardSettings.py`
- No functions.

### 3. Current Inputs
LAN URL only.

### 4. Current Outputs / Resulting State
No meaningful configuration change.

### 5. Current pfSense Workflow
Open dashboard root and print whether `btnstore` exists.

### 6. Platform-Independent Business Intent
Final WebGUI health check.

### 7. pfSense-Specific Implementation
Looks for pfSense widget storage button.

### 8. OPNsense Capability
DIFFERENT MODEL. OPNsense has dashboard concepts but current module is not real configuration.

### 9. Proposed OPNsense Implementation
Convert to final health check.

### 10. Required Changes From pfSense
Replace widget-specific check with OPNsense WebGUI/API health checks.

### 11. Data Mapping
None.

### 12. Identity / Object Matching
None.

### 13. Idempotency
Always no-op.

### 14. Validation
WebGUI reachable, API reachable, services healthy.

### 15. Apply / Reconfigure
None.

### 16. Post-Apply Verification
Dashboard/API responds.

### 17. Failure Handling
If unreachable, report final validation failure.

### 18. Security Review
No secrets.

### 19. Migration Decision
REPLACE.

### 20. Migration Risk
LOW.

### 21. Manual OPNsense Verification Required
Define final acceptance checks.

### 22. Open Questions
Should this remain Module 24 or become post-run validation outside modules?

## Module 25 - Power Restore Automation

### 1. Current pfSense Purpose
Installs and schedules custom power-restore maintenance scripts on pfSense using shell commands through the WebGUI.

### 2. Source Code
- Python file: `libs/a_25_installPowerRestore.py`
- Function: `runDiagCommand`.
- Config: `INIFilename`, `ShellScriptName`, `HomeDirectory`, `LogsDirectory`, `EmailDirectory`.

### 3. Current Inputs
Power-restore file names/paths from config; hardcoded external forum download URLs.

### 4. Current Outputs / Resulting State
Directories created, files downloaded, rc.d launcher modified, permissions set, placeholders replaced, cron job added.

### 5. Current pfSense Workflow
Open `diag_command.php` repeatedly -> execute shell commands -> add cron.

### 6. Platform-Independent Business Intent
Install operational recovery automation for power events.

### 7. pfSense-Specific Implementation
pfSense diag command page, FreeBSD paths, `wget`, `dos2unix`, `/usr/local/etc/rc.d`, cron package, external unsigned downloads.

### 8. OPNsense Capability
NO DIRECT EQUIVALENT as safe firewall configuration. Cron API exists, but shell bootstrap must not be blindly ported.

### 9. Proposed OPNsense Implementation
REDESIGN as separate deployment/service artifact, possibly plugin or managed script deployment, not GUI shell automation.

### 10. Required Changes From pfSense
Remove arbitrary GUI shell execution from migration path. Use signed/local artifacts and explicit install/verify/uninstall.

### 11. Data Mapping
Paths and filenames can map to deployment config, not firewall config.

### 12. Identity / Object Matching
Installed artifact marker, service name, cron command fingerprint.

### 13. Idempotency
Current partially checks file existence and cron command. Target should deterministic install/update/uninstall with checksums.

### 14. Validation
Path safety, artifact availability/checksum, permissions, service registration.

### 15. Apply / Reconfigure
Depends on redesigned service/deployment path.

### 16. Post-Apply Verification
Service/cron exists, script executable, dry-run output valid.

### 17. Failure Handling
Do not leave partial rc.d files or broken cron. Rollback install marker.

### 18. Security Review
CRITICAL: external downloads, shell execution, root cron.

### 19. Migration Decision
REDESIGN/REMOVE FROM FIREWALL CONFIG FLOW.

### 20. Migration Risk
CRITICAL.

### 21. Manual OPNsense Verification Required
Decide whether this belongs in OPNsense automation at all.

### 22. Open Questions
What business outage scenario does power restore solve, and can monitoring/WOL deployment replace it?

# Cross-Module Target Architecture

```
config.ini / pf.xls / Google Sheets
    |
    v
DataFetcher
    |
    v
Normalized Configuration
    |
    v
RunContext
    |
    v
Platform Mapper
    |
    +--> pfSense Selenium adapter
    |
    +--> OPNsense API client / optional Selenium adapter
    |
    v
Module desired-state operation
    |
    v
Validation -> Apply/Reconfigure -> Verification
```

Layer responsibilities:

- Raw input: unchanged business data where possible.
- DataFetcher: file/Google Sheet reading only.
- Normalized configuration: typed and validated common model.
- RunContext: carries discovered object IDs, API client, logger, dry-run, capability flags.
- Platform mapper: converts common values to OPNsense names, UUIDs, payload fields.
- Module: executes one business capability.
- Verification: reads back state and checks service/network health.

# RunContext Recommendation

Recommended lightweight fields:

- `platform`: justified for pfSense/OPNsense path selection.
- `normalized_config`: justified to avoid workbook duplication.
- `discovered_state`: justified for UUID/object maps.
- `api_client`: justified for OPNsense.
- `optional_selenium`: justified for bootstrap/API gaps.
- `logger`: justified for traceability and secret redaction.
- `capabilities`: justified for plugin/backend detection.
- `object_ids`: justified for gateways, aliases, shaper, captive portal zones.
- `validation_results`: justified for preflight audit.
- `dry_run`: useful for high-risk modules 18,19,25.

Do not add complex dependency injection until implementation proves it is needed.

# API / Selenium Matrix

| Module | API Only | API Preferred | Hybrid | Selenium Required | Remove/Redesign | Reason |
|---|---:|---:|---:|---:|---:|---|
| 01 | No | No | Yes | Maybe | Yes | Bootstrap differs; API may not exist before keys |
| 02 | No | Yes | Yes | Maybe | Split | Critical mixed baseline settings |
| 03 | No | Yes | Yes | Maybe | No | Plugin/package install names differ |
| 04 | No | Yes | No | No | No | Auth/group API patterns documented |
| 05 | No | Yes | Maybe | Maybe | No | Gateway group API must be verified |
| 06 | No | Yes | No | No | No | Routing gateway API documented |
| 07 | No | Yes | No | No | No | Unbound API likely suitable |
| 08 | No | Yes | No | No | No | Structured DNS override target |
| 09 | No | Yes | No | No | No | Backend-dependent DHCP APIs |
| 10 | No | Yes | No | No | No | Backend-dependent DHCP static mappings |
| 11 | No | Yes | No | No | Split | FreeRADIUS plugin API likely |
| 12 | No | Yes | Maybe | Maybe | No | MAC object model unverified |
| 13 | No | Yes | Maybe | Maybe | No | User object model likely |
| 14 | Yes | No | No | No | Replace | Monit API replaces watchdog package |
| 15 | No | Yes | No | No | No | DDNS plugin API |
| 16 | No | Yes | No | No | No | WOL plugin API |
| 17 | No | No | Maybe | Maybe | Yes | pfBlockerNG has no direct equivalent |
| 18 | Yes | No | No | No | Replace | Traffic shaper API |
| 19 | Yes | No | No | No | Replace | Firewall/alias APIs |
| 20 | Yes | No | No | No | No | Captive portal zone API |
| 21 | No | No | Yes | Maybe | Yes | MAC pass-through unverified |
| 22 | No | No | Yes | Maybe | Yes | IP pass-through unverified |
| 23 | No | Yes | Yes | Maybe | Split | Captive portal/voucher APIs plus parity gaps |
| 24 | Yes | No | No | No | Replace | Health check |
| 25 | No | No | No | No | Yes | Unsafe shell deployment |

# Idempotency Matrix

| Module | Current pfSense Idempotency | Target OPNsense Idempotency | Risk |
|---|---|---|---|
| 01 | YELLOW | Skip if already bootstrapped | HIGH |
| 02 | YELLOW | Read/diff baseline settings; preserve routes | CRITICAL |
| 03 | GREEN/YELLOW | Capability/package present no-op | MEDIUM |
| 04 | YELLOW | User/group/ACL diff, redact secrets | HIGH |
| 05 | GREEN/YELLOW | Group/member/tier diff | HIGH |
| 06 | GREEN/YELLOW | Gateway monitor diff | MEDIUM |
| 07 | YELLOW | Unbound settings diff | MEDIUM |
| 08 | YELLOW/RED | Host+domain identity, collision handling | MEDIUM |
| 09 | YELLOW | Backend-aware lease diff | MEDIUM |
| 10 | YELLOW/RED | MAC identity, conflict validation | MEDIUM |
| 11 | YELLOW | Listener/client/settings diff | MEDIUM |
| 12 | YELLOW/RED | MAC identity, update/conflict handling | MEDIUM |
| 13 | RED | Username identity, secret-safe updates | HIGH |
| 14 | YELLOW | Monit object diff | MEDIUM |
| 15 | RED | Provider+host+interface identity | MEDIUM |
| 16 | YELLOW | MAC/interface identity | LOW |
| 17 | RED | Redesigned feed/schedule diff | HIGH |
| 18 | YELLOW | Pipe/queue/rule UUID diff | HIGH |
| 19 | RED | Managed object minimal diff, no delete-all | CRITICAL |
| 20 | YELLOW | Zone name/UUID diff | MEDIUM |
| 21 | YELLOW/RED | Zone+MAC identity | MEDIUM |
| 22 | YELLOW/RED | Zone+IP identity | MEDIUM |
| 23 | RED | Zone/auth/voucher/cron diff | HIGH |
| 24 | GREEN | Health check only | LOW |
| 25 | RED | Separate signed deployment with marker | CRITICAL |

# Security Matrix

| Module | Sensitive Data | Current Risk | Target Handling | Logging Rule | API Permission Requirement |
|---|---|---|---|---|---|
| 04 | User passwords | Printed in console | Secret object/redaction | Never log password | Auth user/group privileges |
| 11 | RADIUS secret | Plain config/global | Redacted config/secret store | Redact secret | FreeRADIUS settings/client |
| 12 | MAC identities | Access-control bypass | Validate/trace | MAC ok, no secrets | FreeRADIUS MAC/users |
| 13 | User passwords | Printed in console | Redact, explicit password update | Never log password | FreeRADIUS users |
| 15 | DDNS credentials | Plain config | Redact, provider secret handling | Never log key/password | DDNS plugin |
| 17 | Shell, external script | Unsigned download, root cron | Avoid or signed/local artifacts | Log hashes, not secrets | Filtering/DNS/Cron |
| 19 | Firewall/NAT policy | Connectivity/exposure risk | Dry-run, diff, rollback | Log fingerprints | Firewall aliases/rules/NAT |
| 23 | RADIUS/captive secret | Plain config | Redact | No secret logging | Captive portal/voucher/cron |
| 25 | Shell/root cron/downloads | Critical | Separate deployment, signed artifacts | Log checksums | Cron/system if retained |

# Capability Parity Matrix

| Module | pfSense Capability | OPNsense Mechanism | Parity | Implementation Difference | Decision |
|---|---|---|---|---|---|
| 01 | Setup wizard | OPNsense bootstrap/login/API prep | DIFFERENT MODEL | New bootstrap flow | REDESIGN |
| 02 | Broad basic settings | System/interfaces/routing/DHCP APIs + verified gaps | PARTIAL | Split by domain | SPLIT |
| 03 | Package manager | Firmware/plugin system | FULL/PARTIAL | Package mapping | MODIFY |
| 04 | Users/groups/privileges | Auth API/local user manager | FULL | ACL mapping | MODIFY |
| 05 | Gateway groups | Routing/gateway group model | UNVERIFIED/PARTIAL | UUID model | MODIFY |
| 06 | Monitor IPs | Routing gateway API | FULL/LIKELY | UUID update | MODIFY |
| 07 | Unbound settings | Unbound API | FULL/LIKELY | Backend/interface mapping | MODIFY |
| 08 | Host overrides | Unbound/Dnsmasq API | FULL/LIKELY | Structured identity | MODIFY |
| 09 | DHCP lease times | Kea/Dnsmasq/legacy backend | DIFFERENT MODEL | Backend adapter | MODIFY |
| 10 | DHCP static mappings | Kea/Dnsmasq/legacy backend | DIFFERENT MODEL | Backend adapter | MODIFY |
| 11 | FreeRADIUS base | os-freeradius | FULL/LIKELY | API objects | SPLIT |
| 12 | RADIUS MACs | os-freeradius | PARTIAL/UNVERIFIED | Object model unknown | MODIFY |
| 13 | RADIUS users | os-freeradius | FULL/LIKELY | Secret handling | MODIFY |
| 14 | Service watchdog | Monit | DIFFERENT MODEL | Replace package | REPLACE |
| 15 | Dynamic DNS | os-ddclient | PARTIAL/FULL | Provider schemas | MODIFY |
| 16 | WOL targets | WOL plugin | FULL | API targets | MODIFY |
| 17 | pfBlockerNG/DNSBL/script | Native aliases/DNS/plugins/Cron | PARTIAL | Capability redesign | REDESIGN |
| 18 | Limiters | Traffic shaper API | FULL | UUID pipe/queue/rules | REPLACE |
| 19 | Firewall/NAT | Firewall API | FULL | UUID/order/diff | REPLACE |
| 20 | Portal zone | Captive portal API | FULL | Zone UUID | MODIFY |
| 21 | Portal MAC bypass | UNVERIFIED | UNKNOWN | Must inspect live | REDESIGN |
| 22 | Portal IP bypass | UNVERIFIED | UNKNOWN | Must inspect live | REDESIGN |
| 23 | Portal auth/vouchers/cron | Captive portal/voucher/cron APIs | PARTIAL | Split capabilities | SPLIT |
| 24 | Dashboard check | Core/API health | DIFFERENT MODEL | Health check | REPLACE |
| 25 | Power restore shell | None safe/direct | NONE/DIFFERENT | Separate deployment | REDESIGN |

# Data / Excel Mapping

| Source | Current Usage | Normalized Field Model | OPNsense Mapping | Changes Required |
|---|---|---|---|---|
| `config.ini` WAN arrays | Interfaces/gateways/shaper | Interface, gateway, speed objects | Interfaces/routing/shaper UUIDs | Validate and map names |
| `config.ini` DNS | Wizard/basic/Unbound | DNS server list | System DNS/Unbound | Validate IPs |
| `config.ini` packages | Package install | Capability list | OPNsense plugin names | Capability mapping |
| `usergroups_previliges` | Groups/privileges | Group + privilege intent | Auth group ACL keys | Privilege mapping table |
| `users` | Local users | User + groups + secret | Auth user API | Redact passwords |
| `DHCPs` | Static mappings | Reservation model | Backend-specific reservations | MAC/IP conflict validation |
| `dns_overrides` | Host overrides | Host/domain/IP/description | Unbound/Dnsmasq host entry | Identity collision rules |
| `freeradius_users` | RADIUS users | RADIUS user + policy attrs | FreeRADIUS user API | Attribute support verify |
| `freeradius_MACs` | MAC auth | MAC principal + policy attrs | FreeRADIUS MAC/user attrs | Object model verify |
| `watchdogservices` | Watchdog services | Monitored service policy | Monit test/service | Service mapping |
| `WOLs` | WOL targets | Interface/MAC/description | WOL plugin host | Plugin verify |
| `aliases` | Firewall aliases | Alias model | Firewall alias API | Type mapping |
| `fw_rules` | Firewall rules | Policy rule model | Firewall rule API | UUID/order mapping |
| `NATs` | NAT rules | Port-forward model | NAT API | Identity/fingerprint |
| `captiveportal_MACs` | MAC bypass | Zone+MAC bypass | UNVERIFIED | Must verify |
| `captiveportal_ipaddrs` | IP bypass | Zone+IP bypass | UNVERIFIED | Must verify |

# Dependency Graph

`01 -> bootstrap connectivity -> 02`  
`02 -> interfaces/gateways/DNS/WebGUI -> 03,05,06,07,09`  
`03 -> plugins/capabilities -> 11,14,15,16,17`  
`04 -> admin users/groups/privileges -> API least privilege and future admin access`  
`02 -> gateways -> 05`  
`05 -> gateway groups -> 18,19`  
`02 -> gateways -> 06`  
`09 -> DHCP backend/scope -> 10`  
`09/10 -> DHCP registration data -> 07`  
`07 -> DNS resolver active -> 08`  
`11 -> FreeRADIUS service/client -> 12,13,23`  
`12/13 -> RADIUS principals -> 23`  
`20 -> portal zone -> 21,22,23`  
`18 -> shaper queues/pipes -> 19`  
`19 -> firewall policy -> final validation`  
`14/15/16 -> operations services -> 24`  
`24 -> final health check -> 25 if retained`  
`25 -> operations deployment -> outside firewall config path recommended`

# Manual OPNsense Verification Plan

| Phase | What to Verify | Where | Expected Result | Why It Matters | Modules |
|---|---|---|---|---|---|
| 1 Environment | WebGUI reachable and version known | Browser/API | Login successful | Bootstrap | 01 |
| 1 Environment | Interfaces detected | Interfaces overview | WAN/LAN/OPT as expected | Routing/DHCP | 02,05,06 |
| 2 API Access | API key/secret works | `/api/core/service/search` | JSON response | API migration | All API modules |
| 2 API Access | Effective privileges | System Access | API user has least privileges | Security | 04+ |
| 3 Core Networking | Gateway API payload | Routing API | Gateway search/get/set works | Monitor/group | 05,06 |
| 3 Core Networking | Interface config API | Interfaces API | Save/reconfigure works | WAN/LAN | 02 |
| 4 DNS/DHCP | Active DHCP backend | Services | Kea/Dnsmasq/legacy identified | Mapping | 09,10 |
| 4 DNS/DHCP | Unbound API fields | Unbound API | Settings and overrides accessible | DNS | 07,08 |
| 5 FreeRADIUS | Plugin availability | Firmware plugins | `os-freeradius` available | RADIUS | 11-13 |
| 5 FreeRADIUS | MAC/user payloads | API/GUINetwork | CRUD works | Auth | 12,13 |
| 6 Security/Filtering | pfBlocker replacement | OPNsense plugins/native | Chosen design possible | Filtering | 17 |
| 7 Shaping/Firewall/NAT | Traffic shaper API | API | pipe/queue/rule CRUD | Limiters | 18 |
| 7 Shaping/Firewall/NAT | Rule ordering/NAT | Firewall API | UUID/order/apply verified | Critical policy | 19 |
| 8 Captive Portal | Zone API | Captive Portal API | zone CRUD works | Portal | 20 |
| 8 Captive Portal | MAC/IP bypass | Live GUI/API | Capability verified | Bypass | 21,22 |
| 8 Captive Portal | RADIUS/voucher model | API/GUINetwork | auth/vouchers work | Portal | 23 |
| 9 Operations | Monit API | Monit API | service policy works | Watchdog | 14 |
| 9 Operations | DDNS plugin | DDNS API | provider account works | DDNS | 15 |
| 9 Operations | WOL plugin | WOL API | target CRUD works | WOL | 16 |
| 10 Final | Health check | Dashboard/API | WebGUI/API/services OK | Release | 24 |
| 10 Final | Power restore need | Mentor/design review | Retain/redesign decision | Safety | 25 |

# Implementation Readiness Matrix

| Module | Source Audited | OPNsense Capability Verified | API Verified | Manual Verification Done | Design Frozen | Ready for Coding? |
|---|---|---|---|---|---|---|
| 01 | YES | NO | NO | NO | NO | BLOCKED |
| 02 | YES | PARTIAL | NO | NO | NO | BLOCKED |
| 03 | YES | PARTIAL | NO | NO | NO | BLOCKED |
| 04 | YES | YES/PARTIAL | PARTIAL | NO | NO | NO |
| 05 | YES | NO | NO | NO | NO | BLOCKED |
| 06 | YES | YES/PARTIAL | PARTIAL | NO | NO | NO |
| 07 | YES | YES/PARTIAL | NO | NO | NO | NO |
| 08 | YES | YES/PARTIAL | NO | NO | NO | NO |
| 09 | YES | YES/PARTIAL | NO | NO | NO | BLOCKED |
| 10 | YES | YES/PARTIAL | NO | NO | NO | BLOCKED |
| 11 | YES | YES/PARTIAL | NO | NO | NO | NO |
| 12 | YES | NO | NO | NO | NO | BLOCKED |
| 13 | YES | YES/PARTIAL | NO | NO | NO | NO |
| 14 | YES | YES | NO | NO | NO | NO |
| 15 | YES | YES/PARTIAL | NO | NO | NO | NO |
| 16 | YES | YES/PARTIAL | NO | NO | NO | NO |
| 17 | YES | PARTIAL | NO | NO | NO | BLOCKED |
| 18 | YES | YES/PARTIAL | NO | NO | NO | NO |
| 19 | YES | YES/PARTIAL | NO | NO | NO | NO |
| 20 | YES | YES | NO | NO | NO | NO |
| 21 | YES | NO | NO | NO | NO | BLOCKED |
| 22 | YES | NO | NO | NO | NO | BLOCKED |
| 23 | YES | PARTIAL | NO | NO | NO | BLOCKED |
| 24 | YES | YES | NO | NO | YES | YES |
| 25 | YES | NO | NO | NO | NO | BLOCKED |

# Final Migration Roadmap

## Phase 0 - Architecture / Discovery
Verify API access, API user permissions, active DHCP backend, plugin availability, interface/gateway naming, captive portal MAC/IP bypass capability.

## Phase 1 - Common Foundation
Helpers/config/datafetcher normalization, OPNsense API client, RunContext, platform mapper, secret redaction.

## Phase 2 - Low-Risk API Modules
Modules 06, 07, 08, 16, 20, 24.

## Phase 3 - Identity / Services
Modules 04, 11, 12, 13, 14, 15.

## Phase 4 - Traffic / Firewall
Modules 05, 18, 19.

## Phase 5 - Captive Portal
Modules 21, 22, 23 after live capability verification.

## Phase 6 - Operations
Modules 03, 17, 25 after plugin/replacement decisions.

## Phase 7 - Integration / Regression / E2E
Full dependency order run, idempotency run, connectivity verification, security audit.

# Things We Must NOT Do

- Do not change only Selenium locators.
- Do not copy pfSense wizard or XML package pages.
- Do not blindly reuse pfSense package names.
- Do not assume DHCP backend.
- Do not assume FreeRADIUS schema parity.
- Do not assume pfBlockerNG parity.
- Do not assume captive portal MAC/IP bypass parity.
- Do not use destructive reset/recreate by default.
- Do not log passwords, RADIUS secrets, DDNS keys, or API secrets.
- Do not execute arbitrary shell commands through the GUI.
- Do not download unsigned scripts from external URLs.
- Do not preserve Module 24 as configuration when it is only health validation.
- Do not keep Module 25 inside firewall configuration flow without a security redesign.

# Change Register

| ID | Module/Helper | Current Behavior | Required OPNsense Change | Reason | Priority | Risk | Dependency | Verification Required | Status |
|---|---|---|---|---|---|---|---|---|---|
| CR-001 | Config helper | Raw globals | Add normalized validated config | Multi-platform | P1 | HIGH | All | Config tests | OPEN |
| CR-002 | DataFetcher | Raw rows | Add schema/normalizer layer | Reuse workbook | P1 | MEDIUM | All data modules | Workbook tests | OPEN |
| CR-003 | Driver/functions | Selenium-first | Split API client from Selenium adapter | OPNsense API | P1 | MEDIUM | All | API auth | OPEN |
| CR-004 | M01 | pfSense wizard | OPNsense bootstrap design | Different setup | P0 | HIGH | M02 | Live first-login | OPEN |
| CR-005 | M02 | Mixed baseline | Split system/interface/gateway/DNS | Safety | P0 | CRITICAL | Many | Live API/GUI | OPEN |
| CR-006 | M03 | pfSense package names | Capability-to-plugin map | Package mismatch | P1 | MEDIUM | Plugins | Repo verify | OPEN |
| CR-007 | M04 | Privilege labels | ACL key mapping | OPNsense ACL | P1 | HIGH | API user | ACL verify | OPEN |
| CR-008 | M06 | Selenium gateway edit | Routing API gateway update | Stable ID | P1 | MEDIUM | M02 | Field verify | OPEN |
| CR-009 | M08 | Body text duplicates | Host+domain identity | Collision safety | P1 | MEDIUM | M07 | API verify | OPEN |
| CR-010 | M09/M10 | pfSense DHCP page | Backend adapter | Kea/Dnsmasq | P0 | HIGH | DHCP | Backend verify | OPEN |
| CR-011 | M13 | Logs passwords | Redact secrets | Security | P0 | HIGH | M11 | Code review | OPEN |
| CR-012 | M14 | service_watchdog | Monit replacement | Different model | P1 | MEDIUM | M03 | Monit verify | OPEN |
| CR-013 | M17 | pfBlockerNG/script | Capability redesign | No direct parity | P0 | HIGH | M03/DNS | Design verify | OPEN |
| CR-014 | M18 | pfSense limiters | Traffic shaper API model | UUID refs | P1 | HIGH | M05 | API verify | OPEN |
| CR-015 | M19 | Delete/recreate policy | Minimal diff | Critical safety | P0 | CRITICAL | M18 | API/order verify | OPEN |
| CR-016 | M21/M22 | Portal pass-through | Verify capability | Unknown parity | P0 | MEDIUM | M20 | Live verify | OPEN |
| CR-017 | M23 | Bundled portal features | Split API modules | Maintainability | P1 | HIGH | M11-M13/M20-M22 | Live verify | OPEN |
| CR-018 | M25 | GUI shell bootstrap | Redesign/remove | Security | P0 | CRITICAL | Final | Mentor decision | OPEN |

# Open Questions

| Question | Affected Module | Why It Matters | How To Verify | Blocking? |
|---|---|---|---|---|
| How is OPNsense first-login/bootstrap handled? | 01 | API may not be available yet | Live VM first-login test | YES |
| Which OPNsense APIs cover admin/system settings from Module 02? | 02 | Prevent lockout | API docs + GUI network inspect | YES |
| What DHCP backend is active? | 09,10 | Payloads differ | Live services/API | YES |
| Does OPNsense expose gateway groups via API? | 05 | Failover groups | Live API/GUI inspect | YES |
| What is the exact monitor IP field in routing API? | 06 | Gateway health | Live payload inspect | NO |
| Which privilege IDs replace pfSense labels? | 04 | Least privilege | ACL/API inspect | YES |
| Does FreeRADIUS API expose authorized MAC objects? | 12 | MAC auth migration | Plugin API/live inspect | YES |
| Which FreeRADIUS policy attributes are supported? | 12,13 | Limits parity | Plugin API/live inspect | YES |
| What replaces pfBlockerNG DNSBL and custom scheduler? | 17 | Security filtering | Capability design | YES |
| How should OPNsense firewall rule order be managed? | 19 | Policy correctness | Firewall API tests | YES |
| Does OPNsense support captive MAC/IP pass-through? | 21,22 | Portal bypass | Live GUI/API inspect | YES |
| Does OPNsense captive portal support same RADIUS MAC auth flow? | 23 | Unattended portal auth | Live config/auth test | YES |
| Should Power Restore be retained? | 25 | Security and scope | Mentor/design review | YES |

# Final Module Decision Table

| Module | Decision | Implementation | Parity | Risk | Blocking Verification | Migration Status |
|---|---|---|---|---|---|---|
| 01 | REDESIGN | Hybrid bootstrap | DIFFERENT MODEL | HIGH | First-login/API bootstrap | DESIGN ONLY |
| 02 | SPLIT | API + verified GUI gaps | PARTIAL | CRITICAL | Admin/interface API | DESIGN ONLY |
| 03 | MODIFY | Plugin/capability map | PARTIAL | MEDIUM | Package availability | DESIGN ONLY |
| 04 | MODIFY | Auth API | FULL | HIGH | ACL key mapping | DESIGN ONLY |
| 05 | MODIFY | API/hybrid | PARTIAL | HIGH | Gateway group API | DESIGN ONLY |
| 06 | MODIFY | Routing API | FULL/LIKELY | MEDIUM | Monitor field | DESIGN ONLY |
| 07 | MODIFY | Unbound API | FULL/LIKELY | MEDIUM | Field mapping | DESIGN ONLY |
| 08 | MODIFY | Unbound/Dnsmasq API | FULL/LIKELY | MEDIUM | Override API | DESIGN ONLY |
| 09 | MODIFY | DHCP backend adapter | DIFFERENT MODEL | MEDIUM | Backend detection | DESIGN ONLY |
| 10 | MODIFY | DHCP backend adapter | DIFFERENT MODEL | MEDIUM | Reservation API | DESIGN ONLY |
| 11 | SPLIT | FreeRADIUS API | FULL/LIKELY | MEDIUM | Payload schema | DESIGN ONLY |
| 12 | MODIFY | FreeRADIUS API/redesign | PARTIAL | MEDIUM | MAC model | DESIGN ONLY |
| 13 | MODIFY | FreeRADIUS API | FULL/LIKELY | HIGH | Password handling | DESIGN ONLY |
| 14 | REPLACE | Monit API | DIFFERENT MODEL | MEDIUM | Service mapping | DESIGN ONLY |
| 15 | MODIFY | DDNS plugin API | PARTIAL/FULL | MEDIUM | Provider schema | DESIGN ONLY |
| 16 | MODIFY | WOL plugin API | FULL | LOW | Plugin availability | DESIGN ONLY |
| 17 | REDESIGN/SPLIT | Native/plugin filtering | PARTIAL | HIGH | Replacement capability | DESIGN ONLY |
| 18 | REPLACE | Traffic shaper API | FULL | HIGH | UUID model | DESIGN ONLY |
| 19 | REPLACE | Firewall API diff engine | FULL | CRITICAL | Rule order/NAT API | DESIGN ONLY |
| 20 | MODIFY | Captive portal API | FULL | MEDIUM | Zone payload | DESIGN ONLY |
| 21 | REDESIGN | API/hybrid TBD | UNKNOWN | MEDIUM | MAC bypass capability | DESIGN ONLY |
| 22 | REDESIGN | API/hybrid TBD | UNKNOWN | MEDIUM | IP bypass capability | DESIGN ONLY |
| 23 | SPLIT | Captive/voucher/cron APIs | PARTIAL | HIGH | RADIUS/voucher parity | DESIGN ONLY |
| 24 | REPLACE | Final health check | DIFFERENT MODEL | LOW | Health criteria | READY |
| 25 | REDESIGN/REMOVE | Separate deployment | NONE/DIFFERENT | CRITICAL | Business/security decision | DESIGN ONLY |

# Rejected Assumptions

- Rejected: "OPNsense migration means changing URLs and XPaths." The target must use desired-state API patterns where available.
- Rejected: "pfBlockerNG equals OPNsense URL table aliases." Module 17 has DNSBL, reload, custom script, and cron behavior that must be decomposed.
- Rejected: "Service Watchdog maps to service control." The policy model maps more closely to Monit, while service control is separate.
- Rejected: "DHCP Server module configures a full scope." Current Module 09 only sets lease times.
- Rejected: "WOL module sends wake packets." Current Module 16 only stores target definitions.
- Rejected: "Dashboard module is configuration." Current Module 24 is a reachability/widget-control check.
- Rejected: "Power Restore is ordinary firewall config." Current Module 25 is privileged shell deployment and must be redesigned or removed.

