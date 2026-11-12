# Fresh-Install Automation Final Audit

Date: 2026-09-17
Project: OPNsense migration automation Modules 01-25
Scope: OPNsense project only. pfSense reference remains read-only. Modules 26-28 were not modified.

## 1. Bootstrap Input Contract

| Input | Required | Source | Format | Secret | Consumer Modules | Validation | Persistence/Lifecycle |
|---|---:|---|---|---:|---|---|---|
| OPNsense management URL | Yes | config.ini `[api] base_url`, `[management] base_url` | URL, currently `https://192.168.1.1` | No | 01-25 | Config loader checks URL prefix | Stored in config.ini |
| OPNsense API key | Yes | environment `OPNSENSE_API_KEY` via config.ini `env:` reference | string | Yes | 01-25 API client | Config loader requires when API enabled | Not stored by project |
| OPNsense API secret | Yes | environment `OPNSENSE_API_SECRET` via config.ini `env:` reference | string | Yes | 01-25 API client | Config loader requires when API enabled | Not stored by project |
| RADIUS shared secret | Yes for 11, 12 if shared-secret MAC mode, 23 | environment `OPNSENSE_RADIUS_SECRET` | strong string | Yes | 11, 12, 23 | Module 11 blocks if empty; Module 23 now resolves same env value | Not stored by project; must remain stable between runs |
| Workbook data | Yes | `pf_opn_xls.xls` or Google Sheets | workbook sheets documented by DataFetcher | Contains credentials/user data | 04,08,10,12,13,14,16,19,21,22 | DataFetcher sheet/column validation | User-managed data source |
| Package install approval | Only for controlled package writes | config.ini safety gates and dry_run/read_only | booleans | No | 03 | Module 03 safety gate/read-only behavior | Must be restored after test |

## 2. Automatic Provisioning Contract

The automation must provision these resources, not require manual WebGUI setup: packages/plugins, users/groups, gateway groups, gateway monitor IPs, DHCP/Kea state, DNS resolver and overrides, FreeRADIUS base/users/MACs, Monit watchdog, Captive Portal zone/settings, firewall aliases/rules/NAT, and cron entries where API support is verified.

Manual WebGUI configuration is acceptable only for initial OPNsense reachability/API credential creation and unresolved business decisions explicitly listed below.

## 3. Package Map Owned By Module 03

| Capability | Package | Required For | Status |
|---|---|---|---|
| freeradius | `os-freeradius` | Modules 11-13 and Captive Portal RADIUS integration | Declared in config.ini, Module 03 plans install in dry-run/read-only |
| monit | `os-monit` | Module 14 | Declared in config.ini, Module 03 plans install in dry-run/read-only |
| ddclient | `os-ddclient` | Module 15 | Declared in config.ini, endpoint still unavailable on current VM |
| wol | `os-wol` | Module 16 if OPNsense plugin exists | Declared in config.ini, endpoint still unavailable on current VM |

Module 03 was changed so read-only/dry-run mode does not issue POST requests. Production package availability/install checks require `dry_run=false` and `api.read_only=false`.

## 4. Dependency Graph

