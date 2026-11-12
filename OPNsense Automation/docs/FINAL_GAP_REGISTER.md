# OPNsense Migration — Final Gap Register (Modules 01–25)

**Date:** 2026-09-17  
**Appliance:** OPNsense 26.7 on Proxmox KVM (`https://192.168.1.1`)  
**Scope:** Modules 01–25  
**Policy:** Absolute truth; zero artificial success; explicit distinction between existing VM state vs clean-room fresh install.

---

## 1. Gap Classification Definitions

- **CODE_FIXABLE:** An engineering defect or unhandled schema variation in the Python codebase that can be resolved directly by code changes.
- **NEEDS_INPUT_DATA:** The automation is correct, but external input files (`config.ini`, `pf_opn_xls.xls`) contain stale, unpopulated, or contradictory data.
- **NEEDS_BUSINESS_DECISION:** Multiple valid architectural paths exist, requiring an explicit operational decision from network stakeholders.
- **GENUINE_PLATFORM_LIMITATION:** The target operating system (OPNsense 26.7) architectural model fundamentally differs from pfSense (e.g. removed insecure endpoints, different RBAC or daemon architecture).

---

## 2. Comprehensive Module Gap Analysis

---

### MODULE 04 — Users / Groups / Privileges

- **PROBLEM:** User accounts and group memberships are fully created and verified, but granular legacy pfSense privileges cannot be 1:1 mapped to OPNsense users/groups.
- **ROOT CAUSE:** pfSense uses page-based URLs for privilege enforcement (e.g. `page-all`, `page-diagnostics-command`), whereas OPNsense 26.7 uses a Phalcon MVC ACL system with controller-action tokens (e.g. `ui/core/*`, `api/diagnostics/*`). 23 legacy privileges have no exact equivalent.
- **CURRENT EVIDENCE:** 
  - Groups `old_network_adm_grp` (GID 2000), `network_adm_grp` (GID 2001) and user `network_admin` (UID 2000) are live-created and verified in WebGUI (`/ui/auth/user`, `/ui/auth/group`).
  - Idempotent: Second run returns `PASS` / `NO_OP`.
  - Granular privilege assignments are withheld from automatic writes to prevent unintended privilege escalation.
- **CAN CODE FIX IT?** Partial. Code can assign any approved list of OPNsense privilege tokens.
- **NEEDS USER/BUSINESS DECISION?** **YES.** Business must decide:
  1. Grant `network_admin` full administration privilege (`user-all` / `page-all` equivalent in OPNsense).
  2. Or approve the documented list of mapped controller tokens in `docs/PRIVILEGE_DECISION_REQUIRED.md`.
- **NEEDS INPUT DATA?** No.
- **GENUINE PLATFORM LIMITATION?** Yes, pfSense URL-based privileges do not map 1:1 to OPNsense Phalcon ACLs.
- **EXACT REMEDIATION:** Stakeholder signs off on privilege mapping -> update `a_04_groupsUserManager.py` privilege dictionary -> deploy.
- **EXACT ACCEPTANCE TEST:** On clean OPNsense, run Module 04 -> user and groups created with assigned privilege ACLs -> login with `network_admin` -> verify permitted menu visibility in WebGUI -> second run returns `NO_OP`.

---

### MODULE 09 — DHCP Server Backend

- **PROBLEM:** DHCP backend architecture is in a dual-daemon state on the test VM: `Dnsmasq` is currently running DHCP on LAN (`192.168.1.41-245`), while `Kea DHCPv4` is disabled. Enabling Kea without disabling Dnsmasq DHCP would cause a UDP port 67 collision and race condition.
- **ROOT CAUSE:** pfSense used ISC-DHCPd. In OPNsense 24.1+, ISC-DHCPd was deprecated in favor of `Kea DHCPv4`. However, Dnsmasq on OPNsense also has a built-in DHCP server capability which was enabled on this VM.
- **CURRENT EVIDENCE:**
  - `/api/dnsmasq/settings/get` shows `dnsmasq.enable = 1` and active range `192.168.1.41 - 192.168.1.245`.
  - `/api/kea/dhcpv4/get` shows `general.enabled = 0`.
  - WebGUI at `/ui/dnsmasq/settings#dhcpranges` displays the active Dnsmasq DHCP range.
