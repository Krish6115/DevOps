# Module 04 — Privilege Decision Required

**Date:** 2026-09-17  
**Appliance:** OPNsense 26.7 (`https://192.168.1.1`)  
**Scope:** Module 04 (Users / Groups / Privileges)  
**Taxonomy Enforced:** `EXACT`, `BROADER`, `NO_EQUIVALENT`

---

## 1. Executive Summary
In legacy pfSense, privileges were enforced via URL patterns against PHP pages. In OPNsense 26.7, permissions are enforced via a Phalcon MVC ACL system with controller-action tokens.

To ensure safety and prevent privilege escalation:
- **`EXACT`** mappings are **automatically applied** to groups (`network_adm_grp`, `old_network_adm_grp`).
- **`BROADER`** and **`NO_EQUIVALENT`** permissions are **strictly isolated** into this decision register.
- User (`network_admin`) and group objects are safely provisioned independently, decoupling identity management from granular privilege approval.

---

## 2. Complete Privilege Mapping Matrix (26 Legacy Privileges)

| # | Legacy pfSense Privilege | OPNsense Privilege ID | OPNsense Name / Controller | Classification | Automated Action |
|---|---|---|---|---|---|
| 1 | `WebCfg - All pages` | `page-all` | All pages | **EXACT** | **Automatically Applied** |
| 2 | `WebCfg - Services: Captive Portal` | `page-services-captiveportal` | Services: Captive Portal | **EXACT** | **Automatically Applied** |
| 3 | `WebCfg - Services: FreeRADIUS` | `page-services-freeradius` | Services: FreeRADIUS | **EXACT** | **Automatically Applied** |
| 4 | `User - Config: Deny Config Write` | `user-config-readonly` | System: Deny config write | **EXACT** | **Automatically Applied** |
| 5 | `WebCfg - Services: Cron package` | `page-system-cron` | System: Settings: Cron | **BROADER** | Isolated (Requires Sign-Off) |
| 6 | `WebCfg - System: User Manager` | `page-system-usermanager` | System: Access: Management | **BROADER** | Isolated (Requires Sign-Off) |
| 7 | `WebCfg - System: User Manager: Settings` | `page-system-usermanager` | System: Access: Management | **BROADER** | Isolated (Requires Sign-Off) |
| 8 | `WebCfg - System: User Password Manager` | `page-system-usermanager-passwordmg` | Lobby: Password | **BROADER** | Isolated (Requires Sign-Off) |
| 9 | `WebCfg - Services: Captive Portal Zones` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 10 | `WebCfg - Services: Captive Portal: Edit Zones` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 11 | `WebCfg - Services: Captive Portal: Allowed Hostnames` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 12 | `WebCfg - Services: Captive Portal: Allowed IPs` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 13 | `WebCfg - Services: Captive Portal: Edit Allowed Hostnames` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 14 | `WebCfg - Services: Captive Portal: Edit Allowed IPs` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 15 | `WebCfg - Services: Captive Portal: Mac Addresses` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 16 | `WebCfg - Services: Captive Portal: Edit MAC Addresses` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 17 | `WebCfg - Services: Captive Portal: File Manager` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 18 | `WebCfg - Services: Captive Portal Voucher Rolls` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 19 | `WebCfg - Services: Captive Portal Vouchers` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 20 | `WebCfg - Status: Captive Portal` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 21 | `WebCfg - Status: Captive Portal Voucher Rolls` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 22 | `WebCfg - Status: Captive Portal Vouchers` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 23 | `WebCfg - Status: Captive Portal: Expire Vouchers` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 24 | `WebCfg - Status: Captive Portal: Test Vouchers` | `page-services-captiveportal` | Services: Captive Portal | **BROADER** | Isolated (Covered by CP parent) |
| 25 | `User - System: Copy files (scp)` | None | OS-level SSH restriction | **NO_EQUIVALENT** | Isolated (No WebGUI ACL) |
| 26 | `WebCfg - System: User Manager: Add Privileges` | None | Built into User Management | **NO_EQUIVALENT** | Isolated (No dedicated subpage) |

---

## 3. Required Stakeholder Action
To approve the broader permissions:
1. Review the 20 **BROADER** permissions listed above.
2. If full administrative delegation is intended for `network_admin`, confirm that granting `page-all` or the broader controller tokens is approved.
3. If granular access is required, define whether `page-system-usermanager` and `page-system-cron` should be added to `network_adm_grp`.