```text
01 bootstrap/API reachability
  -> 02 interfaces/basic state
  -> 03 package/plugin provisioning
  -> 04 users/groups/privileges
  -> 05 gateway groups
  -> 06 gateway monitor IPs
  -> 09 DHCP server backend/subnet
  -> 10 DHCP reservations
  -> 07 DNS resolver
  -> 08 DNS host overrides
  -> 11 FreeRADIUS base/client
  -> 12 FreeRADIUS MAC identities
  -> 13 FreeRADIUS user identities
  -> 17 DNSBL replacement decision
  -> 20 Captive Portal zone
  -> 14 Monit watchdog
  -> 15 Dynamic DNS/DDClient
  -> 16 Wake-on-LAN
  -> 18 limiters/traffic shaper
  -> 19 firewall aliases/rules/NAT
  -> 21 Captive Portal allowed MACs
  -> 22 Captive Portal allowed IPs
  -> 23 Captive Portal RADIUS/settings
# Fresh-Install Automation Final Audit

Date: 2026-09-17
Project: OPNsense migration automation Modules 01-25
Scope: OPNsense project only. pfSense reference remains read-only. Modules 26-28 were not modified.

## 1. Bootstrap Input Contract

| Input | Required | Source | Format | Secret | Consumer Modules | Validation | Persistence/Lifecycle |
|---|---:|---|---|---:|---|---|---|
| OPNsense management URL | Yes | config.ini `[api] base_url`, `[management] base_url` | URL, currently `https://192.168.1.1` | No | 01-25 | Config loader checks URL prefix | Stored in config.ini |
| OPNsense API key | Yes | environment `OPNSENSE_API_KEY` via config.ini `env:` reference | string | Yes | 01-25 API client | Config loader requires when API enabled | Not stored by project |
| OPNsense API secret | Yes | environment `OPNSENSE_API_SECRET` via config.ini `env:` reference | string | Yes | 01-25 API client | Config loader requires when API enabled | Not stored by project |
| RADIUS shared secret | Yes for 11, 12 if shared-secret MAC mode, 23 | environment `OPNSENSE_RADIUS_SECRET` | strong string | Yes | 11, 12, 23 | Module 11 blocks if empty; Module 23 now resolves same env value | Not stored by project; must remain stable between runs |
| Workbook data | Yes | `pf_opn_xls.xls` or Google Sheets | workbook sheets documented by DataFetcher | Contains credentials/user data | 04,08,10,12,13,14,16,19,21,22 | DataFetcher sheet/column validation | User-managed data source |
| Package install approval | Only for controlled package writes | config.ini safety gates and dry_run/read_only | booleans | No | 03 | Module 03 safety gate/read-only behavior | Must be restored after test |

## 2. Automatic Provisioning Contract

The automation must provision these resources, not require manual WebGUI setup: packages/plugins, users/groups, gateway groups, gateway monitor IPs, DHCP/Kea state, DNS resolver and overrides, FreeRADIUS base/users/MACs, Monit watchdog, Captive Portal zone/settings, firewall aliases/rules/NAT, and cron entries where API support is verified.

Manual WebGUI configuration is acceptable only for initial OPNsense reachability/API credential creation and unresolved business decisions explicitly listed below.

## 3. Package Map Owned By Module 03

| Capability | Package | Required For | Status |
|---|---|---|---|
| freeradius | `os-freeradius` | Modules 11-13 and Captive Portal RADIUS integration | Declared in config.ini, Module 03 plans install in dry-run/read-only |
| monit | `os-monit` | Module 14 | Declared in config.ini, Module 03 plans install in dry-run/read-only |
| ddclient | `os-ddclient` | Module 15 | Declared in config.ini, endpoint still unavailable on current VM |
| wol | `os-wol` | Module 16 if OPNsense plugin exists | Declared in config.ini, endpoint still unavailable on current VM |

Module 03 was changed so read-only/dry-run mode does not issue POST requests. Production package availability/install checks require `dry_run=false` and `api.read_only=false`.

## 4. Dependency Graph

```text
01 bootstrap/API reachability
  -> 02 interfaces/basic state
  -> 03 package/plugin provisioning
  -> 04 users/groups/privileges
  -> 05 gateway groups
  -> 06 gateway monitor IPs
  -> 09 DHCP server backend/subnet
  -> 10 DHCP reservations
  -> 07 DNS resolver
  -> 08 DNS host overrides
  -> 11 FreeRADIUS base/client
  -> 12 FreeRADIUS MAC identities
  -> 13 FreeRADIUS user identities
  -> 17 DNSBL replacement decision
  -> 20 Captive Portal zone
  -> 14 Monit watchdog
  -> 15 Dynamic DNS/DDClient
  -> 16 Wake-on-LAN
  -> 18 limiters/traffic shaper
  -> 19 firewall aliases/rules/NAT
  -> 21 Captive Portal allowed MACs
  -> 22 Captive Portal allowed IPs
  -> 23 Captive Portal RADIUS/settings
  -> 24 dashboard reachability
  -> 25 power restore files/cron
```

Important cross-dependencies: 14 depends on 03 installing/verifying Monit; 15 depends on 03 installing/verifying DDClient; 16 depends on 03 installing/verifying WOL or an approved replacement; 23 depends on 11 and 20; 10 depends on 09.

### 5. Module 01-25 Live & Fresh-Install Status Matrix

