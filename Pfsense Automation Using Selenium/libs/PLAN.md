# pfSense deployment automation plan

## Scope and entry point

This directory configures an **already installed and reachable pfSense firewall**. It does not partition a disk, write an installer image, install the pfSense operating system, or assign the initial console network interfaces. The main entry point is [`../composite_run.py`](../composite_run.py). Run it from `Current_Script`, because the legacy helpers read `config.ini`, `pf.xls`, and Google credentials relative to the working directory. For example: `cd Current_Script` followed by `python composite_run.py`. This is a live, state changing run against the configured firewall, with no overall dry run or transaction.

`composite_run.py` imports `a_00_includes_config`, `a_00_includes_datafetcher`, `a_00_includes_driver`, and `a_00_includes_functions`; opens the configured LAN web GUI; logs in; then imports the numbered modules in the order below. **Importing a numbered module executes its work immediately.** The separate `run_26.py` and `run_27.py` launch only those two modules after login. Finally, the composite script calls `driver.quit()` if execution reaches its end. An exception in an import stops subsequent modules, and there is no outer `finally` to guarantee browser cleanup.

## Inputs and preparation

1. Provide a working pfSense installation and management path to its LAN IP and GUI port. The code uses HTTP and expects the pfSense GUI pages and element IDs it was written against (including pfSense CE 2.8.1 pages in the newer modules). Take a pfSense configuration backup and confirm console or other recovery access before changing routing, GUI access, DHCP, or firewall rules.
2. Review [`../config.ini`](../config.ini) for the LAN address/port, admin login, WAN interface IDs/names/IPs/subnets, gateway names/IPs/monitor IPs, gateway group tiers, bandwidths, DNS, DHCP range, package list, Dynamic DNS, captive portal, and power restore paths. The WAN lists must have matching lengths. Keep real passwords and keys out of this document and logs.
3. Supply the data tables used by `fetchData()`: by default it reads the local `pf.xls` when present; otherwise it prompts for local or Google Sheets data. Local `.xls` is read with `xlrd`, with an `openpyxl` fallback. Google Sheets access uses `credentials.json` and caches an OAuth token in `token.pickle`. Expected sheet/range names are `usergroups_previliges`, `users`, `DHCPs`, `dns_overrides`, `freeradius_MACs`, `freeradius_users`, `watchdogservices`, `WOLs`, `aliases`, `fw_rules`, `NATs`, `captiveportal_MACs`, and `captiveportal_ipaddrs`. The `fw_rules` rows are reversed before creation.
4. Prepare Firefox, the compatible Selenium Python package, and Geckodriver. `a_00_includes_driver.py` uses a Windows Firefox path and chooses a bundled Geckodriver. The scripts also require the relevant spreadsheet/Google client packages when those data sources are used. The GUI automation assumes a desktop browser session and Windows `ctypes` support.
5. Review [`../vlan.ini`](../vlan.ini), [`../pxe.ini`](../pxe.ini), and [`../vpn.ini`](../vpn.ini). Their loaders resolve these files beside `composite_run.py`. Each has enabled definitions in the current files, so modules 26–28 are active in a normal composite run. Validate VLAN parent ports/subnets, PXE boot files and TFTP address, and VPN network/port/key settings against the target site. The PXE server can install `tftpd` itself. Local boot files are uploaded only when paths are listed in `boot_files`.
6. Review external dependencies before running: module 17 downloads a PHP DNSBL helper from a fixed internal HTTP URL and creates cron jobs; module 25 downloads power restore files from fixed forum URLs and executes shell commands via pfSense Diagnostics. Confirm those sources are intended and reachable.

## Execution order

The table follows **`composite_run.py` import order**, which differs from numeric order around DHCP/DNS, captive portal, and watchdog. Modules 00 are shared setup and helpers; they are not separate deployment stages.