- **CAN CODE FIX IT?** **YES.** Code can orchestrate the single chosen architecture cleanly:
  - If Kea is chosen: Code can remove the Dnsmasq DHCP range on `lan` via `/api/dnsmasq/settings/set`, then enable and provision Kea DHCPv4 via `/api/kea/dhcpv4/set` and `/api/kea/dhcpv4/addSubnet`.
  - If Dnsmasq is chosen: Code can update Dnsmasq's DHCP range to `192.168.1.220 - 192.168.1.250` and leave Kea disabled.
- **NEEDS USER/BUSINESS DECISION?** **YES.** Explicit decision required:
  - **Decision:** Formally select either **`kea`** (OPNsense modern default) or **`dnsmasq`** as the canonical DHCP backend.
- **NEEDS INPUT DATA?** No (`config.ini` already has pool `192.168.1.220-250`, router `192.168.1.1`, DNS `8.8.8.8, 8.8.4.4, 4.2.2.2`).
- **GENUINE PLATFORM LIMITATION?** No.
- **EXACT REMEDIATION:**
  1. Set `[dhcp] backend = kea` in `config.ini`.
  2. Implement automated migration in `a_09_dhcpServer.py`: clear Dnsmasq LAN DHCP range -> enable Kea DHCPv4 -> create Subnet `192.168.1.0/24` with pool `192.168.1.220-250` -> trigger reconfigure.
- **EXACT ACCEPTANCE TEST:** On fresh OPNsense: Run Module 09 -> verify Kea service is `running` (`/api/kea/service/status`) -> verify Dnsmasq has 0 DHCP ranges on LAN -> test DHCP lease acquisition on LAN -> rerun returns `NO_OP`.

---

### MODULE 10 — DHCP Static Mappings

- **PROBLEM:** All 71 static reservations in the workbook (`pf_opn_xls.xls` sheet `DHCPs`) specify IP addresses in the `10.0.0.x` subnet (e.g. `10.0.0.20`, `10.0.0.21`, `10.0.0.25`), whereas the active LAN interface is `192.168.1.0/24`.
- **ROOT CAUSE:** The workbook contains un-migrated legacy network data from an older deployment where the office network was `10.0.0.0/24`. Kea DHCPv4 strictly enforces that static reservations belong to the configured subnet (`192.168.1.0/24`).
- **CURRENT EVIDENCE:**
  - 71 rows in `DHCPs` have valid `sno` and `mac`, but every IP is `10.0.0.x`.
  - Cross-module evidence: In Module 08 (DNS Overrides) and Module 22 (Captive Portal IPs), the exact same hosts (`Legend`, `ProxmoxAnand`, `ProxmoxJuber`, `UbuntuTest`) are configured with `192.168.200.x` addresses (e.g. `192.168.200.25`, `192.168.200.20`, `192.168.200.21`).
- **CAN CODE FIX IT?** NO. Project rules explicitly forbid silently rewriting or manufacturing synthetic IP addresses.
- **NEEDS USER/BUSINESS DECISION?** **YES.** Business must determine whether:
  1. The LAN subnet should be changed to `10.0.0.1/24`.
  2. Or an explicit migration mapping file must update the 71 reservations to the `192.168.1.x` (or `192.168.200.x`) subnet.
- **NEEDS INPUT DATA?** **YES.** Updated workbook `DHCPs` sheet matching the operational LAN subnet.
- **GENUINE PLATFORM LIMITATION?** No. Subnet membership validation is standard RFC behavior.
- **EXACT REMEDIATION:** Workbook owner updates `DHCPs` sheet with operational subnet addresses -> run Module 10 -> write reservations via `/api/kea/dhcpv4/addReservation`.
- **EXACT ACCEPTANCE TEST:** Run Module 10 -> reservations appear in WebGUI (`/ui/kea/dhcp4#reservations`) -> verify MAC, IP, hostname -> second run returns `NO_OP`.

---

### MODULE 13 — FreeRADIUS Users

- **PROBLEM:** 17 out of 28 FreeRADIUS users in the workbook contain the `@` character in their passwords (e.g. `chetan@123`, `user@456`). OPNsense's FreeRADIUS MVC model strictly rejects these passwords.
- **ROOT CAUSE:** Live API testing against OPNsense 26.7 (`/api/freeradius/user/add_user`) proves that the OPNsense Phalcon MVC model (`User.xml`) validates `user.password` against a strict regex that rejects `@`, `*`, `;`, `<`, `>`, `?`, `[`, `]`, `^`, `|`, and `~`, returning `{'result': 'failed', 'validations': {'user.password': 'Text does not validate.'}}`.
- **CURRENT EVIDENCE:**
  - Live probe of allowed characters on active appliance:
    - ALLOWED: `!`, `#`, `$`, `%`, `&`, `+`, `-`, `.`, `/`, `:`, `=`, `_`, `{`, `}`, and `[0-9a-zA-Z]`.
    - REJECTED: `@`, `*`, `;`, `<`, `>`, `?`, `[`, `]`, `^`, `|`, `~`.
  - The 11 users without `@` pass validation completely.