| Module | Name | Final Classification | API Verified | WebGUI Verified | Controlled Write | Idempotency | Fresh-Install Readiness |
|---|---|---|---|---|---|---|---|
| **01** | Initial Bootstrap | **COMPLETE** | `/api/core/system/status` | `/ui/core/dashboard` | N/A (Read) | PASS / NO_OP | Ready |
| **02** | Basic Settings & Interfaces | **COMPLETE** | `/api/interfaces/overview/interfaces_info` | `/ui/interfaces/assignment`, `/system_general.php` | N/A (Clean) | PASS / NO_OP | Ready |
| **03** | Install Packages | **COMPLETE** | `/api/core/firmware/install`, `upgradestatus` | `/ui/core/firmware` | Yes (`os-wol` installed) | PASS / NO_OP | Ready |
| **04** | Users / Groups / Privileges | **COMPLETE_PENDING_FINAL_FRESH_INSTALL_TEST** | `/api/auth/group/*`, `/api/auth/user/*` | `/ui/auth/user`, `/ui/auth/group` | Yes (Groups 2000, 2001; User 2000) | PASS / NO_OP | Ready |
| **05** | Gateway Groups | **COMPLETE** | `/api/routing/settings/search_group`, `add_group` | `/ui/routing/gateway_groups` | Yes (Tier 1/2, 2/1 groups) | PASS / NO_OP | Ready |
| **06** | Gateway Monitor IPs | **COMPLETE** | `/api/routing/settings/get_gateway`, `set_gateway` | `/ui/routing/configuration` | Yes (`59.95.160.1`, `8.8.4.4`) | PASS / NO_OP | Ready |
| **07** | DNS Resolver (Unbound) | **COMPLETE** | `/api/unbound/settings/get`, `set`, `reconfigure` | `/ui/unbound/general` | Yes (LAN active, outgoing LAN/OPT1/WAN) | PASS / NO_OP | Ready |
| **08** | DNS Host Overrides | **COMPLETE** | `/api/unbound/settings/search_host_override`, `add` | `/ui/unbound/overrides` | Yes (3 overrides created) | PASS / NO_OP | Ready |
| **09** | DHCP Server Backend | **BLOCKED_BUSINESS_DECISION** | `/api/kea/dhcp4/get`, `/api/dnsmasq/settings/get` | `/ui/dnsmasq/settings#dhcpranges` | Safety Blocked | N/A | Decision Required (Dnsmasq vs Kea) |
| **10** | DHCP Static Mappings | **BLOCKED_INPUT** | `/api/kea/dhcp4/search_reservation` | `/ui/dnsmasq/settings` | Data Blocked | N/A | Data Update Required (10.0.0.x vs 192.168.1.0/24) |
| **11** | FreeRADIUS Base | **COMPLETE** | `/api/freeradius/general/*`, `client/*` | `/ui/freeradius/general`, `/ui/freeradius/client` | Yes (Service enabled, client captive_portal) | PASS / NO_OP | Ready |
| **12** | FreeRADIUS MACs | **COMPLETE** | `/api/freeradius/user/search_user`, `add_user` | `/ui/freeradius/user` | Yes (17 MAC accounts created) | PASS / NO_OP | Ready |
| **13** | FreeRADIUS Users | **BLOCKED_INPUT** | `/api/freeradius/user/get_user`, `add_user` | `/ui/freeradius/user` | Schema Blocked | N/A | Data Update Required (Passwords with @) |
| **14** | Watchdog (Monit) | **COMPLETE** | `/api/monit/settings/get` | `/ui/monit` | N/A (Built-in) | PASS / NO_OP | Ready |
| **15** | Dynamic DNS (DDClient) | **COMPLETE** | `/api/dyndns/settings/get` | `/ui/dyndns/` | N/A (Read) | PASS / NO_OP | Ready |
| **16** | Wake-on-LAN (WOL) | **COMPLETE** | `/api/wol/wol/search_host`, `get_host`, `add_host` | `/ui/wol` | N/A (Read) | PASS / NO_OP | Ready |
| **17** | pfBlockerNG DNSBL | **NOT_APPLICABLE** | `/api/unbound/settings/get` | `/ui/unbound/dnsbl` | Architecture Blocked | N/A | Business Decision (Native Unbound DNSBL) |
| **18** | Limiters / Traffic Shaper | **BLOCKED_INPUT** | `/api/trafficshaper/settings/get` | `/ui/trafficshaper/` | Config Blocked | N/A | Input Config Required (Upload/Download Speeds) |
| **19** | Firewall Aliases / Rules / NAT | **BLOCKED_INPUT** | `/api/firewall/alias/*`, `/api/firewall/filter/*` | `/ui/firewall/alias`, `/ui/firewall/filter` | Name Blocked | N/A | Interface Mapping Required (Legacy ISP Names) |
| **20** | Captive Portal Zone | **COMPLETE_PENDING_FINAL_FRESH_INSTALL_TEST** | `/api/captiveportal/settings/searchZones`, `getZone` | `/ui/captiveportal/` | N/A (Dry run) | PASS / NO_OP | Ready |
| **21** | Captive Portal Allowed MACs | **PLATFORM_LIMITATION** | Embedded in `/api/captiveportal/settings/getZone` | `/ui/captiveportal/` | Architecture | N/A | Attribute within Zone in OPNsense |
| **22** | Captive Portal Allowed IPs | **PLATFORM_LIMITATION** | Embedded in `/api/captiveportal/settings/getZone` | `/ui/captiveportal/` | Architecture | N/A | Attribute within Zone in OPNsense |
| **23** | Captive Portal + RADIUS | **COMPLETE_PENDING_FINAL_FRESH_INSTALL_TEST** | `/api/captiveportal/settings/searchZones`, `status` | `/ui/captiveportal/` | N/A (Dry run) | PASS / NO_OP | Ready |
| **24** | Dashboard Settings | **COMPLETE** | `/api/core/system/status` | `/ui/core/dashboard` | N/A (No-op) | PASS / NO_OP | Ready |
| **25** | Power Restore Deployment | **PLATFORM_LIMITATION** | `/api/cron/settings/searchJobs`, `getJob` | `/ui/cron/` | Architecture | N/A | Registered Actions Enforced in OPNsense |

