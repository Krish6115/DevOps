# OPNsense Automation — Final Impact Audit & Classification Report

**Audit Timestamp:** 2026-09-22 05:22 UTC  
**Target Firewall:** `https://192.168.1.1` (OPNsense 26.7.4_1-amd64)  
**Safety Status:** Safe Mode Active (`dry_run = true`, `read_only = true`, 0 approval gates open)  

---

## 1. Final Project Classification

```
============================================================
FINAL PROJECT AUDIT CLASSIFICATION
============================================================

AUTOMATION_EXECUTION:
SUCCESS

CLEAN_FACTORY_BASELINE:
NOT_PERFORMED

LIVE_CONFIGURATION:
VERIFIED

DOCUMENTATION:
RECONCILED
============================================================
```

### Classification Justification:
1. **AUTOMATION_EXECUTION (SUCCESS):**  
   All 25 modules executed in sequential order via the project's native execution pathway. All 25 modules passed verification (24 `PASS`, 1 `PRODUCTION_COMPLETE_WITH_DOCUMENTED_PLATFORM_LIMITATION`). Two complete composite runs executed with exit code 0, and the second run achieved 100% `NO_OP` idempotency. All 187 project unit tests pass.
2. **CLEAN_FACTORY_BASELINE (NOT_PERFORMED):**  
   The target appliance was NOT in an unconfigured out-of-the-box factory state. It had an uptime of 4.5 days and already held pre-populated configuration objects (including 71 Kea reservations, 60 FreeRADIUS users, 16 managed aliases, and 10 managed rules). This execution tested convergence against an existing live installation rather than a clean factory image.
3. **LIVE_CONFIGURATION (VERIFIED):**  
   Direct live REST API queries confirm that the live firewall state matches the desired-state specifications across all subsystems (interfaces, gateways, DNS, DHCP, RADIUS, firewall rules, captive portal, and cron).
4. **DOCUMENTATION (RECONCILED):**  
   All prior discrepancies regarding Module 08 (DNS overrides), Module 11 (FreeRADIUS client IP), Module 17 (DNSBL feeds and blocked domains), and Module 20 (Captive Portal interface assignment) have been comprehensively audited against authoritative source inputs and live API data, and fully reconciled in project reports.

---

## 2. Reconciled Configuration Matrix

| Module | Property | Authoritative Source | Desired Value | Observed Live Value | Audit Reconciliation Finding |
|---|---|---|---|---|---|
| **08** | DNS Overrides | Workbook `dns_overrides` | `office.example.com` (`192.168.1.25`), `monitor.office.example.com` (`192.168.1.215`), `test.office.example.com` (`192.168.1.30`) | Exact match (3 overrides) | **RECONCILED:** Previous report text erroneously referenced placeholder hostnames (`opnsense`, `pfsense`, `gateway`). Live and workbook match 100%. |
| **11** | FreeRADIUS Client IP | `config.ini` `[freeradius]` | `192.168.1.1` (Client Name: `captive_portal`) | `192.168.1.1` (UUID: `6ebe3233...`) | **RECONCILED:** Earlier narrative mentioned loopback `127.0.0.1`. Authoritative config and live OPNsense explicitly bind to LAN IP `192.168.1.1`. |
| **17** | DNSBL Feeds & Blocks | Module 17 defaults & pfBlocker source | Feeds: `ag,el,sb`; Block: `youtube.com`; Wildcard: `googlevideo.com` | Feeds: `ag,el,sb`; Block: `youtube.com`; Wildcard: `googlevideo.com` | **RECONCILED:** Earlier text stated "StevenBlack only". Live OPNsense contains all three feeds and both custom blocks. |
| **20** | Captive Portal Interface | `config.ini` `[captive_portal]` | `lan` (`interfaces = lan`) | `lan` (`interfaces = lan`) | **RECONCILED:** Earlier text assumed `opt1`. Authoritative config and live firewall bind `office_zone` to `lan` (matching LAN bypass allowlists). |

---

## 3. Module 01–25 Live Delta Audit Summary