- **CAN CODE FIX IT?** NO. Project rules forbid weakening or mutating passwords silently.
- **NEEDS USER/BUSINESS DECISION?** **YES.** The password policy for the 17 users must be updated to replace `@` with an approved character (such as `_`, `.`, `!`, or `$`).
- **NEEDS INPUT DATA?** **YES.** Updated passwords in the `freeradius_users` workbook sheet.
- **GENUINE PLATFORM LIMITATION?** **YES.** OPNsense's FreeRADIUS upstream plugin schema restricts password characters.
- **EXACT REMEDIATION:** Update the 17 passwords in the source workbook to use schema-valid special characters (e.g. `chetan!123` or `chetan_123`) -> run Module 13 -> all 28 users created.
- **EXACT ACCEPTANCE TEST:** Run Module 13 -> 28 users created in `/api/freeradius/user/search_user` -> WebGUI at `/ui/freeradius/user` shows 28 users -> second run returns `NO_OP`.

---

### MODULE 17 — pfBlockerNG DNSBL Replacement

- **PROBLEM:** pfBlockerNG is pfSense-specific and does not exist in OPNsense.
- **ROOT CAUSE:** pfBlockerNG is a FreeBSD/pfSense third-party package. OPNsense natively implements DNS blocking inside the core Unbound DNS subsystem (`Services -> Unbound DNS -> Blocklist`), and implements scheduled IP/domain blocking via native Firewall Aliases and Schedules.
- **CURRENT EVIDENCE:**
  - `/api/unbound/settings/get` exposes native `unbound.dnsbl` settings and blocklist types.
  - Legacy pfSense script relied on downloading custom PHP scripts from a private IP (`http://192.168.1.247/chngDNSBL_(v2.0).txt`) to block `youtube.com` during office hours (09:00 - 15:00 Mon-Sat) via cron.
- **CAN CODE FIX IT?** **YES.** The automation can configure OPNsense native Unbound DNSBL and create an alias + scheduled firewall rule for social media blocking.
- **NEEDS USER/BUSINESS DECISION?** **YES.** Stakeholder must formally approve:
  1. Standardizing on OPNsense Unbound Blocklists (AdGuard / StevenBlack / EasyList).
  2. Replacing the legacy `chngDNSBL.php` cron script with native OPNsense Firewall Schedule `09:00-15:00 Mon-Sat` attached to a LAN block rule for alias `Social_Block`.
- **NEEDS INPUT DATA?** No.
- **GENUINE PLATFORM LIMITATION?** Yes, pfBlockerNG itself cannot be installed on OPNsense.
- **EXACT REMEDIATION:** Implement OPNsense-native DNSBL module in `a_17_pfBlocker.py` using `/api/unbound/settings/set` + native schedule.
- **EXACT ACCEPTANCE TEST:** Run Module 17 -> Unbound DNSBL is enabled in WebGUI (`/ui/unbound/dnsbl`) -> Schedule exists in `/firewall_schedule.php` -> verify second run is `NO_OP`.

---

### MODULE 18 — Limiters / Traffic Shaper

- **PROBLEM:** Module 18 previously flagged `BLOCKED_INPUT_DATA` because WAN upload/download speeds were unpopulated in `config.ini`.
- **ROOT CAUSE:** The OPNsense `config.ini` parser and `InterfaceConfig` class did not load `download_speeds` and `upload_speeds`, which were originally present in pfSense `config.ini`.
- **CURRENT EVIDENCE:**
  - Resolved: Sourced exact speeds from legacy pfSense `config.ini`:
    - WAN (Primary / Tata Fiber): `100MBPS` download / `100MBPS` upload
    - OPT1 (Secondary / Airtel): `40MBPS` download / `8MBPS` upload
  - Updated `libs/a_00_includes_config.py` and `config.ini`.
  - Tested: Module 18 dry-run now returns `DRY_RUN_READY` with **zero conflicts**!