| Order | Module | Action on pfSense |
| --- | --- | --- |
| 0 | `a_00_includes_config`, `a_00_includes_datafetcher`, `a_00_includes_driver`, `a_00_includes_functions` | Read site settings and table source; start Firefox/Selenium; provide navigation, login, waits, package install, cron, and reboot helpers. The composite logs into the LAN GUI. |
| 1 | `a_01_initialWizardSetup` | Skip if the dashboard indicates setup is complete. Otherwise run the initial wizard: host/domain, DNS, timezone, static primary WAN/gateway, LAN wizard step, admin password, reload/finish, and reboot. |
| 2 | `a_02_basicSettings` | Set LAN DHCP range; disable automatic update checks; configure HTTP GUI port, administrative access and SSH; reconnect; set firewall/network/hardware/log options; ensure WAN interfaces and gateways exist without deleting gateways; set system DNS using the default route. |
| 3 | `a_03_installPackages` | Install each package in `PackagesToInstall` if absent. Package installation waits for a success/failure result. |
| 4 | `a_04_groupsAndUserManager` | Read group privileges and users; create missing groups/users, set privileges and group membership, then apply changes. |
| 5 | `a_05_createGatewayGroups` | Create or update named gateway groups, tier sequences, and down triggers; apply changes. |
| 6 | `a_06_addGatewayMonitorIPs` | Set each gateway's configured monitor IP and apply changes. |
| 7 | `a_09_dhcpServer` | Set LAN DHCP default and maximum lease times and apply changes. |
| 8 | `a_10_dhcpMappings` | Add missing LAN static DHCP mappings from `DHCPs` and apply changes. |
| 9 | `a_07_DNSResolver` | Set Unbound listening/outgoing interfaces, forwarding, and DHCP name registration; apply changes. |
| 10 | `a_08_DNSOverrides` | Add host overrides from `dns_overrides` and apply changes. |
| 11 | `a_11_freeRadius` | Configure FreeRADIUS settings, authentication/accounting listeners, and captive portal RADIUS client/secret. |
| 12 | `a_12_freeRadiusMAC` | Add authorized MACs with limits from `freeradius_MACs`; apply changes. |
| 13 | `a_13_freeRadiusUsers` | Add FreeRADIUS users with limits from `freeradius_users`; apply changes. |
| 14 | `a_17_pfBlocker` | Enable/configure pfBlockerNG and DNSBL, run update/reload, download the custom DNSBL PHP helper, and schedule two DNSBL cron entries. |
| 15 | `a_20_captivePortalZone` | Create the named captive portal zone. |
| 16 | `a_21_captivePortalMAC` | Add captive portal MAC pass entries and apply changes. |
| 17 | `a_22_captivePortalIP` | Add captive portal allowed IP entries and apply changes. |
| 18 | `a_23_captivePortalSettings` | Enable the portal on LAN with RADIUS/MAC authentication and accounting, configure vouchers/keys and a 60 minute voucher roll, then add a daily RADIUS counter cleanup cron entry. |
| 19 | `a_14_watchdog` | Add configured services to Service Watchdog; enable notification checkboxes for newly added services. |
| 20 | `a_15_DynDNS` | Configure FreeDNS on WAN with the configured host, account, and key. |
| 21 | `a_16_WOL` | Add Wake on LAN entries from `WOLs`; apply changes. |
| 22 | `a_18_limiters` | For each WAN, create upload/download limiters and address masked queues, then floating match rules using those queues and the WAN gateway. |
| 23 | `a_19_fwAliasesRulesNAT` | Add aliases, firewall rules, and port forward NAT entries from the data tables; apply each class of changes. |
| 24 | `a_26_vlanSegmentation` | Validate enabled VLAN definitions; create or reuse VLANs; assign interfaces; configure addressing, DHCP, and VLAN firewall rules. |
| 25 | `a_27_dhcpPxeBoot` | If enabled, install/configure/start/verify TFTP as requested, optionally upload boot files, then configure and verify DHCP network boot options per environment. |
| 26 | `a_28_vpnAutomation` | If enabled, create/update and verify OpenVPN peer to peer shared key servers; add tunnel rules and optional WAN listener rules; inspect OpenVPN status. |
| 27 | `a_24_dashboardSettings` | Check dashboard reachability; legacy widget layout changes are skipped where controls are absent. |
| 28 | `a_25_installPowerRestore` | Create directories, download missing power restore files, add a boot script, adjust file placeholders/permissions, and schedule the restore script every 30 minutes. |

## File-by-file guide

Every Python file directly inside `libs` is listed below by filename. The numbered files execute in the composite import order shown above, rather than strictly by their numeric prefixes. The three `*_config.py` files only parse and validate their INI inputs; their corresponding numbered modules make the GUI changes.

### `__init__.py`

Marks `libs` as a Python package so `composite_run.py` can import `libs.*`. It is empty and makes no pfSense changes.

Manual steps:

- None. This file only enables Python imports.

### `a_00_includes_config.py`

Reads `config.ini` and exposes the settings used throughout the legacy modules: WAN/LAN interfaces, addresses and gateways, DNS/DHCP values, GUI credentials, package names, Dynamic DNS, captive portal, and power restore paths. It splits list settings such as WAN interfaces and package names into Python lists. It does not contact pfSense.

Manual steps:

- Open `Current_Script/config.ini` and record the target LAN GUI URL, admin account, WAN/LAN addressing, gateways, DNS, DHCP, package list, and optional service values.
- Check that each WAN related list has one value per WAN and that the gateway group tier strings match that count.
- Use these values as the source of truth for the GUI steps below. This file makes no GUI changes itself.

### `a_00_includes_datafetcher.py`

Chooses the tabular data source and provides `fetchData(section)`. If `pf.xls` exists it uses that local file; otherwise it prompts for a local workbook or Google Sheets. It reads named sheets/ranges, skips the header row, normalizes cell values, pads online rows to the expected width, and reverses firewall rule rows. The module also sets the default `actionTaken="update"`; `reset_add` is the destructive alternative used by several later modules.

Manual steps:

- Open `Current_Script/pf.xls` when present, or the chosen local workbook/Google Sheet, and locate each named sheet listed under **Inputs and preparation**.
- Skip the header row; ignore empty rows and use the remaining values as the entries to create in the corresponding pfSense pages.
- Process firewall rule rows from last to first, matching the code's reversed `fw_rules` order.
- For the normal `update` behavior, keep existing entries and add missing ones. Only delete existing entries if deliberately reproducing `reset_add` after reviewing its scope.

### `a_00_includes_driver.py`

Creates the shared Firefox Selenium driver and long WebDriver wait. It selects a bundled Geckodriver path, configures a Firefox profile, starts the browser, sets implicit wait, and maximizes the window. Importing this file starts a browser session.

Manual steps:

- Open Firefox on a workstation that can reach the pfSense LAN GUI address from `config.ini`.
- Keep the browser session available through the full run. There is no pfSense configuration action in this file.

### `a_00_includes_functions.py`

Defines shared GUI operations: navigation, waits, button clicks, text entry, select fields, applying changes, login/session recovery, reboot, package installation, and cron entry creation. Other modules call these functions while using the shared driver and settings. Defining them does not itself configure pfSense.

Manual steps:

- When following a module below, open its named GUI page, log in again if the session expired, and wait for the form or table to load.
- After saving a form, click **Apply Changes** where pfSense presents it and confirm the success message before proceeding.
- For packages, use **System > Package Manager**; for cron entries, use the installed **Cron** package page. Reboot only where the module explicitly calls the reboot helper.

### `a_01_initialWizardSetup.py`

Checks whether the pfSense dashboard is already present. If so, it skips the wizard. Otherwise it walks through host/domain and DNS, timezone, primary static WAN and gateway, LAN wizard step, and admin password; finishes the wizard and reboots the firewall.

Manual steps:

- Log in to the LAN GUI. If the dashboard loads, treat the setup wizard as complete and skip the remaining steps for this file.
- Otherwise open the setup wizard and set hostname `pfsense`, domain `localdomain`, the first two configured DNS servers, and timezone `Asia/Kolkata`.
- Choose a static primary WAN using the first WAN IP, subnet and gateway in `config.ini`; clear the private network and bogon blocking boxes as the script does.
- Advance past the LAN wizard page without changing its entered values, set the configured admin password, finish and reload the wizard, then reboot and reconnect.

### `a_02_basicSettings.py`

Sets the initial LAN DHCP pool and disables automatic update checks. It configures HTTP GUI access and port, SSH, firewall table size, IPv6/offloading and hardware options, logging, WAN assignments and gateways, and system DNS. It reconnects after changing GUI access and deliberately preserves existing gateways rather than deleting and recreating them.

Manual steps:

- In **Services > DHCP Server**, set the LAN range from `DHCPStartingRange` to `DHCPEndingRange`; save and apply.
- In **System > Update > Settings**, disable automatic update checks. In **System > Advanced > Admin Access**, select HTTP, set the configured GUI port and maximum processes to `5`, check **Disable DNS Rebinding Checks** and **Disable HTTP_REFERER Enforcement**, enable SSH, then save and log back in at the new URL.
- In **System > Advanced**, set firewall maximum table entries to `20000000`; disable IPv6 in networking; on the specified KVM processor, disable checksum offloading. Set thermal hardware to `coretemp`, gateway down state handling to `none`, clear skip rules when gateway is down, and set disk standby to `60` minutes.
- In **Status > System Logs > Settings**, enable reverse display and set log file size to `52428800` bytes.
- In **Interfaces > Assignments** and each WAN interface page, ensure configured WAN/OPT interfaces exist, enable and name them, set DHCP or static IPv4 and gateways, and clear private/bogon blocking. Keep existing gateway objects; create only missing gateways.
- In **System > General Setup**, enter the configured DNS servers, set their gateway selectors to the default route/`none`, click the hostname display on login option as the script does, and save.

### `a_03_installPackages.py`

