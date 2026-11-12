# Module 04 — Privilege Decision Resolution Plan

## Document Metadata
- **Target System**: OPNsense 26.7 (FreeBSD 14-CURRENT, amd64)
- **Scope**: Module 04 (Users, Groups & Privileges)
- **Safety Mode**: Read-Only (`dry_run = true`, `api.read_only = true`)
- **Live Live Query State**:
  - `admins`: `page-all`
  - `old_network_adm_grp`: No privileges assigned (empty)
  - `network_adm_grp`: No privileges assigned (empty)
  - `network_admin`: Direct user privileges empty (inherited from `network_adm_grp`)
- **Taxonomy Enforced**:
  - `EXACT_EQUIVALENT`: 4 privileges
  - `BROADER_EQUIVALENT`: 17 privileges
  - `NO_EQUIVALENT`: 5 privileges

---

## 1. Executive Summary & Security Governance

In pfSense, permissions were path-based regular expressions evaluated against legacy PHP scripts. In OPNsense 26.7, permissions are enforced via a Phalcon MVC ACL system with structured controller-action tokens.

### Critical Security Distinction: Deny vs Grant
In `pf_opn_xls.xls` (sheet `usergroups_previliges`), the column is labeled **"Previliges To Be Denied"**.
- In pfSense group definitions, assigned privileges functioned as grants (allow-lists).
- In OPNsense, group permissions are **purely additive grants**. Assigning a privilege token to a group grants all members access to that controller/page.
- If a legacy pfSense group was intended to *deny* `WebCfg - All pages`, mistakenly assigning `page-all` in OPNsense would grant **complete root administrative takeover**.
- Therefore, no broader privileges are automatically promoted or assigned to `network_adm_grp` or `old_network_adm_grp`.

---

## 2. Complete 26-Row Legacy Privilege Decision Matrix