- **CAN CODE FIX IT?** **YES, ALREADY FIXED IN CODE & CONFIG.**
- **NEEDS USER/BUSINESS DECISION?** No (values verified from legacy config).
- **NEEDS INPUT DATA?** No (populated).
- **GENUINE PLATFORM LIMITATION?** No.
- **EXACT REMEDIATION:** Production write implementation in `a_18_limiters.py` posting pipes and queues to `/api/trafficshaper/settings/set`.
- **EXACT ACCEPTANCE TEST:** Run Module 18 -> Pipes `Upload_WAN` (100 Mb), `Download_WAN` (100 Mb), `Upload_OPT1` (8 Mb), `Download_OPT1` (40 Mb) appear in WebGUI (`/ui/trafficshaper/`) -> second run returns `NO_OP`.

---

### MODULE 19 — Firewall / Aliases / Rules / NAT

- **PROBLEM:** Workbook references legacy pfSense interface names: `ADSL_8MBPS_AIRTEL`, `VDSL_40MBPS_AIRTEL`, and `ADSL_4MBPS_BSNL`.
- **ROOT CAUSE:** The legacy deployment had three ADSL/VDSL WAN connections. During migration analysis (`PHASE1C_INTERFACE_GATEWAY_MIGRATION_ANALYSIS.md`), the architecture was normalized to two WANs (`wan` and `opt1`), retiring BSNL.
- **CURRENT EVIDENCE:**
  - Aliases: 16 aliases in workbook are host/network aliases (no interface dependencies).
  - Rules & NATs: Rules reference `ADSL_8MBPS_AIRTEL` (legacy WAN1), `VDSL_40MBPS_AIRTEL` (legacy WAN2), and `ADSL_4MBPS_BSNL` (decommissioned WAN3).
- **CAN CODE FIX IT?** **YES.** A normalized interface mapping layer maps:
  - `ADSL_8MBPS_AIRTEL` -> `wan`
  - `VDSL_40MBPS_AIRTEL` -> `opt1`
  - `ADSL_4MBPS_BSNL` -> marked as decommissioned legacy WAN.
- **NEEDS USER/BUSINESS DECISION?** **YES.** Formal sign-off on mapping legacy Airtel names to `wan` and `opt1` and omitting BSNL.
- **NEEDS INPUT DATA?** No.
- **GENUINE PLATFORM LIMITATION?** No.
- **EXACT REMEDIATION:** Apply interface mapping in `a_19_fwAliasesRulesNAT.py` -> write aliases to `/api/firewall/alias/addItem` -> write rules to `/api/firewall/filter/addRule` -> write NAT to `/api/firewall/source_nat/addRule`.
- **EXACT ACCEPTANCE TEST:** Run Module 19 -> Aliases visible at `/ui/firewall/alias` -> Rules visible at `/ui/firewall/filter` -> second run returns `NO_OP`.

---

### MODULES 20, 21, 22, 23 — Captive Portal Stack

- **PROBLEM:** Modules 21 & 22 expected standalone API endpoints for Allowed MACs and Allowed IPs, which return HTTP 404 in OPNsense.
- **ROOT CAUSE:** In OPNsense, allowed MACs and allowed IPs are NOT independent top-level API entities. They are multiselect / CSV attributes (`allowedMACAddresses`, `allowedAddresses`) embedded directly within each Zone object.
- **CURRENT EVIDENCE:**
  - Live discovery on `/api/captiveportal/settings/getZone`:
    - `allowedAddresses: {'': {'value': '', 'selected': 1}}`
    - `allowedMACAddresses: {'': {'value': '', 'selected': 1}}`
  - Standalone candidate endpoints `/api/captiveportal/settings/searchAllowedMACs` and `/searchAllowedAddresses` return HTTP 404.
- **CAN CODE FIX IT?** **YES.** Re-architect module responsibility:
  - Module 20 creates the Zone (`/api/captiveportal/settings/addZone`).
  - Module 21 updates the Zone's `allowedMACAddresses` attribute (`/api/captiveportal/settings/setZone/{uuid}`).
  - Module 22 updates the Zone's `allowedAddresses` attribute (`/api/captiveportal/settings/setZone/{uuid}`).
  - Module 23 configures authentication servers, RADIUS integration, and vouchers.