Iterates over `PackagesToInstall` from `config.ini` and calls the shared package installer. The installer skips packages already listed as installed and waits for the GUI's installation completion message.

Manual steps:

- Open **System > Package Manager > Installed Packages** and compare its list with `PackagesToInstall`.
- For each missing package, search in **Available Packages**, choose the matching package, confirm installation, and wait for its successful completion message.

### `a_04_groupsAndUserManager.py`

Reads `usergroups_previliges` and `users` data. It creates missing groups, edits their selected privilege set, creates missing users with passwords and descriptions, assigns users to requested groups, and applies GUI changes.

Manual steps:

- Open **System > User Manager > Groups**. For each group in `usergroups_previliges`, create it if absent, then open its privilege editor and select the privileges represented by that sheet. Save the group.
- Open **System > User Manager > Users**. For each `users` row, create the username if absent, set its password and full name/description, and move the listed groups into the user's enabled groups. Save and apply any pending changes.
- Check the final group privilege selections carefully: the script selects all available options and deselects the sheet's named options, so reproduce the resulting selection rather than assuming the sheet names are grants.

### `a_05_createGatewayGroups.py`

Reads gateway group names and tier sequences from `config.ini`. It creates or edits each group, confirms expected gateway selectors exist, sets the configured tiers and a gateway-down trigger, disables unlisted gateway selectors where possible, and applies changes.

Manual steps:

- Open **System > Routing > Gateway Groups** and locate each configured group name; add it if absent or edit it if present.
- For every configured WAN gateway, set its tier to the corresponding character of that group's `GatewayGroupSeq`; set other selectable gateways to `Never`/tier `0` where available.
- Set trigger level to gateway down, save, and apply changes.

### `a_06_addGatewayMonitorIPs.py`

Checks that gateway names and monitor IP lists match. It finds each gateway by name, sets its monitor IP if different, saves, and applies the change. It raises an error if a configured gateway is missing.

Manual steps:

- Open **System > Routing > Gateways** and find each name in `WANGatewayNames`.
- Edit each gateway, set its monitor IP to the matching `WANGatewayMonitorIP`, save, and apply. Resolve a missing gateway before continuing.

### `a_07_DNSResolver.py`

Configures Unbound to listen on LAN and loopback and use the configured WAN interfaces plus LAN for outgoing traffic. It enables forwarding and registration of DHCP and static DHCP names, then saves and applies the resolver settings.

Manual steps:

- Open **Services > DNS Resolver** and select LAN and Loopback as listening interfaces.
- Select each configured WAN interface plus LAN as outgoing interfaces; remove the `All` selection in both lists.
- Enable DNS forwarding, DHCP lease registration, and static DHCP mapping registration. Save and apply changes.

### `a_08_DNSOverrides.py`

Reads `dns_overrides`, splits each host name into host and domain, and adds missing Unbound host overrides pointing to the requested IP addresses. It applies changes afterward. Under `reset_add`, it first deletes existing host overrides.

Manual steps:

- Open **Services > DNS Resolver > Host Overrides** and compare its entries with `dns_overrides`.
- For each missing fully qualified name, split it into the host before the first dot and the remaining domain; add the sheet's IP address. Save each entry, then apply changes.
- If deliberately reproducing `reset_add`, delete the existing host overrides before adding the sheet entries.

### `a_09_dhcpServer.py`

Sets LAN DHCP default lease time to `31536000` seconds and maximum lease time to `31536001` seconds. It saves and applies the DHCP server changes.

Manual steps:

- Open **Services > DHCP Server > LAN**.
- Set default lease time to `31536000` and maximum lease time to `31536001` seconds. Save and apply changes.

### `a_10_dhcpMappings.py`

Reads `DHCPs` and adds LAN static mappings with MAC, client ID, IP, host name, and description when the GUI text does not already contain that MAC or IP. It applies pending DHCP changes. Under `reset_add`, it first deletes existing static mappings.

Manual steps:

- Open **Services > DHCP Server > LAN > DHCP Static Mappings** and compare existing entries with `DHCPs`.
- For each row whose MAC/IP is absent, add its MAC, client identifier, IP address, hostname, and description. Save, then apply pending DHCP changes.
- If deliberately reproducing `reset_add`, delete existing LAN static mappings before rebuilding them from the sheet.

### `a_11_freeRadius.py`

Configures FreeRADIUS authentication settings and enables plain MAC authentication. It sets authentication and accounting listeners on ports `1812` and `1813`, then creates a captive portal RADIUS client using the configured LAN address and shared secret.

Manual steps:

- Open the **FreeRADIUS** package settings page. Enable the script's authentication logging/name lookup options and plain MAC authentication; save.
- Under **Interfaces**, set listener `0` to all addresses (`*`), port `1812`, authentication, IPv4; set listener `1` to all addresses, port `1813`, accounting, IPv4. Save both.
- Under **Clients**, create or edit client `0` with the LAN interface IP, short name `captive_portal`, and `CaptivePortalPassword` as its shared secret.

### `a_12_freeRadiusMAC.py`

Reads `freeradius_MACs` and adds authorized MAC entries with descriptions, session and login limits, traffic limits, and bandwidth caps. It applies pending FreeRADIUS changes. Under `reset_add`, it deletes existing authorized MAC entries first.

Manual steps:

- Open **FreeRADIUS > Authorized MACs** and compare entries with `freeradius_MACs`.
- Add each missing MAC with its description, session timeout, allowed login times, total time, total traffic, and upload/download bandwidth limits from the row.
- Save and apply pending changes. If deliberately reproducing `reset_add`, remove existing authorized MACs before adding the sheet entries.

### `a_13_freeRadiusUsers.py`

Reads `freeradius_users` and adds missing RADIUS users with passwords, descriptions, time/traffic limits, and bandwidth caps. It applies pending changes. Under `reset_add`, it deletes existing RADIUS users first.

Manual steps:

- Open **FreeRADIUS > Users** and compare usernames with `freeradius_users`.
- Add each missing username and password with its description, session timeout, allowed login times, total time, total traffic, and upload/download bandwidth limits from the row.
- Save and apply pending changes. If deliberately reproducing `reset_add`, remove existing RADIUS users before rebuilding them.

### `a_14_watchdog.py`

Reads `watchdogservices`, adds available services that are not already monitored, and enables notification checkboxes when it added at least one service. It skips service names absent from the Service Watchdog add form.

Manual steps:

- Open **Services > Service Watchdog** and compare monitored services with `watchdogservices`.
- Add each missing service that appears in the available service selector; skip unavailable names.
- If any service was added, select its notification checkboxes on the Watchdog list and save the update.

### `a_15_DynDNS.py`

Creates a FreeDNS Dynamic DNS entry on WAN using the configured host, email/account, and key. It enables verbose logging and saves the entry.

Manual steps:

- Open **Services > Dynamic DNS** and add an entry.
- Select `FreeDNS` as provider and WAN as interface; enter `dynamicDNSHost`, `dynamicDNSEmail`, and `dynamicDNSKey` in the host, username, and password/key fields.
- Enable verbose logging and save the entry.

### `a_16_WOL.py`

Reads `WOLs` and adds missing Wake on LAN entries with interface, MAC address, and description. It then applies changes.

Manual steps:

- Open **Services > Wake on LAN** and compare MAC addresses with the `WOLs` sheet.
- Add each missing entry with its sheet interface, MAC, and description; save and apply changes.

### `a_17_pfBlocker.py`

Enables pfBlockerNG where the GUI supports it, sets LAN/WAN interface selections, configures DNSBL/TLD and deny action, then forces an update and reload. It downloads a custom `chngDNSBL.php` helper through pfSense Diagnostics and schedules two cron commands that change its social block list by time of day.

Manual steps:

- Open **Firewall > pfBlockerNG > General**. If the controls exist, enable pfBlockerNG, select LAN inbound and the configured WAN interfaces outbound, enable state killing, and save.
- On **DNSBL**, enable DNSBL and TLD, select `Deny_Both`, and save. If the DNSBL category editor is available, select `unbound` for its first category and an hourly cron interval; save.
- On the **Update** page, run a forced update, then a forced reload of all lists.
- In **Diagnostics > Command Prompt**, fetch the custom `chngDNSBL.php` file from the fixed URL used in this script into `/usr/local/bin`. Confirm the command succeeded and review the downloaded file before executing it.
- In the **Cron** package, add the two `chngDNSBL.php Social_Block` jobs with the exact schedules and arguments shown in this script: `58 9-15 * * 1-6` and `58 0-8,16-23 * * *`.

### `a_18_limiters.py`

Creates upload and download bandwidth limiters for each configured WAN speed, plus source/destination address masked queues. It also creates a floating LAN match rule per WAN to select that gateway and its queues, then applies the limiter and rule changes.

Manual steps:

- Open **Firewall > Traffic Shaper > Limiters**. For each WAN name, create enabled `Upload_<name>` and `Download_<name>` limiters using `WANUploadSpeed` and `WANDownloadSpeed` (Mb or Kb as configured).
- Add `Upload_<name>_Queue` under the upload limiter with source address mask, and `Download_<name>_Queue` under the download limiter with destination address mask. Apply limiter changes.
- Open **Firewall > Rules > Floating** and add a `match` rule for each WAN: LAN interface, inbound direction, any protocol, LAN source, destination inverted from LAN, its WAN gateway, and the corresponding upload/download queues. Give it description `Limiter_<name>`, save, and apply.

