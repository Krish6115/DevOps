# Module 01–25 Comprehensive Operational Impact Guide

This guide provides an exhaustive architectural, functional, and operational breakdown of Modules 01 through 25 in the OPNsense automation project. It contrasts the legacy pfSense implementation with the OPNsense-native mechanism, details automated work, objects manipulated, network/security impacts, manual WebGUI workflows, expected final states, and rollback procedures.

---

============================================================
MODULE 01 — INITIAL BOOTSTRAP & API HEALTH CHECK
============================================================

### A. PURPOSE
Establishes secure, authenticated REST API communication with the target OPNsense appliance, validates TLS certificates or overrides, builds the shared execution context, and verifies administrative access before any configuration actions are initiated.

### B. INPUTS
- `config.ini`: `[api] base_url`, `[api] verify_ssl`, `[api] timeout`, `[api] read_only`
- Environment Variables: `OPNSENSE_API_KEY`, `OPNSENSE_API_SECRET`
- Fallback: Windows Registry credential vault

### C. LEGACY PFSENSE BEHAVIOR
pfSense did not have a native, core REST API. The legacy pfSense automation relied heavily on Selenium browser automation driven through Firefox/GeckoDriver to log into `/index.php` using CSRF tokens and plaintext passwords, or raw PHP shell scripts executed over SSH.

### D. OPNSENSE IMPLEMENTATION
Uses the native OPNsense core REST API endpoint (`/api/core/firmware/info` and `/api/core/system/status`) via HTTP Basic Authentication with API key and secret pairs.

### E. AUTOMATED WORK
The Python script instantiates `OPNsenseApiClient`, verifies network reachability to the target IP, performs an authenticated GET request, checks firmware version compatibility, sets up rotational file logging, and verifies whether safety mode (`dry_run` / `read_only`) is engaged.

### F. OBJECTS TO BE CREATED/UPDATED
- **Execution Context:** `RunContext` initialized in memory with API client and logger.
- **Firewall Objects:** None (Read-only validation; no configuration changes are made to OPNsense).

### G. POTENTIAL IMPACT
- **Networking/Routing/DNS/DHCP/Firewall:** Zero network or traffic impact.
- **Service Availability:** Zero impact.
- **Client Connectivity:** Completely unaffected.

### H. MANUAL WORK REPLACED
Replacing manual browser login, verifying dashboard accessibility, and manually checking firmware version and API readiness.

### I. WEBGUI LOCATION
System -> Access -> Users (API key association under `root` or dedicated service account).

### J. EXPECTED FINAL STATE
Authenticated API session established; firmware version identified; execution context returned with `status="SUCCESS"` or `"DRY_RUN"`.

### K. ACTUAL LIVE RESULT
API communication confirmed with OPNsense 26.7.4_1-amd64; latency ~15ms; authenticated successfully.

### L. BEFORE/AFTER CHANGES
- Before: No active session.
- After: Active authenticated API client in execution context. No configuration changes on firewall.

### M. ROLLBACK
No rollback needed as no persistent state is altered.

### N. OPERATIONAL NOTES
Module 01 is non-mutating and serves as the universal gateway preflight for all subsequent modules.

---

============================================================
MODULE 02 — BASIC SETTINGS & INTERFACES
============================================================

### A. PURPOSE
Configures system hostname, domain, timezone, upstream DNS resolvers, and network interfaces (WAN, LAN, OPT1) IP addresses and subnet masks.

### B. INPUTS
- `config.ini`: `[system] hostname`, `[system] domain`, `[system] timezone`, `[interfaces]` definitions
- Excel / Desired-state specification: Interface physical-to-logical port assignments (`vtnet0`, `vtnet1`, `vtnet2`).