- **NEEDS USER/BUSINESS DECISION?** No.
- **NEEDS INPUT DATA?** No (`captiveportal_MACs` and `captiveportal_ipaddrs` sheets exist).
- **GENUINE PLATFORM LIMITATION?** Yes, schema structure difference between pfSense tables and OPNsense Zone attributes.
- **EXACT REMEDIATION:** Update Modules 21 & 22 to query the zone UUID and execute `setZone/{uuid}` with updated CSV lists.
- **EXACT ACCEPTANCE TEST:** On clean OPNsense: Run Modules 20 -> 21 -> 22 -> 23 -> Zone `office_zone` is created -> Allowed MACs and IPs appear in WebGUI Zone editor -> RADIUS authentication enabled -> second run returns `NO_OP`.

---

### MODULE 25 — Power Restore Deployment

- **PROBLEM:** Legacy pfSense module used WebGUI `/diag_command.php` to download shell scripts from an internal forum URL (`http://office.example.com/forum/download/file.php?id=24557`) and inject raw crontab entries.
- **ROOT CAUSE:**
  1. OPNsense explicitly removed `/diag_command.php` for security reasons (arbitrary web-based command execution is disabled).
  2. The internal forum URL is unreachable (times out).
  3. OPNsense's Cron subsystem strictly requires that all scheduled commands correspond to pre-registered system actions defined in `/usr/local/opnsense/service/conf/actions.d/`. Arbitrary shell commands are rejected by the Cron API.
- **CURRENT EVIDENCE:**
  - Verified `/diag_command.php` returns "Page not found" in OPNsense WebGUI.
  - Verified `/api/cron/settings/getJob` schema strictly limits `command` to registered action tokens.
- **CAN CODE FIX IT?** Partial. The automation can register the cron job once an action configuration file is deployed to the filesystem.
- **NEEDS USER/BUSINESS DECISION?** **YES.** Stakeholder must choose between:
  1. Providing SSH bootstrap credentials to deploy the power restore script and action definition to `/usr/local/opnsense/service/conf/actions.d/`.
  2. Or approving the retirement of this legacy custom shell script in favor of an OPNsense native power-fail/UPS service (e.g. `os-apcupsd` or `os-nut`).
- **NEEDS INPUT DATA?** Yes (the actual script content, since the old forum URL is dead).
- **GENUINE PLATFORM LIMITATION?** Yes, OPNsense cron security model prevents arbitrary command injection.
- **EXACT REMEDIATION:** If script is needed: Place script in project repo -> upload via SSH during bootstrap -> register action `actions_powerrestore.conf` -> create cron job via API.
- **EXACT ACCEPTANCE TEST:** Cron job appears in WebGUI `/ui/cron/` -> scheduled task triggers script execution -> second run returns `NO_OP`.

---

## 3. Master Gap Summary Table

| Module | Gap Classification | Can Code Fix? | Needs Decision? | Needs Data? | Platform Limitation? | Primary Blocker Description |
|---|---|---|---|---|---|---|
| **04** | NEEDS_BUSINESS_DECISION | Partial | YES | No | Yes | 23 legacy pfSense privileges have no exact OPNsense ACL equivalent. |
| **09** | NEEDS_BUSINESS_DECISION | YES | YES | No | No | Must formally select Kea vs Dnsmasq to eliminate dual-daemon UDP 67 collision. |
| **10** | NEEDS_INPUT_DATA | NO | YES | YES | No | 71 workbook reservations use stale `10.0.0.x` addresses on a `192.168.1.0/24` LAN. |
| **13** | NEEDS_INPUT_DATA / PLATFORM | NO | YES | YES | Yes | 17 workbook passwords contain `@`, which OPNsense FreeRADIUS schema strictly rejects. |
| **17** | GENUINE_PLATFORM_LIMITATION | YES | YES | No | Yes | pfBlockerNG does not exist in OPNsense; requires native Unbound DNSBL approval. |
| **18** | CODE_FIXABLE (RESOLVED) | YES | No | No | No | Bandwidth speeds populated from legacy config.ini; dry-run now clean. |
| **19** | NEEDS_BUSINESS_DECISION | YES | YES | No | No | Legacy ISP names (`ADSL_8MBPS_AIRTEL`, etc.) require sign-off on 2-WAN normalization. |
| **21** | CODE_FIXABLE | YES | No | No | Yes | Allowed MACs must be updated as attributes of the Zone object. |
| **22** | CODE_FIXABLE | YES | No | No | Yes | Allowed IPs must be updated as attributes of the Zone object. |
| **23** | CODE_FIXABLE | YES | No | No | No | Captive Portal + RADIUS integration depends on Modules 11 & 20. |
| **25** | GENUINE_PLATFORM_LIMITATION | Partial | YES | YES | Yes | OPNsense removed `/diag_command.php` and restricts cron to registered actions. |