### `a_19_fwAliasesRulesNAT.py`

Reads `aliases`, `fw_rules`, and `NATs` in that order. It creates aliases and their address entries, interface firewall rules with optional ports/gateway/limiters, and port forward NAT entries; it applies each group of changes. Under `reset_add`, it first deletes nondefault firewall rules, eligible NAT rules, and aliases.

Manual steps:

- Open **Firewall > Aliases**. For each `aliases` row, add the name, type, description, addresses or networks, and optional per-address descriptions. Save all additions and apply.
- Open **Firewall > Rules**. Process `fw_rules` from the last sheet row to the first; for each listed interface, add missing rules with the row's action, protocol, source/destination and inversion flags, ports, gateway, limiter queues, and description. Save and apply.
- Open **Firewall > NAT > Port Forward**. For each `NATs` row and interface, add a missing entry with its protocol, source/destination and ports, redirect IP/port, and description. Save and apply.
- If deliberately reproducing `reset_add`, first remove eligible existing firewall rules, NAT entries, and aliases as implemented by this module. Preserve default LAN allow rules and NAT entries marked `DO NOT EDIT`.

### `a_20_captivePortalZone.py`

Submits a captive portal zone with the configured name and description. It recognizes an “already exists” response so an existing zone does not stop the run.

Manual steps:

- Open **Services > Captive Portal > Zones** and look for `CaptivePortalZoneName`.
- If it is absent, add a zone with that name as both name and description, then save.

### `a_21_captivePortalMAC.py`

Reads `captiveportal_MACs` and adds missing MAC pass entries and descriptions for the configured captive portal zone. It applies changes. Under `reset_add`, it first deletes the zone's existing MAC entries.

Manual steps:

- Open the configured zone's **MACs** page under **Services > Captive Portal** and compare with `captiveportal_MACs`.
- Add each missing MAC and description, save, and apply changes.
- If deliberately reproducing `reset_add`, delete existing MAC entries for this zone first.

### `a_22_captivePortalIP.py`

Reads `captiveportal_ipaddrs` and adds missing allowed IP entries and descriptions to the configured portal zone. It applies changes. Under `reset_add`, it first deletes the zone's existing IP entries.

Manual steps:

- Open the configured zone's **Allowed IP Addresses** page under **Services > Captive Portal** and compare with `captiveportal_ipaddrs`.
- Add each missing IP address and description, save, and apply changes.
- If deliberately reproducing `reset_add`, delete existing allowed IP entries for this zone first.

### `a_23_captivePortalSettings.py`

Enables the captive portal on LAN, configures RADIUS/MAC authentication and accounting with the shared secret, and allows multiple logins. It enables vouchers, generates keys if absent, creates a roll of 50 one hour vouchers if absent, and schedules daily cleanup of RADIUS data counters.

Manual steps:

- Open the configured zone's **Captive Portal** settings. Enable it on LAN, enable the logout popup and multiple concurrent logins, and select `radmac` authentication.
- Enable RADIUS accounting and reauthentication with the FreeRADIUS stop/start accounting option; enter `CaptivePortalPassword` as the RADIUS MAC secret and choose `ietf` MAC format. Save.
- Open the zone's **Vouchers** settings, enable vouchers, generate public/private keys only if missing, and save.
- If the `Voucher Rolls (60 Minutes)` entry is absent, create one roll containing 50 vouchers valid for 60 minutes.
- In **Cron**, add the midnight daily cleanup command for `/var/log/radacct/datacounter/daily/*-octets-*` shown in the script.

### `a_24_dashboardSettings.py`

Navigates to the dashboard and reports whether its widget storage control exists. On the newer GUI it logs that legacy widget layout controls are unavailable. It makes no dashboard layout change.

Manual steps:

- Open the pfSense dashboard and confirm it loads.
- No layout edit is required; this file only checks for the older widget storage control.

### `a_25_installPowerRestore.py`

Uses pfSense Diagnostics to create the configured directories, fetch missing power restore INI/shell files, add a startup command to `/usr/local/etc/rc.d/powerrestore_run.sh`, set executable permissions, and substitute path/name placeholders. It adds a cron task that runs the shell script every 30 minutes.

Manual steps:

- Review the two fixed download URLs and the resulting files in this module. In **Diagnostics > Command Prompt**, create `HomeDirectory` and its configured logs/email subdirectories.
- Download the missing INI and shell script to `HomeDirectory`, convert line endings, and replace their placeholder names/paths with `INIFilename`, `ShellScriptName`, `HomeDirectory`, `LogsDirectory`, and `EmailDirectory`.
- Add `/usr/local/bin/bash <HomeDirectory>/<ShellScriptName>` to `/usr/local/etc/rc.d/powerrestore_run.sh` if absent, and make both shell files executable.
- In **Cron**, schedule that bash command every 30 minutes as `root` (`*/30 * * * *`).

### `a_26_vlanSegmentation.py`

Loads `vlan.ini`, checks for enabled VLANs, and validates them against existing LAN/WAN names and networks. For each enabled VLAN it creates or reuses the VLAN device, assigns an interface, sets address and optional DHCP, and adds configured/default firewall rules. It logs results and can attempt a best effort rollback of VLAN objects it created when an error occurs.

Manual steps:

- Check `vlan.ini` for enabled `[vlan_*]` sections and `[firewall_*]` rules. Confirm VLAN IDs, parent ports, names, IP/subnets, DHCP pools, and rules do not conflict with existing LAN/WAN networks.
- In **Interfaces > Assignments > VLANs**, create each missing VLAN on its configured parent interface and tag. In **Interfaces > Assignments**, assign the VLAN device to an OPT interface if it is not assigned.
- Edit the new interface: enable it, set its description and IPv4 address/subnet, and apply optional IPv6, gateway, MTU, and MSS values from the INI.
- On **Services > DHCP Server** for that interface, enable or disable DHCP and set the configured pool, DNS servers, and lease time.
- On **Firewall > Rules** for that interface, add the enabled custom rules plus selected default DHCP/DNS/Internet rules and any configured blocked network rules. Save and apply; verify rule order and reachability.

### `a_27_dhcpPxeBoot.py`

Loads `pxe.ini`. When enabled, it can install and configure `tftpd`, upload listed boot files, start/verify the service, and configure DHCP network boot fields and custom options for each enabled environment. It compares existing form values before saving, verifies the resulting settings, and logs per-environment results.

Manual steps:

- Check `[global]`, `[pxe_server]`, and enabled `[pxe_*]` sections in `pxe.ini`; verify the interface, next server, boot filenames, custom options, and any local `boot_files` paths.
- If server hosting is enabled, install `tftpd` from **System > Package Manager** when requested; in its package settings enable TFTP and set the bind IP and optional IPv4, block size, write, and logging settings. Upload listed boot files, then start and check `tftpd` in **Status > Services** if configured to do so.
- For each enabled PXE environment, open **Services > DHCP Server** for its interface. Set optional DHCP enable state, range, DNS, gateway, and lease times; set network boot to the configured state; set next server, BIOS/UEFI boot filenames, HTTP boot URL, root path, TFTP server, and custom DHCP options as supplied.
- Save and apply changes, reopen each page, and confirm the values persisted and the requested TFTP service is running.

### `a_28_vpnAutomation.py`

Loads `vpn.ini` and handles enabled OpenVPN peer to peer shared key definitions. It creates or updates each server's interface, port, tunnel/local/remote networks, crypto, DNS, and key settings; verifies the saved form; adds OpenVPN tunnel rules and optional WAN listener rules; then checks the OpenVPN status page.

Manual steps:

- Check enabled `[vpn_*]` sections in `vpn.ini` for the OpenVPN server name, listener interface/protocol/port, tunnel and local/remote networks, DNS, ciphers, key mode, and firewall rule options.
- In **VPN > OpenVPN > Servers**, add or edit each named server as peer to peer shared key with `tun` device. Set its enable/disable state, listener, tunnel networks, local/remote networks, optional limits/keepalive/DNS, compression/topology, ciphers/digest, and generated or supplied shared key. Save and reopen to verify.
- In **Firewall > Rules > OpenVPN**, add pass rules from the tunnel/remote networks to each configured local network. If `create_wan_rule=true`, add the configured listener port pass rule on the selected WAN interface.
- Open **Status > OpenVPN** to inspect server status and test connectivity/traffic with the remote peer.

### `pxe_config.py`

Defines PXE server, environment, and custom DHCP option data structures. It parses `pxe.ini` and validates fields such as interfaces, IPs, DHCP ranges, boot filenames, option numbers, TFTP package, and locally hosted boot server consistency. It does not open the GUI.

Manual steps:

- Review `pxe.ini` and check that enabled environments reference the intended interfaces and valid IP addresses/ranges.
- Confirm boot filenames and optional custom DHCP option numbers/values are valid, and that a locally hosted PXE next server matches the TFTP bind IP.
- No pfSense GUI change is made by this parser; follow `a_27_dhcpPxeBoot.py` to apply the checked values.