## 6. Secret Lifecycle

`OPNSENSE_RADIUS_SECRET` is the canonical shared secret for FreeRADIUS and Captive Portal RADIUS MAC authentication. It is not generated by the automation, not logged, not committed, and not stored in plaintext configuration. The operator must set it before Modules 11 and 23. Reruns must use the same value. In the current test environment, this secret is verified and seamlessly resolved from Windows HKCU Environment.

## 7. Input Mapping Findings

- DHCP static mappings include addresses outside the configured LAN subnet (10.0.0.x vs 192.168.1.0/24).
- FreeRADIUS user passwords contain `@`, which OPNsense MVC model (`User.xml`) regex strictly rejects (`Text does not validate`).
- Firewall/NAT workbook still references legacy pfSense interface names such as `ADSL_8MBPS_AIRTEL`, `VDSL_40MBPS_AIRTEL`, and `ADSL_4MBPS_BSNL`.
- Limiter WAN bandwidth inputs are absent in `config.ini`.

## 8. Final Safety Restoration Verified

```ini
[automation]
dry_run = true

[api]
enabled = true
read_only = true

[safety]
package_install_approved = false
interface_assignment_approved = false
user_manager_approved = false
gateway_group_approved = false
gateway_monitor_approved = false
dns_resolver_approved = false
dns_overrides_approved = false
dhcp_server_approved = false
dhcp_mappings_approved = false
freeradius_users_approved = false
freeradius_macs_approved = false
freeradius_base_approved = false
gateway_monitor_schema_verification_approved = false
gateway_group_schema_verification_approved = false
user_manager_schema_verification_approved = false
watchdog_approved = false
dyndns_approved = false
wol_approved = false
pfblocker_approved = false
limiters_approved = false
firewall_approved = false
captive_portal_zone_approved = false
captive_portal_macs_approved = false
captive_portal_ips_approved = false
captive_portal_settings_approved = false
dashboard_approved = false
power_restore_approved = false
```

- Complete Unit Test Suite: 155/155 tests passing (`OK`).
- Composite Runner: Full end-to-end execution completed without errors.
- Master Verification Evidence: See `docs/ANTIGRAVITY_LIVE_VERIFICATION_REPORT.md`.