| # | Legacy Privilege Text | Classification | OPNsense Exact ID / Name | Broader Candidate ID / Name | Why It Is Broader | Security Impact | Current Group Affected | Recommended Disposition |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :---: |
| **1** | `WebCfg - All pages` | **EXACT_EQUIVALENT** | `page-all`<br>(All pages) | N/A | 1:1 functional equivalent granting full WebGUI access | Root administrative control over firewall | `old_network_adm_grp` | **KEEP_EXACT** |
| **2** | `WebCfg - Services: Captive Portal` | **EXACT_EQUIVALENT** | `page-services-captiveportal`<br>(Services: Captive Portal) | N/A | 1:1 functional equivalent for core Captive Portal management | Administrative control over Captive Portal subsystem | `old_network_adm_grp` | **KEEP_EXACT** |
| **3** | `WebCfg - Services: FreeRADIUS` | **EXACT_EQUIVALENT** | `page-services-freeradius`<br>(Services: FreeRADIUS) | N/A | 1:1 functional equivalent for FreeRADIUS service management | Modifies RADIUS users, clients, and interfaces | `old_network_adm_grp` | **KEEP_EXACT** |
| **4** | `User - Config: Deny Config Write` | **EXACT_EQUIVALENT** | `user-config-readonly`<br>(System: Deny config write) | N/A | 1:1 functional equivalent restricting configuration commit | Restricts user to read-only configuration browsing | `old_network_adm_grp`<br>`network_adm_grp` | **KEEP_EXACT** |
| **5** | `WebCfg - Services: Cron package` | **BROADER_EQUIVALENT** | *None* | `page-system-cron`<br>(System: Settings: Cron) | In pfSense, managed only cron package jobs. In OPNsense, manages core system cron, backend configd actions, and periodic jobs. | High. Allows execution of arbitrary system actions as root. | `old_network_adm_grp` | **OMIT** |
| **6** | `WebCfg - System: User Manager` | **BROADER_EQUIVALENT** | *None* | `page-system-usermanager`<br>(System: Access: Management) | pfSense user manager was a standalone view. OPNsense token grants full access to create root users, edit groups, and assign privileges. | Critical. Privilege escalation to full administrator. | `old_network_adm_grp` | **OMIT** |
| **7** | `WebCfg - System: User Manager: Settings` | **BROADER_EQUIVALENT** | *None* | `page-system-usermanager`<br>(System: Access: Management) | OPNsense does not separate user settings from user management. | Critical. Modifies authentication servers and global auth parameters. | `old_network_adm_grp` | **OMIT** |
| **8** | `WebCfg - System: User Password Manager` | **BROADER_EQUIVALENT** | *None* | `page-system-usermanager-passwordmg`<br>(Lobby: Password) | In pfSense, restricted to current user. In OPNsense, provides access to the lobby password management page. | Low. Self-service credential update. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **9** | `WebCfg - Services: Captive Portal Zones` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | In pfSense, applied only to zone listing. OPNsense has no sub-privilege; parent token controls all CP features. | Medium. Grants full zone lifecycle management. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **10**| `WebCfg - Services: Captive Portal: Edit Zones` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Medium. Allows editing zone interfaces and auth rules. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **11**| `WebCfg - Services: Captive Portal: Allowed Hostnames` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Medium. Bypasses captive portal authentication for domains. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **12**| `WebCfg - Services: Captive Portal: Allowed IPs` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Medium. Bypasses captive portal authentication for IP ranges. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **13**| `WebCfg - Services: Captive Portal: Edit Allowed Hostnames` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Medium. Adds/removes allowed domain bypasses. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **14**| `WebCfg - Services: Captive Portal: Edit Allowed IPs` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Medium. Adds/removes allowed IP bypasses. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **15**| `WebCfg - Services: Captive Portal: Mac Addresses` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Medium. Views MAC pass-through lists. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **16**| `WebCfg - Services: Captive Portal: Edit MAC Addresses` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Medium. Adds/removes MAC pass-through devices. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **17**| `WebCfg - Services: Captive Portal: File Manager` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Medium. Uploads custom portal splash pages. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **18**| `WebCfg - Services: Captive Portal Voucher Rolls` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Medium. Accesses voucher roll configuration. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **19**| `WebCfg - Services: Captive Portal Vouchers` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Medium. Generates temporary guest vouchers. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **20**| `WebCfg - Status: Captive Portal` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Legacy was a read-only status page; OPNsense includes session termination actions. | Low/Medium. Allows terminating active client sessions. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **21**| `WebCfg - Status: Captive Portal Voucher Rolls` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Low. Views voucher roll usage statistics. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **22**| `WebCfg - Status: Captive Portal Vouchers` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Low. Views active/expired voucher lists. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **23**| `WebCfg - Status: Captive Portal: Expire Vouchers` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Low/Medium. Forces immediate voucher expiration. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **24**| `WebCfg - Status: Captive Portal: Test Vouchers` | **BROADER_EQUIVALENT** | *None* | `page-services-captiveportal`<br>(Services: Captive Portal) | Bundled into parent Captive Portal privilege. | Low. Tests voucher validity. | `old_network_adm_grp` | **APPROVE_BROADER** |
| **25**| `User - System: Copy files (scp)` | **NO_EQUIVALENT** | *None* | *None* | In pfSense, controlled by PAM/shell wrapper in WebGUI. In OPNsense, shell access is governed by the OS account login shell (`/bin/sh` vs `/sbin/nologin`). No WebGUI privilege exists. | Critical if granted at OS level; N/A in WebGUI. | `old_network_adm_grp`<br>`network_adm_grp` | **NO_EQUIVALENT** |
| **26**| `WebCfg - System: User Manager: Add Privileges` | **NO_EQUIVALENT** | *None* | *None* | In pfSense, had a dedicated subpage (`system_usermanager_addprivs.php`). In OPNsense, privilege assignment is an integrated modal within Access Management. | Critical if bundled into Access Management. | `old_network_adm_grp` | **NO_EQUIVALENT** |

---

## 3. Analysis of Groups and Live Security Posture

1. **`network_admin` (User)**:
   - Primary operational user account.
   - Assigned to group `network_adm_grp`.
   - Has zero direct privileges assigned in OPNsense (`priv: ""`), ensuring all rights derive from group membership.

2. **`network_adm_grp` (Active Group)**:
   - Contains `network_admin`.
   - In workbook row 28, lists `User - Config: Deny Config Write`.
   - In OPNsense live state, currently has zero privileges assigned.
   - Applying `user-config-readonly` ensures this user cannot write changes to firewall configuration.

3. **`old_network_adm_grp` (Legacy Group)**:
   - In workbook rows 2–27, lists the 26 privileges above under "Previliges To Be Denied".
   - In OPNsense live state, currently has zero privileges assigned.
   - Because OPNsense privilege assignment is an allow-list (grant), assigning `page-all` or broader privileges would grant administrative rights instead of denying them.

---

## 4. Minimum Stakeholder Decisions Required

To unblock Module 04:
1. Confirm whether `network_adm_grp` should receive `user-config-readonly` (read-only restriction).
2. Confirm whether `old_network_adm_grp` is a deprecated legacy group that should remain with **zero privileges** (recommended).
3. Review the machine-readable decisions in `docs/MODULE04_APPROVED_DECISIONS.json` and approve the recommended dispositions.