### `vlan_config.py`

Defines VLAN and firewall rule data structures. It parses `vlan.ini` and validates VLAN IDs, parent interfaces, addressing, subnet overlaps, DHCP pools, optional IPv6/MTU/MSS, and firewall rule references. It does not open the GUI.

Manual steps:

- Review enabled VLAN tags and parent ports in `vlan.ini`; ensure tags and interface names are unique.
- Check subnet overlap with LAN/WAN and other VLANs, DHCP pool placement, optional interface fields, and each firewall rule's referenced VLAN.
- No pfSense GUI change is made by this parser; follow `a_26_vlanSegmentation.py` to apply the checked values.

### `vpn_config.py`

Defines VPN data structures. It parses `vpn.ini` and validates supported VPN type/mode/protocol, listener ports, tunnel and local networks, DNS values, and shared key syntax. It does not open the GUI.

Manual steps:

- Review enabled VPN definitions in `vpn.ini`; check OpenVPN peer to peer shared key mode, unique names and listener ports, valid networks, DNS, and key material.
- Confirm local/tunnel networks do not overlap and that optional WAN exposure matches the desired access policy.
- No pfSense GUI change is made by this parser; follow `a_28_vpnAutomation.py` to apply the checked values.

## How the newer modules decide what to change

- `vlan_config.py` parses and validates `[vlan_*]` and `[firewall_*]` sections. Module 26 only runs VLAN work when at least one VLAN is enabled. It checks for existing VLANs/rules before creating them. With `rollback_on_failure=true`, its best effort rollback removes only VLAN objects created during that run; other changes may remain.
- `pxe_config.py` parses `[global]`, `[pxe_server]`, `[pxe_*]`, and `[pxe_option_*]` sections and validates DHCP/PXE inputs. Module 27 compares the current DHCP form with desired values and verifies them after save. Its `rollback_on_failure` setting controls whether an environment error raises immediately; it does **not** restore prior TFTP or DHCP settings.
- `vpn_config.py` parses `[global]` and `[vpn_*]` sections. Module 28 currently supports OpenVPN `p2p_shared_key`; it validates definitions, compares settings, verifies saved servers, and creates tunnel traffic rules. A WAN listener rule is added only when `create_wan_rule=true`. Its `rollback_on_failure` flag controls error propagation and does **not** undo prior VPN or rule changes.
- These three modules write rotating logs according to their INI settings (the default files are `vlan_segmentation.log`, `pxe_boot.log`, and `vpn_automation.log` beside `composite_run.py`).

## Run and verification sequence

1. Back up pfSense configuration and confirm that the initial LAN GUI, WAN assignments, and remote access path match the INI values. Check spreadsheet rows and all three newer module INIs. Set only the desired optional definitions to enabled.
2. Run `python composite_run.py` from `Current_Script` in a desktop session. Observe the console output and stop to diagnose the first exception; imports after the failed module will not run.
3. Check the pfSense GUI after the run: interface/gateway status and default route; DNS resolution; LAN/VLAN DHCP leases and static mappings; installed packages and services; firewall/NAT/limiter rules; RADIUS/captive portal login; pfBlockerNG updates; Dynamic DNS; PXE/TFTP boot; OpenVPN status/traffic; cron and power restore files. Inspect the three module logs for errors and compare against the intended INI/table inputs.
4. On a partial failure, inspect what was already saved before rerunning. Many modules skip entries based on existing GUI text or names, but not every module is fully idempotent; the run is not atomic. The default `actionTaken` is `update`. Changing it to `reset_add` activates deletion loops in several legacy table modules, including DNS overrides, DHCP mappings, RADIUS entries, captive portal entries, and firewall rules/NAT/aliases. Do not use that mode without reviewing its deletion scope.

## Important operational limits

- The code assumes a particular pfSense GUI layout, browser/Selenium behavior, and package availability. A selector or page change can stop the run partway through.
- The legacy modules use live GUI writes and sometimes check existence by page text; they can skip or duplicate an item if the text check is ambiguous. Verify the resulting pfSense configuration, especially policy ordering and NAT behavior.
- The script enables HTTP GUI access, SSH, and other security relevant settings; ensure those values match the site's management policy before deployment.
- Modules 17 and 25 fetch and run external files; treat their URLs and resulting scripts as part of the deployment inputs.
- No step in `libs` provisions a pfSense VM or hardware appliance, installs the base OS, or applies the separate `firewall_config` abstraction in the parent directory.