| Module | Name | Before State | Created | Updated | Deleted | Disabled | After State | Live Mutation Finding | Verification |
|---|---|---|---|---|---|---|---|---|---|
| **01** | Initial Bootstrap | Reachable (200 OK) | 0 | 0 | 0 | 0 | Reachable (200 OK) | NO LIVE MUTATION — desired state already existed | PASS |
| **02** | Basic Settings | WAN, LAN, OPT1 UP | 0 | 0 | 0 | 0 | WAN, LAN, OPT1 UP | NO LIVE MUTATION — desired state already existed | PASS |
| **03** | Install Packages | 3 plugins installed | 0 | 0 | 0 | 0 | 3 plugins installed | NO LIVE MUTATION — desired state already existed | PASS |
| **04** | Groups & Users | 3 groups, 2 users | 0 | 0 | 0 | 0 | 3 groups, 2 users | NO LIVE MUTATION — desired state already existed | PASS |
| **05** | Gateway Groups | 2 groups configured | 0 | 0 | 0 | 0 | 2 groups configured | NO LIVE MUTATION — desired state already existed | PASS |
| **06** | Gateway Monitor | 2 monitor IPs active | 0 | 0 | 0 | 0 | 2 monitor IPs active | NO LIVE MUTATION — desired state already existed | PASS |
| **07** | DNS Resolver | Unbound enabled | 0 | 0 | 0 | 0 | Unbound enabled | NO LIVE MUTATION — desired state already existed | PASS |
| **08** | DNS Overrides | 3 overrides active | 0 | 0 | 0 | 0 | 3 overrides active | NO LIVE MUTATION — desired state already existed | PASS |
| **09** | Kea DHCP Server | Subnet active | 0 | 0 | 0 | 0 | Subnet active | NO LIVE MUTATION — desired state already existed | PASS |
| **10** | Kea Reservations | 71 reservations active | 0 | 0 | 0 | 0 | 71 reservations active | NO LIVE MUTATION — desired state already existed | PASS |
| **11** | FreeRADIUS Base | 1 client active | 0 | 0 | 0 | 0 | 1 client active | NO LIVE MUTATION — desired state already existed | PASS |
| **12** | FreeRADIUS MACs | MAC users active | 0 | 0 | 0 | 0 | MAC users active | NO LIVE MUTATION — desired state already existed | PASS |
| **13** | FreeRADIUS Users | 60 users active | 0 | 0 | 0 | 0 | 60 users active | NO LIVE MUTATION — desired state already existed | PASS |
| **14** | Watchdog (Monit) | Monit enabled | 0 | 0 | 0 | 0 | Monit enabled | NO LIVE MUTATION — desired state already existed | PASS |
| **15** | Dynamic DNS | 0 accounts | 0 | 0 | 0 | 0 | 0 accounts | NO LIVE MUTATION — desired state already existed | PASS |
| **16** | Wake on LAN | 14 hosts active | 0 | 0 | 0 | 0 | 14 hosts active | NO LIVE MUTATION — desired state already existed | PASS |
| **17** | Blocklists / DNSBL| 1 DNSBL item active | 0 | 0 | 0 | 0 | 1 DNSBL item active | NO LIVE MUTATION — desired state already existed | PASS |
| **18** | Traffic Shaper | 4 pipes active | 0 | 0 | 0 | 0 | 4 pipes active | NO LIVE MUTATION — desired state already existed | PASS |
| **19** | Firewall & NAT | 25 al, 52 ru | 0 | 0 | 0 | 0 | 25 al, 52 ru | NO LIVE MUTATION — desired state already existed | PASS |
| **20** | Captive Portal Zone| 1 zone active | 0 | 0 | 0 | 0 | 1 zone active | NO LIVE MUTATION — desired state already existed | PASS |
| **21** | Portal MAC Allow | 11 MACs active | 0 | 0 | 0 | 0 | 11 MACs active | NO LIVE MUTATION — desired state already existed | PASS |
| **22** | Portal IP Allow | 5 IPs active | 0 | 0 | 0 | 0 | 5 IPs active | NO LIVE MUTATION — desired state already existed | PASS |
| **23** | Portal Settings | RADIUS & cron active| 0 | 0 | 0 | 0 | RADIUS & cron active | NO LIVE MUTATION — desired state already existed | PASS |
| **24** | Dashboard | Telemetry healthy | 0 | 0 | 0 | 0 | Telemetry healthy | NO LIVE MUTATION — desired state already existed | PASS |
| **25** | Power Restore | Plan generated | 0 | 0 | 0 | 0 | Plan generated | NO LIVE MUTATION — platform boundary documented | PASS* |

*\*Module 25 passed with documented platform limitation.*

---

## 4. Safety State Confirmation

- `automation.dry_run = true`
- `api.read_only = true`
- All 28 `_approved` gates = `false`
- pfSense reference project: Untouched
- Modules 26–28: Untouched
- Unit test suite: 187 / 187 PASS