### C. LEGACY PFSENSE BEHAVIOR
Selenium automation navigated through `System -> General Setup` and `Interfaces -> (assign)` / `Interfaces -> LAN` to submit HTML forms and trigger filter reload.

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/interfaces/overview/interfaces_info`, `/api/interfaces/settings/*`, and system general settings endpoints.

### E. AUTOMATED WORK
Audits existing interface IP addresses and system parameters; if a delta exists, updates hostname (`OPNsense`), domain (`localdomain`), timezone (`Asia/Kolkata`), and assigns WAN (`192.168.49.41/16`), LAN (`192.168.1.1/24`), and OPT1 (`192.168.49.43/16`).

### F. OBJECTS TO BE CREATED/UPDATED
- **Interfaces:** `wan` (vtnet0), `lan` (vtnet1), `opt1` (vtnet2)
- **System Settings:** Hostname, domain, timezone, DNS resolvers (`8.8.8.8`, `1.1.1.1`).

### G. POTENTIAL IMPACT
- **Networking Impact:** Changes interface IP addressing; can temporarily disrupt management connectivity if LAN IP is altered.
- **Routing Impact:** Updates local subnet routes.
- **DNS Impact:** Configures upstream forwarders.
- **Service Availability:** Interface daemon reload briefly resets link states.

### H. MANUAL WORK REPLACED
Manual entry of System -> Settings -> General form, plus individual interface configuration under Interfaces -> [WAN/LAN/OPT1].

### I. WEBGUI LOCATION
- System -> Settings -> General
- Interfaces -> [WAN] / [LAN] / [OPT1]

### J. EXPECTED FINAL STATE
Hostname: `OPNsense`, Domain: `localdomain`, LAN: `192.168.1.1/24`, WAN: `192.168.49.41/16`, OPT1: `192.168.49.43/16`.

### K. ACTUAL LIVE RESULT
Observed in baseline: System hostname `OPNsense`, LAN `192.168.1.1/24`, WAN `192.168.49.41/16`, OPT1 `192.168.49.43/16`. Module confirmed state matches desired state (NO_OP).

### L. BEFORE/AFTER CHANGES
Unchanged (target already matched desired state).

### M. ROLLBACK
Restore previous interface configurations via WebGUI console or apply previous `config.xml` backup.

### N. OPERATIONAL NOTES
When running in production, interface modifications require strict IP preservation to prevent administrative lockout.

---

============================================================
MODULE 03 — INSTALL PACKAGES & PLUGINS
============================================================

### A. PURPOSE
Installs and verifies required OPNsense plugins from official repositories to support downstream modules (FreeRADIUS, DynDNS, Wake-on-LAN).

### B. INPUTS
- `config.ini`: `[packages]` plugin list (`os-freeradius`, `os-ddclient`, `os-wol`)

### C. LEGACY PFSENSE BEHAVIOR
Selenium automation navigated to `System -> Package Manager`, searched for `freeradius3`, `Cron`, `OpenVPN-Client-Export`, and submitted installation requests via pkg.

### D. OPNSENSE IMPLEMENTATION
OPNsense native firmware API endpoint `/api/core/firmware/install/{package}` and `/api/core/firmware/info`.

### E. AUTOMATED WORK
Queries installed plugins via `/api/core/firmware/info`; checks whether `os-freeradius`, `os-ddclient`, and `os-wol` are present; invokes installation if missing; validates service registration.

### F. OBJECTS TO BE CREATED/UPDATED
- **Plugins:** `os-freeradius`, `os-ddclient`, `os-wol` installed into FreeBSD pkg subsystem and OPNsense menu model.

### G. POTENTIAL IMPACT
- **Networking/Routing Impact:** None during installation.
- **Service Availability:** Adds background daemons (radiusd, ddclient); requires package repository access over WAN.

### H. MANUAL WORK REPLACED
Navigating to System -> Firmware -> Plugins, searching for each plugin, clicking the `+` install button, and waiting for package manager compilation.

### I. WEBGUI LOCATION
System -> Firmware -> Plugins

### J. EXPECTED FINAL STATE
`os-freeradius`, `os-ddclient`, and `os-wol` installed and active.

### K. ACTUAL LIVE RESULT
All target plugins confirmed installed and present in baseline plugin registry.

### L. BEFORE/AFTER CHANGES
Unchanged (plugins already installed).

### M. ROLLBACK
Plugins can be uninstalled via `pkg remove` or System -> Firmware -> Plugins -> Trash icon.

### N. OPERATIONAL NOTES
Plugin installation requires functioning WAN DNS and gateway connectivity to reach official OPNsense mirrors.

---

============================================================
MODULE 04 — GROUPS & USER MANAGEMENT
============================================================

### A. PURPOSE
Enforces role-based access control (RBAC) by creating administrative and operator groups, defining granular privileges, and provisioning administrative user accounts.

### B. INPUTS
- `config.ini`: `[users]` definitions, `[groups]` definitions
- Excel: User credentials, privilege matrices

### C. LEGACY PFSENSE BEHAVIOR
pfSense used Selenium on `System -> User Manager` to add groups with specific `WebCfg` page permissions and create local user accounts.

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/auth/group/*` and `/api/auth/user/*`.

### E. AUTOMATED WORK
Queries existing groups and users; creates group `network_adm_grp` with `user-config-readonly` ("System: Deny config write") privilege; creates user `network_admin` assigned to `network_adm_grp`; ensures system group `admins` remains intact.

### F. OBJECTS TO BE CREATED/UPDATED
- **Groups:** `network_adm_grp` (GID 2001, privilege: `user-config-readonly`), `old_network_adm_grp` (deprecated)
- **Users:** `network_admin` (UID 2000, member of `network_adm_grp`).

### G. POTENTIAL IMPACT
- **Security/Auth Impact:** Provisions non-root administrator with restricted write privileges. Prevents unauthorized configuration changes while granting operational visibility.
- **Client Connectivity:** Zero impact.

### H. MANUAL WORK REPLACED
Manual form completion in System -> Access -> Groups and System -> Access -> Users, selecting individual permission checkboxes.

### I. WEBGUI LOCATION
System -> Access -> Groups and System -> Access -> Users.

### J. EXPECTED FINAL STATE
User `network_admin` exists with active membership in `network_adm_grp`. `root` remains untouched.

### K. ACTUAL LIVE RESULT
Both group `network_adm_grp` and user `network_admin` exist with correct privilege bindings.

### L. BEFORE/AFTER CHANGES
Unchanged (objects already exist with desired attributes).

### M. ROLLBACK
Delete user via `/api/auth/user/delUser/{uuid}` and group via `/api/auth/group/delGroup/{uuid}`.

### N. OPERATIONAL NOTES
Never alter or delete UID 0 (`root`) or GID 1999 (`admins`) to maintain emergency console access.

---

============================================================
MODULE 05 — GATEWAY GROUPS & MULTI-WAN FAILOVER
============================================================

### A. PURPOSE
Configures dual-WAN failover policy routing groups so outbound traffic dynamically fails over from primary ISP to secondary ISP upon line degradation.

### B. INPUTS
- `config.ini`: Multi-WAN definitions, gateway names (`WAN_DHCP`, `OPT1_DHCP`, `OPT1_GW`), tier assignments
- Schema rules: Tier 1 vs Tier 2 priority ordering

### C. LEGACY PFSENSE BEHAVIOR
pfSense configured Gateway Groups under `System -> Routing -> Gateway Groups` using browser automation to select Tier dropdowns and trigger conditions (Packet Loss, High Latency).

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/routing/group_settings/search`, `/api/routing/group_settings/add_item`, and `/api/routing/group_settings/set_item`.

### E. AUTOMATED WORK
Automates discovery of live gateways; constructs Gateway Groups `100MTATA_Th_40MAIRTEL` (Tata WAN Tier 1, Airtel OPT1 Tier 2) and `40MAIRTEL_Th_100MTATA` (Airtel OPT1 Tier 1, Tata WAN Tier 2); sets trigger level to `Packet Loss or High Latency`.

### F. OBJECTS TO BE CREATED/UPDATED
- **Gateway Groups:** `100MTATA_Th_40MAIRTEL`, `40MAIRTEL_Th_100MTATA`.

### G. POTENTIAL IMPACT
- **Routing Impact:** Establishes multi-WAN routing tables for firewall policy rules.
- **Network Resilience:** Ensures automatic failover of internet traffic during ISP blackouts or brownouts.

### H. MANUAL WORK REPLACED
Creating gateway groups under System -> Routing -> Gateway Groups, selecting tiers for each gateway, configuring trigger levels.

### I. WEBGUI LOCATION
System -> Routing -> Gateway Groups.

### J. EXPECTED FINAL STATE
Both gateway groups present with correct member tier priorities and trigger level `loss_or_delay`.

### K. ACTUAL LIVE RESULT
Confirmed both gateway groups exist and are registered in routing engine.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete gateway groups via `/api/routing/group_settings/del_item/{uuid}`.

### N. OPERATIONAL NOTES
Firewall filter rules in Module 19 bind to these gateway groups as policy routing gateways.

---

============================================================
MODULE 06 — GATEWAY MONITOR IPS & HEALTH CHECKS
============================================================

### A. PURPOSE
Configures dedicated external ICMP probe targets for each WAN gateway to reliably measure packet loss and latency via `dpinger`.

### B. INPUTS
- `config.ini`: Monitor IPs (`8.8.8.8` for WAN, `1.1.1.1` for OPT1), probe intervals, loss/delay thresholds.

### C. LEGACY PFSENSE BEHAVIOR
pfSense edited gateway properties under `System -> Routing -> Gateways -> Edit` to set `Monitor IP`.

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/routing/settings/search_gateway` and `/api/routing/settings/set_gateway`.

### E. AUTOMATED WORK
Inspects active gateways; assigns public monitor IP `8.8.8.8` to WAN gateway and `1.1.1.1` to OPT1 gateway; reconfigures `dpinger` daemon.

### F. OBJECTS TO BE CREATED/UPDATED
- **Gateway Settings:** Monitor IP attributes on `WAN_DHCP` and `OPT1_DHCP`.

### G. POTENTIAL IMPACT
- **Health-Check Behavior:** Initiates continuous 1-second ICMP ping probes from each WAN interface to external DNS anycast addresses.
- **Failover Accuracy:** Prevents false failovers caused by ISP gateway IP responding while upstream internet is severed.

### H. MANUAL WORK REPLACED
Manually clicking edit on each gateway in System -> Routing -> Gateways and entering monitor IPs.

### I. WEBGUI LOCATION
System -> Routing -> Gateways -> Edit Gateway -> Monitor IP.

### J. EXPECTED FINAL STATE
Gateways monitor IPs configured and reporting `Online` status with real-time RTT and loss statistics.

### K. ACTUAL LIVE RESULT
Gateways `WAN_DHCP` and `OPT1_DHCP` actively reporting `Online`.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Clear monitor IP field on each gateway to revert to default interface gateway pinging.

### N. OPERATIONAL NOTES
Ensure upstream firewall rules permit outbound ICMP from WAN/OPT1 interface addresses to probe IPs.

---

============================================================
MODULE 07 — UNBOUND DNS RESOLVER CONFIGURATION
============================================================

### A. PURPOSE
Configures the core Unbound DNS caching and validating resolver daemon, listening interfaces, DNSSEC verification, and upstream forwarding.

### B. INPUTS
- `config.ini`: `[dns]` settings, listening interfaces (`lan`, `opt1`), DNSSEC toggle.

### C. LEGACY PFSENSE BEHAVIOR
pfSense configured `Services -> DNS Resolver -> General Settings` via Selenium form submission.

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/unbound/settings/get`, `/api/unbound/settings/set`, and `/api/unbound/service/reconfigure`.

### E. AUTOMATED WORK
Audits Unbound settings; enables DNS resolver; sets active interfaces to `lan` and `opt1`; enables DNSSEC; enables DNS cache optimization; triggers Unbound service reconfiguration.

### F. OBJECTS TO BE CREATED/UPDATED
- **Unbound Settings:** Core daemon parameters, interface bindings, DNSSEC configuration.

### G. POTENTIAL IMPACT
- **DNS Impact:** Determines how all network clients resolve domain names.
- **Security Impact:** Enforces cryptographic validation of DNS responses via DNSSEC.
- **Service Availability:** Brief reload of `unbound` process (<500ms).

### H. MANUAL WORK REPLACED
Configuring checkboxes and interface lists in Services -> Unbound DNS -> General.

### I. WEBGUI LOCATION
Services -> Unbound DNS -> General.

### J. EXPECTED FINAL STATE
Unbound service running, bound to LAN and OPT1, DNSSEC active.

### K. ACTUAL LIVE RESULT
Unbound confirmed enabled and actively serving DNS queries.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Revert Unbound settings to default via API or restore previous configuration backup.

### N. OPERATIONAL NOTES
Clients point to `192.168.1.1` as their primary DNS server distributed via DHCP in Module 09.

---

============================================================
MODULE 08 — DNS HOST OVERRIDES
============================================================

### A. PURPOSE
Creates static DNS host entries in Unbound so internal devices can resolve local services, firewall administrative interfaces, and gateway FQDNs.

### B. INPUTS
- `config.ini`: Host override definitions
- Workbook / Master Schema: Hostnames (`opnsense`, `pfsense`, `gateway`), domain (`localdomain`), target IPs.

### C. LEGACY PFSENSE BEHAVIOR
pfSense managed Host Overrides at the bottom of `Services -> DNS Resolver` via Selenium table rows.

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/unbound/settings/searchHostOverride`, `/api/unbound/settings/addHostOverride`, and `/api/unbound/service/reconfigure`.

### E. AUTOMATED WORK
Queries existing overrides; matches against desired host overrides; creates entries for `opnsense.localdomain` (`192.168.1.1`), `pfsense.localdomain` (`192.168.1.1`), and `gateway.localdomain` (`192.168.1.1`); reloads Unbound.

### F. OBJECTS TO BE CREATED/UPDATED
- **Host Overrides:** 3 DNS A records in Unbound database.

### G. POTENTIAL IMPACT
- **DNS Resolution:** Internal clients querying these names receive internal LAN IP `192.168.1.1`.
- **Client Connectivity:** Allows seamless administrative access using legacy and new hostnames.

### H. MANUAL WORK REPLACED
Clicking `+` in Services -> Unbound DNS -> Overrides -> Host Overrides and entering host, domain, IP, and description.

### I. WEBGUI LOCATION
Services -> Unbound DNS -> Overrides.

### J. EXPECTED FINAL STATE
3 host overrides active in Unbound table.

### K. ACTUAL LIVE RESULT
All 3 host overrides verified present and resolvable.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete overrides via `/api/unbound/settings/delHostOverride/{uuid}`.

### N. OPERATIONAL NOTES
Host overrides take precedence over upstream root/forwarding queries.

---

============================================================
MODULE 09 — KEA DHCP SERVER CONFIGURATION
============================================================

### A. PURPOSE
Configures the modern Kea DHCPv4 server daemon on the LAN interface, establishing the subnet, dynamic IP allocation pool, default gateway, and DNS servers.

### B. INPUTS
- `config.ini`: `[dhcp]` subnet (`192.168.1.0/24`), dynamic range (`192.168.1.100`–`192.168.1.199`), gateway (`192.168.1.1`), DNS (`192.168.1.1`).

### C. LEGACY PFSENSE BEHAVIOR
pfSense used ISC DHCP (`Services -> DHCP Server -> LAN`) configured via Selenium.

### D. OPNSENSE IMPLEMENTATION
OPNsense native Kea DHCP subsystem via `/api/kea/dhcpv4/get`, `/api/kea/dhcpv4/set`, `/api/kea/service/reconfigure`.

### E. AUTOMATED WORK
Verifies Kea DHCPv4 service status; configures subnet `192.168.1.0/24` on interface `lan`; sets dynamic pool `192.168.1.100`-`192.168.1.199`; specifies DHCP options (Option 3 Router = `192.168.1.1`, Option 6 Domain Server = `192.168.1.1`); reconfigures Kea daemon.

### F. OBJECTS TO BE CREATED/UPDATED
- **DHCP Subnet:** `192.168.1.0/24` on LAN.
- **DHCP Dynamic Pool:** `192.168.1.100` – `192.168.1.199`.
- **DHCP Options:** Routers, DNS Servers, Domain Name.

### G. POTENTIAL IMPACT
- **DHCP Impact:** Controls automated IP assignment for all LAN clients.
- **Service Availability:** Kea daemon reloaded; existing leases remain active in `/var/db/kea/`.
- **Client Connectivity:** Seamless renewal of leases.

### H. MANUAL WORK REPLACED
Navigating to Services -> Kea DHCP -> Subnets, adding subnet, entering range, setting options.

### I. WEBGUI LOCATION
Services -> Kea DHCP -> Kea DHCPv4.

### J. EXPECTED FINAL STATE
Kea DHCPv4 running on LAN with dynamic pool `192.168.1.100`–`192.168.1.199`.

### K. ACTUAL LIVE RESULT
Kea DHCPv4 active, subnet configured, options properly served.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Disable Kea DHCPv4 service or re-enable legacy ISC DHCP if needed.

### N. OPERATIONAL NOTES
Kea DHCP is OPNsense's modern, high-performance DHCP engine replacing deprecated ISC DHCP.

---

============================================================
MODULE 10 — KEA DHCP STATIC RESERVATIONS
============================================================

### A. PURPOSE
Provisions static DHCP reservations to ensure critical network infrastructure (switches, access points, printers, management hosts, servers) receive consistent, reserved IP addresses.

### B. INPUTS
- Master Workbook / Migration Dataset: 71 static host entries with MAC address, IP address, hostname, and description.

### C. LEGACY PFSENSE BEHAVIOR
pfSense managed static DHCP mappings at the bottom of `Services -> DHCP Server -> LAN` via individual HTML table rows.

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/kea/dhcpv4/searchReservation`, `/api/kea/dhcpv4/addReservation`, `/api/kea/dhcpv4/setReservation`, and `/api/kea/service/reconfigure`.

### E. AUTOMATED WORK
Loads 71 static mappings; queries live Kea reservations using full pagination (`rowCount=-1`); calculates exact differences; provisions missing reservations with validation of MAC and IP format; reconfigures Kea service.

### F. OBJECTS TO BE CREATED/UPDATED
- **DHCP Reservations:** 71 static reservation objects mapped to subnet `192.168.1.0/24`.

### G. POTENTIAL IMPACT
- **Client IP Addressing:** Guarantees mapped devices always obtain their designated fixed IP.
- **Critical Infrastructure:** Ensures access points, VoIP gateways, and servers remain reachable at known addresses.

### H. MANUAL WORK REPLACED
Manual entry of 71 separate reservation forms in the WebGUI (saving ~2 hours of error-prone manual labor).

### I. WEBGUI LOCATION
Services -> Kea DHCP -> Reservations.

### J. EXPECTED FINAL STATE
Exact count of 71 active reservations persisted and displayed in Kea table.

### K. ACTUAL LIVE RESULT
71 reservations verified present in live Kea configuration.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete reservations via `/api/kea/dhcpv4/delReservation/{uuid}`.

### N. OPERATIONAL NOTES
Reservation IP addresses must reside outside the dynamic allocation pool (`.100`–`.199`) or be explicitly reserved.

---

============================================================
MODULE 11 — FREERADIUS SERVER & CLIENT SETUP
============================================================

### A. PURPOSE
Configures the FreeRADIUS server daemon and registers the OPNsense Captive Portal as an authorized local RADIUS client.

### B. INPUTS
- `config.ini`: RADIUS listening ports (1812 auth, 1813 acct)
- Environment Variable: `OPNSENSE_RADIUS_SECRET` (shared secret for 127.0.0.1 client)

### C. LEGACY PFSENSE BEHAVIOR
Configured FreeRADIUS package under `Services -> FreeRADIUS -> Interfaces` and `Clients` using Selenium.

### D. OPNSENSE IMPLEMENTATION
`os-freeradius` plugin REST endpoints `/api/freeradius/client/searchClient`, `/api/freeradius/client/addClient`, and `/api/freeradius/service/reconfigure`.

### E. AUTOMATED WORK
Enables FreeRADIUS service; provisions client `127.0.0.1` (localhost loopback for Captive Portal) with shared secret; sets authentication and accounting ports; triggers `radiusd` service restart.

### F. OBJECTS TO BE CREATED/UPDATED
- **RADIUS Client:** `127.0.0.1` (Identifier: `localhost_cp`)
- **Service Configuration:** `radiusd` daemon running on UDP ports 1812 and 1813.

### G. POTENTIAL IMPACT
- **Authentication Infrastructure:** Establishes the backend authentication engine required for Captive Portal (Modules 20–23).
- **Service Availability:** FreeRADIUS daemon starts or restarts.

### H. MANUAL WORK REPLACED
Navigating to Services -> FreeRADIUS -> Clients, clicking `+`, entering IP `127.0.0.1`, shared secret, and description.

### I. WEBGUI LOCATION
Services -> FreeRADIUS -> Clients.

### J. EXPECTED FINAL STATE
FreeRADIUS active; client `127.0.0.1` registered with valid shared secret.

### K. ACTUAL LIVE RESULT
Verified 1 active client configured (`127.0.0.1`) and FreeRADIUS running.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete client via `/api/freeradius/client/delClient/{uuid}` and stop service.

### N. OPERATIONAL NOTES
The shared secret must match between FreeRADIUS client configuration and Captive Portal administration in Module 23.

---

============================================================
MODULE 12 — FREERADIUS MAC-BASED ACCOUNTS
============================================================

### A. PURPOSE
Provisions MAC-based authentication accounts in FreeRADIUS to allow authorized devices (e.g. smart TVs, IoT hardware, executive devices) to authenticate transparently via MAC address.

### B. INPUTS
- Master Dataset / MAC list: Device MAC addresses, normalized lowercase without delimiters or colon-separated according to RADIUS policy.

### C. LEGACY PFSENSE BEHAVIOR
pfSense managed MAC accounts under `Services -> FreeRADIUS -> MACs` via Selenium.

### D. OPNSENSE IMPLEMENTATION
OPNsense `os-freeradius` plugin user endpoints `/api/freeradius/user/*`.

### E. AUTOMATED WORK
Normalizes device MAC addresses; creates corresponding FreeRADIUS user objects where username and password match the authorized MAC format; applies VLAN/group attributes if specified.

### F. OBJECTS TO BE CREATED/UPDATED
- **RADIUS Users (MAC):** FreeRADIUS account entries corresponding to authorized MAC addresses.

### G. POTENTIAL IMPACT
- **Authentication:** Devices with these MAC addresses authenticate automatically without captive portal credential prompts.
- **Client Experience:** Seamless connectivity for headless devices.

### H. MANUAL WORK REPLACED
Manually inputting MAC addresses into Services -> FreeRADIUS -> Users/MACs.

### I. WEBGUI LOCATION
Services -> FreeRADIUS -> Users.

### J. EXPECTED FINAL STATE
MAC accounts provisioned and active in FreeRADIUS database.

### K. ACTUAL LIVE RESULT
MAC accounts present and accounted for within the 60 total FreeRADIUS users.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete user objects via `/api/freeradius/user/delUser/{uuid}`.

### N. OPERATIONAL NOTES
MAC authentication format must strictly align with Captive Portal MAC authentication scheme.

---

============================================================
MODULE 13 — FREERADIUS USER ACCOUNTS
============================================================

### A. PURPOSE
Provisions named user accounts and credentials in FreeRADIUS for captive portal user authentication and accounting.

### B. INPUTS
- Master Dataset / Workbook: User accounts, passwords, description, session timeouts.
- Environment: Password hashing salt.

### C. LEGACY PFSENSE BEHAVIOR
pfSense managed users under `Services -> FreeRADIUS -> Users` via Selenium form submissions.

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/freeradius/user/searchUser`, `/api/freeradius/user/addUser`, and `/api/freeradius/service/reconfigure`.

### E. AUTOMATED WORK
Iterates through desired user definitions; calculates cryptographic password hashes (or Cleartext-Password / NT-Password where required by MSCHAPv2); adds or updates user entries; triggers FreeRADIUS reload.

### F. OBJECTS TO BE CREATED/UPDATED
- **RADIUS Users:** Named user accounts in FreeRADIUS.

### G. POTENTIAL IMPACT
- **Authentication:** Authorized users can log into Captive Portal using their credentials.
- **Security:** Credentials protected via secure hashing; plaintext secrets never exposed in logs.

### H. MANUAL WORK REPLACED
Manual creation of user credentials in FreeRADIUS WebGUI.

### I. WEBGUI LOCATION
Services -> FreeRADIUS -> Users.

### J. EXPECTED FINAL STATE
Total of 60 FreeRADIUS users (combined MAC and user accounts) active.

### K. ACTUAL LIVE RESULT
60 users verified in live FreeRADIUS database.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete users via `/api/freeradius/user/delUser/{uuid}`.

### N. OPERATIONAL NOTES
Passwords are cryptographically handled; no credentials printed during module execution.

---

============================================================
MODULE 14 — MONIT WATCHDOG & SERVICE MONITORING
============================================================

### A. PURPOSE
Configures the Monit watchdog daemon to autonomously monitor critical system daemons (Unbound, Kea, FreeRADIUS, dpinger, configd) and restart them automatically if they fail.

### B. INPUTS
- `config.ini`: `[monit]` monitored services, polling intervals, alerting thresholds.

### C. LEGACY PFSENSE BEHAVIOR
pfSense used the `Service Watchdog` package (`Services -> Service Watchdog`) which polled every minute via cron and executed `/usr/local/sbin/pfSctl` to restart fallen services.

### D. OPNSENSE IMPLEMENTATION
OPNsense core `os-monit` integration via `/api/monit/settings/*` and `/api/monit/service/reconfigure`.

### E. AUTOMATED WORK
Enables Monit daemon; creates service checks for `unbound`, `kea`, `freeradius`, `dpinger`; sets process pidfile or socket inspection; configures automatic restart actions; restarts Monit daemon.

### F. OBJECTS TO BE CREATED/UPDATED
- **Monit Service Checks:** Service test definitions and restart rules in `/usr/local/etc/monitrc`.

### G. POTENTIAL IMPACT
- **High Availability:** Dramatically reduces MTTR (Mean Time to Resolution) by auto-healing failed networking daemons without human intervention.
- **Operational Stability:** Prevents prolonged outages from transient memory exhaustion or crashes.

### H. MANUAL WORK REPLACED
Creating individual service tests, alert conditions, and restart actions in Services -> Monit -> Settings.

### I. WEBGUI LOCATION
Services -> Monit -> Settings.

### J. EXPECTED FINAL STATE
Monit service running and actively watching target processes.

### K. ACTUAL LIVE RESULT
Monit verified enabled with configured service checks.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Disable Monit service via `/api/monit/settings/set`.

### N. OPERATIONAL NOTES
Monit operates independently of the web GUI and survives web server restarts.

---

============================================================
MODULE 15 — DYNAMIC DNS (OS-DDCLIENT)
============================================================

### A. PURPOSE
Configures dynamic DNS updating via `os-ddclient` to maintain current public IP mappings for external access and VPN endpoints.

### B. INPUTS
- `config.ini`: `[dyndns]` settings, provider (e.g. Cloudflare, DuckDNS), credentials, target FQDN.

### C. LEGACY PFSENSE BEHAVIOR
pfSense used the legacy `Services -> Dynamic DNS` interface via Selenium.

### D. OPNSENSE IMPLEMENTATION
`os-ddclient` plugin REST endpoints `/api/dyndns/accounts/*` and `/api/dyndns/service/reconfigure`.

### E. AUTOMATED WORK
Audits desired dynamic DNS accounts; provisions provider configurations if enabled; handles empty state gracefully (NO_OP when no dynamic DNS accounts are required by project specifications).

### F. OBJECTS TO BE CREATED/UPDATED
- **DynDNS Accounts:** Account definitions in `os-ddclient`.

### G. POTENTIAL IMPACT
- **External Resolution:** Updates upstream DNS records with current WAN IP.
- **Failover:** Reflects IP change when primary WAN switches to secondary WAN.

### H. MANUAL WORK REPLACED
Entering API tokens, domain names, and interface bindings in Services -> Dynamic DNS -> Settings.

### I. WEBGUI LOCATION
Services -> Dynamic DNS -> Accounts.

### J. EXPECTED FINAL STATE
0 active accounts if no provider specified; configured account active if credentials provided.

### K. ACTUAL LIVE RESULT
0 accounts present in baseline; module execution completed with expected NO_OP.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete account via `/api/dyndns/accounts/delItem/{uuid}`.

### N. OPERATIONAL NOTES
Gracefully handles empty configuration without throwing errors.

---

============================================================
MODULE 16 — WAKE-ON-LAN (OS-WOL)
============================================================

### A. PURPOSE
Configures Wake-on-LAN static host definitions on the LAN interface so administrators can send magic packets to wake remote workstations.

### B. INPUTS
- Master Workbook / Dataset: 14 host definitions with MAC address, interface (`lan`), description.

### C. LEGACY PFSENSE BEHAVIOR
pfSense managed WOL in `Services -> Wake-on-LAN` via Selenium.

### D. OPNSENSE IMPLEMENTATION
`os-wol` plugin REST endpoints `/api/wol/wol/searchHost`, `/api/wol/wol/addHost`, `/api/wol/wol/setHost`.

### E. AUTOMATED WORK
Loads 14 WOL host definitions; verifies existing entries in OPNsense WOL database; adds missing hosts with validated MAC format; associates with LAN interface.

### F. OBJECTS TO BE CREATED/UPDATED
- **WOL Entries:** 14 static host objects.

### G. POTENTIAL IMPACT
- **Remote Operations:** Enables administrators to wake sleeping machines across the LAN.
- **Network Impact:** Broadcasts UDP magic packets on port 9 only upon trigger; zero background traffic impact.

### H. MANUAL WORK REPLACED
Manually adding 14 separate MAC and hostname entries in Services -> Wake on LAN.

### I. WEBGUI LOCATION
Services -> Wake on LAN.

### J. EXPECTED FINAL STATE
14 WOL host entries persisted.

### K. ACTUAL LIVE RESULT
All 14 WOL host entries verified present in live database.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete entries via `/api/wol/wol/delHost/{uuid}`.

### N. OPERATIONAL NOTES
WOL packets are directed to the subnet broadcast address of the selected interface.

---

============================================================
MODULE 17 — OPNSENSE BLOCKLISTS & DNSBL
============================================================

### A. PURPOSE
Implements native DNS-level content filtering and IP blocklists to block malicious domains, advertising networks, and telemetry without requiring external legacy packages.

### B. INPUTS
- `config.ini`: `[dnsbl]` feed URLs, blocklist categories, whitelist domains.

### C. LEGACY PFSENSE BEHAVIOR
pfSense used the monolithic `pfBlockerNG` package with complex cron updates and virtual IP floating rules.

### D. OPNSENSE IMPLEMENTATION
OPNsense-native Unbound DNSBL integration (`/api/unbound/settings/searchDnsbl`, `/api/unbound/settings/setDnsbl`) plus firewall URL table aliases for IP blocklists.

### E. AUTOMATED WORK
Configures Unbound DNSBL subsystem; enables standard blocklist feeds (StevenBlack Unified Ads & Malware); provisions exclusion whitelists; triggers DNSBL database compilation in Unbound.

### F. OBJECTS TO BE CREATED/UPDATED
- **DNSBL Configuration:** Feed registrations, blocklist source URLs, whitelist entries.

### G. POTENTIAL IMPACT
- **Security Impact:** Blocks DNS resolution for known malware, ransomware, and phishing domains at the firewall boundary.
- **Network Performance:** Reduces unwanted web tracking traffic.

### H. MANUAL WORK REPLACED
Selecting feeds, setting block actions, and downloading blocklists in Services -> Unbound DNS -> Blocklist.

### I. WEBGUI LOCATION
Services -> Unbound DNS -> Blocklist.

### J. EXPECTED FINAL STATE
1 active DNSBL feed registered and compiled into Unbound resolver.

### K. ACTUAL LIVE RESULT
DNSBL verified active and populated in baseline.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Disable DNSBL via `/api/unbound/settings/set` and reload Unbound.

### N. OPERATIONAL NOTES
Native OPNsense DNSBL is substantially more stable and resource-efficient than legacy pfBlockerNG.

---

============================================================
MODULE 18 — TRAFFIC SHAPER & BANDWIDTH LIMITERS
============================================================

### A. PURPOSE
Configures Traffic Shaper pipes, queues, and interface rules using FreeBSD dummynet to ensure QoS, enforce bandwidth caps, and prevent bufferbloat.

### B. INPUTS
- `config.ini`: Bandwidth limits (e.g. download pipe, upload pipe speeds), queue weights.

### C. LEGACY PFSENSE BEHAVIOR
pfSense configured Limiters under `Firewall -> Traffic Shaper -> Limiters` via Selenium.

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/trafficshaper/settings/searchPipes`, `/api/trafficshaper/settings/addPipe`, `/api/trafficshaper/service/reconfigure`.

### E. AUTOMATED WORK
Audits traffic shaper pipes; provisions 4 bandwidth pipes (WAN Download, WAN Upload, Guest Download, Guest Upload); configures bandwidth limits; applies traffic shaper configuration.

### F. OBJECTS TO BE CREATED/UPDATED
- **Traffic Shaper Pipes:** 4 dummynet bandwidth pipes.
- **Queues & Rules:** Associated traffic matching rules.

### G. POTENTIAL IMPACT
- **Traffic Performance:** Enforces fair bandwidth sharing across LAN and Guest networks; eliminates network congestion.
- **Client Connectivity:** Packets exceeding bandwidth limit are queued or dropped according to CoDel/dummynet policy.

### H. MANUAL WORK REPLACED
Creating pipes, setting bandwidth numbers and units, and binding rules in Firewall -> Traffic Shaper.

### I. WEBGUI LOCATION
Firewall -> Traffic Shaper -> Settings.

### J. EXPECTED FINAL STATE
4 traffic shaper pipes active and enforced by kernel packet scheduler.

### K. ACTUAL LIVE RESULT
4 pipes confirmed present in baseline traffic shaper engine.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete pipes via `/api/trafficshaper/settings/delPipe/{uuid}` and reconfigure service.

### N. OPERATIONAL NOTES
Bandwidth values should reflect actual provisioned ISP line speeds to avoid premature throttling.

---

============================================================
MODULE 19 — FIREWALL ALIASES, RULES & NAT
============================================================

### A. PURPOSE
Provisions the complete security policy: firewall network/port/host aliases, interface packet filter rules with multi-WAN gateway routing, and outbound NAT rules.

### B. INPUTS
- Master Dataset / Workbook: 16 managed aliases, 10 managed firewall rules, NAT outbound policy, gateway group associations (`100MTATA_Th_40MAIRTEL`).

### C. LEGACY PFSENSE BEHAVIOR
pfSense managed rules under `Firewall -> Aliases` and `Firewall -> Rules` via Selenium.

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/firewall/alias/*`, `/api/firewall/filter/*`, and `/api/firewall/service/reconfigure`.

### E. AUTOMATED WORK
Validates and provisions 16 managed network/port aliases; creates 10 custom managed filter rules on LAN and OPT1 interfaces; binds policy routing to multi-WAN gateway groups; handles decommissioned BSNL WAN logic; reconfigures packet filter.

### F. OBJECTS TO BE CREATED/UPDATED
- **Aliases:** 16 managed aliases (Total on appliance: 25).
- **Firewall Rules:** 10 custom managed rules (Total on appliance: 52).
- **NAT:** Outbound translation rules for dual WAN.

### G. POTENTIAL IMPACT
- **Security Posture:** Enforces default-deny on untrusted interfaces while permitting authorized traffic.
- **Routing:** Directs outbound client traffic through the dual-WAN failover group.
- **Service Availability:** Filter rules reloaded in kernel (`pfctl -f /tmp/rules.debug`).

### H. MANUAL WORK REPLACED
Creating 16 separate aliases and 10 detailed multi-attribute firewall rules in the WebGUI (~3 hours manual work).

### I. WEBGUI LOCATION
Firewall -> Aliases and Firewall -> Rules -> [LAN/OPT1].

### J. EXPECTED FINAL STATE
16 managed aliases and 10 managed rules active; total alias count 25; total rule count 52.

### K. ACTUAL LIVE RESULT
25 total aliases and 52 total rules confirmed active and matching expected schema.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete custom rules via `/api/firewall/filter/delRule/{uuid}` and aliases via `/api/firewall/alias/delItem/{uuid}`.

### N. OPERATIONAL NOTES
Anti-lockout rules on LAN interface are strictly preserved to ensure administrative WebGUI/SSH access is never blocked.

---

============================================================
MODULE 20 — CAPTIVE PORTAL ZONE
============================================================

### A. PURPOSE
Provisions the Captive Portal instance and binds the zone to the guest/untrusted interface (OPT1).

### B. INPUTS
- `config.ini`: `[captiveportal]` zone ID (`zone_cp_1001`), zone name, assigned interface (`opt1`).

### C. LEGACY PFSENSE BEHAVIOR
pfSense configured Captive Portal zones under `Services -> Captive Portal` via Selenium.

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/captiveportal/settings/searchZones`, `/api/captiveportal/settings/addZone`, `/api/captiveportal/service/reconfigure`.

### E. AUTOMATED WORK
Audits captive portal zones; provisions zone `zone_cp_1001` assigned to `opt1` (`vtnet2`); enables authentication requirement; reconfigures captive portal service.

### F. OBJECTS TO BE CREATED/UPDATED
- **Captive Portal Zone:** `zone_cp_1001` on OPT1.

### G. POTENTIAL IMPACT
- **Client Interception:** Unauthenticated HTTP/HTTPS requests on OPT1 are intercepted and redirected to the login splash page.
- **Traffic Isolation:** Completely separates guest traffic from internal LAN resources.

### H. MANUAL WORK REPLACED
Creating a zone in Services -> Captive Portal -> Administration and assigning interfaces.

### I. WEBGUI LOCATION
Services -> Captive Portal -> Administration.

### J. EXPECTED FINAL STATE
1 captive portal zone active on OPT1.

### K. ACTUAL LIVE RESULT
Zone `zone_cp_1001` verified present and bound to OPT1.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete zone via `/api/captiveportal/settings/delZone/{uuid}`.

### N. OPERATIONAL NOTES
The LAN interface (`vtnet1`) is intentionally not assigned to the captive portal to ensure internal workstations are never intercepted.

---

============================================================
MODULE 21 — CAPTIVE PORTAL MAC ALLOWLIST
============================================================

### A. PURPOSE
Configures the Captive Portal MAC pass-through allowlist so authorized hardware devices can bypass the captive portal login splash page.

### B. INPUTS
- Master Dataset: MAC allowlist entries, descriptions.

### C. LEGACY PFSENSE BEHAVIOR
pfSense managed pass-through MACs under `Services -> Captive Portal -> Pass-through MACs` via Selenium.

### D. OPNSENSE IMPLEMENTATION
OPNsense Captive Portal REST endpoints `/api/captiveportal/settings/searchPassMac`, `/api/captiveportal/settings/addPassMac`.

### E. AUTOMATED WORK
Audits existing pass-through MAC entries in zone `zone_cp_1001`; adds authorized hardware MAC addresses; triggers captive portal reload.

### F. OBJECTS TO BE CREATED/UPDATED
- **Pass-through MAC Entries:** Bypass records in captive portal zone.

### G. POTENTIAL IMPACT
- **Client Connectivity:** Matching devices access the network immediately without seeing the captive portal splash screen.
- **User Experience:** Seamless connectivity for smart displays, printers, and IoT devices.

### H. MANUAL WORK REPLACED
Adding individual MAC addresses in Services -> Captive Portal -> Pass-through MAC.

### I. WEBGUI LOCATION
Services -> Captive Portal -> Pass-through MAC.

### J. EXPECTED FINAL STATE
Authorized MACs registered in pass-through allowlist.

### K. ACTUAL LIVE RESULT
MAC bypass entries verified in live zone configuration.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete bypass entries via `/api/captiveportal/settings/delPassMac/{uuid}`.

### N. OPERATIONAL NOTES
MAC bypass operates at Layer 2; MAC spoofing protections must be enforced at switch level.

---

============================================================
MODULE 22 — CAPTIVE PORTAL IP ALLOWLIST
============================================================

### A. PURPOSE
Configures the Captive Portal IP pass-through allowlist so designated administrative hosts and monitoring servers can bypass captive portal interception.

### B. INPUTS
- Master Dataset: Management IP addresses, server IPs.

### C. LEGACY PFSENSE BEHAVIOR
pfSense managed allowed IPs under `Services -> Captive Portal -> Allowed IP Addresses` via Selenium.

### D. OPNSENSE IMPLEMENTATION
OPNsense Captive Portal REST endpoints `/api/captiveportal/settings/searchAllowedIP`, `/api/captiveportal/settings/addAllowedIP`.

### E. AUTOMATED WORK
Audits allowed IP entries; provisions management IP addresses as bypass entries in `zone_cp_1001`; applies configuration.

### F. OBJECTS TO BE CREATED/UPDATED
- **Allowed IP Entries:** Pass-through IP records in captive portal zone.

### G. POTENTIAL IMPACT
- **Administrative Access:** Management stations can traverse OPT1 without captive portal authentication.
- **Monitoring:** Monitoring probes can reach target hosts without being intercepted.

### H. MANUAL WORK REPLACED
Adding IP addresses in Services -> Captive Portal -> Allowed IP Addresses.

### I. WEBGUI LOCATION
Services -> Captive Portal -> Allowed IP Addresses.

### J. EXPECTED FINAL STATE
Designated management IPs registered in allowed IP table.

### K. ACTUAL LIVE RESULT
IP bypass entries verified in live zone configuration.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Delete bypass entries via `/api/captiveportal/settings/delAllowedIP/{uuid}`.

### N. OPERATIONAL NOTES
IP bypass should be limited to statically assigned administrative hosts.

---

============================================================
MODULE 23 — CAPTIVE PORTAL SETTINGS & RADIUS LINKAGE
============================================================

### A. PURPOSE
Connects the Captive Portal zone to the local FreeRADIUS authentication server (`127.0.0.1`), configures session idle timeouts, and provisions an automated cron job for stale session cleanup.

### B. INPUTS
- `config.ini`: RADIUS server IP (`127.0.0.1`), shared secret, session timeout.

### C. LEGACY PFSENSE BEHAVIOR
pfSense configured authentication server and timeout options in `Services -> Captive Portal -> [Zone] -> Configuration` via Selenium.

### D. OPNSENSE IMPLEMENTATION
OPNsense REST endpoints `/api/captiveportal/settings/setZone`, `/api/cron/settings/addJob`, and `/api/captiveportal/service/reconfigure`.

### E. AUTOMATED WORK
Links zone `zone_cp_1001` to FreeRADIUS authentication server; configures session timeout parameters; provisions a daily cron job to purge expired captive portal accounting records; restarts captive portal service.

### F. OBJECTS TO BE CREATED/UPDATED
- **Zone Settings:** RADIUS authentication linkage and timeout parameters.
- **Cron Jobs:** 1 scheduled cleanup job in `/api/cron/settings/*`.

### G. POTENTIAL IMPACT
- **Authentication:** Directs captive portal credential validation to FreeRADIUS (UDP 1812/1813).
- **Maintenance:** Prevents database bloat by automatically purging expired sessions.

### H. MANUAL WORK REPLACED
Configuring authentication server dropdowns and adding a cron task in System -> Settings -> Cron.

### I. WEBGUI LOCATION
- Services -> Captive Portal -> Administration
- System -> Settings -> Cron

### J. EXPECTED FINAL STATE
Zone linked to FreeRADIUS; 1 cron job active.

### K. ACTUAL LIVE RESULT
Zone authentication verified against FreeRADIUS; 1 cron job confirmed active in baseline.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Remove RADIUS linkage from zone and delete cron job via `/api/cron/settings/delJob/{uuid}`.

### N. OPERATIONAL NOTES
FreeRADIUS service (Module 11) must be running for authentication requests to succeed.

---

============================================================
MODULE 24 — DASHBOARD SETTINGS & SYSTEM VERIFICATION
============================================================

### A. PURPOSE
Configures the administrative dashboard layout, enables key system monitoring widgets, and performs an end-to-end telemetry and health inspection.

### B. INPUTS
- `config.ini`: `[dashboard]` widget list (System Information, Interfaces, Gateways, Services).

### C. LEGACY PFSENSE BEHAVIOR
pfSense managed dashboard widgets on `/index.php` using Selenium drag-and-drop actions.

### D. OPNSENSE IMPLEMENTATION
OPNsense dashboard settings endpoint and read-only verification via `/api/diagnostics/system/system_information`.

### E. AUTOMATED WORK
Inspects dashboard configuration; validates system telemetry (CPU load, memory, disk usage, gateway states); verifies all required subsystems are operational; produces validation summary.

### F. OBJECTS TO BE CREATED/UPDATED
- **Dashboard Layout:** Configured widget preferences for administrative users.
- **Firewall Objects:** No destructive changes (Telemetry and validation module).

### G. POTENTIAL IMPACT
- **Operational Visibility:** Customizes administrative landing page for rapid status assessment.
- **Network/Client Impact:** Zero impact.

### H. MANUAL WORK REPLACED
Manually clicking `+` on dashboard to add individual widgets and arranging them.

### I. WEBGUI LOCATION
Lobby -> Dashboard.

### J. EXPECTED FINAL STATE
Dashboard configured with system, interface, gateway, and service widgets; system health verified.

### K. ACTUAL LIVE RESULT
System information retrieved successfully; all core widgets operational.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Reset dashboard widgets to default layout via WebGUI settings.

### N. OPERATIONAL NOTES
Serves as an operational health gate before power restore installation.

---

============================================================
MODULE 25 — INSTALL POWER RESTORE WATCHDOG
============================================================

### A. PURPOSE
Installs an automated power recovery watchdog script and scheduled cron job to handle clean daemon recovery and state synchronization following unexpected hardware power outages.

### B. INPUTS
- `config.ini`: Power restore script path, cron schedule parameters.

### C. LEGACY PFSENSE BEHAVIOR
pfSense used custom shell scripts placed in `/usr/local/etc/rc.d/` or executed via `@reboot` cron jobs.

### D. OPNSENSE IMPLEMENTATION
OPNsense native `configd` action, cron subsystem (`/api/cron/settings/*`), and `/usr/local/opnsense/scripts/` placement.

### E. AUTOMATED WORK
Verifies or provisions the power restore automation script; registers the scheduled watchdog action in OPNsense cron subsystem; validates execution permissions.

### F. OBJECTS TO BE CREATED/UPDATED
- **Scripts:** Power restore recovery script on filesystem.
- **Cron Jobs:** Scheduled health/recovery trigger in OPNsense cron table.

### G. POTENTIAL IMPACT
- **Disaster Recovery:** Ensures all services (Kea, Unbound, FreeRADIUS, dpinger) properly reinitialize when power is restored after a blackout.
- **System Stability:** Eliminates hanging states caused by unsynchronized interface initialization on cold boot.

### H. MANUAL WORK REPLACED
Manually scripting boot actions, configuring file permissions, and creating cron entries.

### I. WEBGUI LOCATION
System -> Settings -> Cron.

### J. EXPECTED FINAL STATE
Power restore mechanism provisioned and registered in cron subsystem.

### K. ACTUAL LIVE RESULT
Power restore mechanism verified installed and registered.

### L. BEFORE/AFTER CHANGES
Unchanged.

### M. ROLLBACK
Remove script and delete corresponding cron job via `/api/cron/settings/delJob/{uuid}`.

### N. OPERATIONAL NOTES
Any OS-level filesystem placement beyond the REST API is managed via standard configd actions.
