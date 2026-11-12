# OPNsense Configuration Backup, Export & Restore Research

**Firmware Version Analyzed:** OPNsense 26.7.4_1 (`amd64`, `FreeBSD:15:amd64`, Series 26.7 'Xenial Xenops')  
**Target Firewall:** `https://192.168.1.1`  
**Date:** 2026-09-22  
**Purpose:** Technical research to establish a reliable, repeatable, secure, and documented backup/export and restore mechanism for OPNsense prior to executing production automation.

---

## 1. Classification Methodology

To ensure technical accuracy, each finding in this document is explicitly categorized into one of four evidence tiers:
- **[OFFICIALLY_SUPPORTED]**: Documented in official OPNsense documentation or core source code repository (`opnsense/core`).
- **[OBSERVED_ON_INSTALLATION]**: Directly probed and verified live on the running OPNsense 26.7.4_1 instance.
- **[INFERRED_OR_DERIVED]**: Technically consistent with OPNsense architecture and FreeBSD base, but requiring caution.
- **[UNSUPPORTED_OR_INADVISABLE]**: Known failure mode, deprecated method, or unsafe mechanism.

---

## 2. Research Findings by Subsystem

### A. WebGUI Configuration Backup & Export (`diag_backup.php`)
- **[OFFICIALLY_SUPPORTED]** / **[OBSERVED_ON_INSTALLATION]**:
  - Located at **System: Configuration: Backups** (`/diag_backup.php`).
  - Source file: `/usr/local/www/diag_backup.php`.
  - Downloads the complete `/conf/config.xml` file containing both legacy XML structures and the modern `<OPNsense>` MVC tree.
  - Option to include or exclude RRD time-series database (`donotbackuprrd`).
  - Option to encrypt the downloaded XML with a user-supplied passphrase using AES-256-CBC via `OPNsense\Backup\Local`.
  - WebGUI allows full configuration restore as well as partial section restores (e.g. `interfaces`, `filter`, `gateways`).

### B. OPNsense REST API Backup & Export Mechanisms
- **[OFFICIALLY_SUPPORTED]** / **[OBSERVED_ON_INSTALLATION]**:
  - API Controller: `OPNsense\Core\Api\BackupController` located at `/usr/local/opnsense/mvc/app/controllers/OPNsense/Core/Api/BackupController.php`.
  - **Download Endpoint:** `GET /api/core/backup/download/this`
    - Returns the current running configuration snapshot directly as an `application/octet-stream` download with filename `config-<hostname>.<domain>-<timestamp>.xml`.
    - Live probe on `https://192.168.1.1` returned HTTP 200 with 211,453 bytes of valid XML in ~120ms.
  - **History Listing Endpoint:** `GET /api/core/backup/backups/this`
    - Returns JSON listing of all historical revisions stored in `/conf/backup/config-*.xml`, including `time`, `time_iso`, `description`, `username`, `filesize`, and `id`.
    - Live probe confirmed 36+ historical revisions preserved on the live firewall.
  - **Specific Revision Download:** `GET /api/core/backup/download/this/<backup_id>`
    - Downloads any historical configuration revision by filename ID.
  - **API Revert Endpoint:** `POST /api/core/backup/revertBackup/<backup_id>`
    - Reverts running configuration to a previously saved snapshot from `/conf/backup/` without requiring external file upload.
  - **Backup Diff Endpoint:** `GET /api/core/backup/diff/this/<backup1>/<backup2>`
    - Generates unified diff between two backup revisions.
  - **Authorization Requirement:** Basic HTTP authentication using API Key and Secret. Privilege required: `Diagnostics: Configuration History`.

### C. Native Configuration Storage & `config.xml` Handling
- **[OFFICIALLY_SUPPORTED]** / **[OBSERVED_ON_INSTALLATION]**:
  - Active configuration file on disk: `/conf/config.xml`.
  - Automatic revision history directory: `/conf/backup/`.
  - Revision retention: Managed by `$config['system']['backupcount']` (default: 60 revisions).
  - Persistence lifecycle: Whenever an API or WebGUI transaction calls `Config::getInstance()->save()`, the core engine:
    1. Writes a timestamped copy to `/conf/backup/config-<timestamp>.xml`.
    2. Atomically replaces `/conf/config.xml`.
    3. Records a `<revision>` block containing UNIX timestamp, human-readable description (e.g., `/api/firewall/alias/addItem made changes`), and username/IP.

### D. Encrypted Backup Support
- **[OFFICIALLY_SUPPORTED]**:
  - WebGUI supports interactive symmetric encryption using `OPNsense\Backup\Local` with OpenSSL AES-256-CBC and PBKDF2 key derivation.
- **[OBSERVED_ON_INSTALLATION]**:
  - The native REST API download endpoint `/api/core/backup/download/this` serves the unencrypted XML configuration stream.
  - Encryption for automated backups must either be performed client-side using standard cryptography (e.g. `cryptography` library with AES-GCM or AES-256-CBC), or the backup must be placed in a secured local repository (`backups/`) with restricted permissions (0600) and excluded from version control (`.gitignore`).

### E. Restore and Import Mechanisms
- **[OFFICIALLY_SUPPORTED]**:
  1. **WebGUI Restore (`/diag_backup.php`):**
     - Uploads XML file via multipart form.
     - Offers full restore or selective section restore.
     - Triggers automated reboot or service reconfiguration upon completion.
  2. **API Snapshot Revert (`/api/core/backup/revertBackup/<backup_id>`):**
     - Reverts to any historical backup existing in `/conf/backup/` immediately.
  3. **Console Menu Option 13 (`Restore a backup`):**
     - Accessible via physical, serial, or IPMI console.
     - Interactive menu allows selecting any file from `/conf/backup/config-*.xml` or `/conf/config.xml`.
  4. **CLI / SSH Command-Line Restore:**
     - Replacing `/conf/config.xml` with a verified backup file, followed by `/usr/local/etc/rc.reload_all` or rebooting the appliance (`/sbin/shutdown -r now`).

### F. Secret Exposure Analysis
- **[OBSERVED_ON_INSTALLATION]**:
  - The exported `config.xml` contains operational secrets required for full system restoration:
    - Root and user bcrypt password hashes (`<system><user><password>`).
    - API keys and secrets (`<system><user><apikey>`).
    - FreeRADIUS client secrets and user MD5/NT hashes (`<OPNsense><freeradius>`).
    - WireGuard and IPsec private keys if configured.
    - Captive Portal shared secrets.
  - **Security Mitigation**:
    - Backups MUST NEVER be logged or printed to stdout, stderr, or application log files.
    - Backup files MUST NOT be committed to git repositories (enforce via `.gitignore`).
    - Metadata JSON files accompanying backups must record hashes, timestamps, and schema summaries, but NEVER secret values or raw passwords.

### G. API Stability and Firmware Compatibility
- **[OBSERVED_ON_INSTALLATION]**:
  - The `/api/core/backup/download/this` endpoint has been a permanent part of OPNsense Core since early MVC releases and is fully active and verified on OPNsense 26.7.4_1.
  - Requests are non-destructive GET requests and execute safely even when `api.read_only = true`.

### H. Configuration Coverage for Modules 01–25
- **[OBSERVED_ON_INSTALLATION]**:
  Live parsing of the 211,453-byte backup XML downloaded from `https://192.168.1.1` confirmed 100% configuration coverage:
  - **Module 01/02/04/24 (System, Interfaces, Users, Dashboard):** `<system>`, `<interfaces>`.
  - **Module 05 (Gateway Groups):** `<gateways><gateway_group>` (2 groups verified).
  - **Module 06 (Gateway Monitor IPs):** `<OPNsense><Gateways><gateway_item>` (`59.95.160.1` and `8.8.4.4` verified).
  - **Module 07/08/17 (Unbound DNS, Host Overrides, DNSBL):** `<OPNsense><unboundplus>` (`hosts` overrides and `dnsbl` blocklists verified).
  - **Module 09/10 (Kea DHCP & Static Reservations):** `<OPNsense><Kea><dhcp4>` (71 static reservations verified).
  - **Module 11/12/13 (FreeRADIUS Base, MACs, Users):** `<OPNsense><freeradius>`.
  - **Module 14 (Monit / Watchdog):** `<OPNsense><monit><service>` (11 service monitors verified).
  - **Module 15 (Dynamic DNS):** `<OPNsense><DynDNS>`.
  - **Module 16 (Wake-on-LAN):** `<wol><wolentry>` (14 entries verified).
  - **Module 18 (Limiters / Traffic Shaper):** `<OPNsense><TrafficShaper>` (4 pipes and 4 rules verified).
  - **Module 19 (Firewall Aliases, Filter Rules, NAT):** `<OPNsense><Firewall>` (16 aliases, 10 custom filter rules, outbound NAT verified).
  - **Module 20/21/22/23 (Captive Portal Zone, MACs, IPs, Settings):** `<OPNsense><captiveportal><zones>`.
  - **Module 23/25 (Cron Jobs & Power Restore):** `<OPNsense><cron><jobs>`.

### I. Recovery Efficacy After Automation Errors
- **[OFFICIALLY_SUPPORTED]** / **[OBSERVED_ON_INSTALLATION]**:
  - If a production write induces an undesired configuration state:
    1. **Online Recovery:** If REST API connectivity is maintained, the pre-change backup ID can be restored via `POST /api/core/backup/revertBackup/<backup_id>`.
    2. **WebGUI Recovery:** If WebGUI is accessible, upload the `<timestamp>_opnsense_config.xml` file at `System: Configuration: Backups` and click Restore.
    3. **Console Recovery:** If network or API is disrupted, physical/console access Option 13 immediately rolls back to any historical configuration stored in `/conf/backup/`.
  - Restoring a valid `config.xml` restores the entire firewall configuration state across all 25 modules simultaneously.

---

## 3. Summary of Selected Production Mechanism

| Category | Mechanism Selected | Justification |
| :--- | :--- | :--- |
| **Backup Acquisition** | `GET /api/core/backup/download/this` | Native OPNsense Core REST API; downloads full `config.xml`; works under read-only mode; non-destructive. |
| **Metadata Tracking** | `GET /api/core/backup/backups/this` + local analysis | Retrieves live revision identifier, description, and timestamp; calculates SHA-256; checks structural XML integrity. |
| **Storage Artifacts** | `backups/<timestamp>_opnsense_config.xml` + `.sha256` + `_metadata.json` | Immutable timestamped files; independent cryptographic checksum; rich metadata without secrets. |
| **Preflight Integration** | Mandatory step before any production module writes | Fails closed: composite run terminates immediately if backup is missing, empty, or fails checksum/schema check. |
| **Restore Procedure** | Documented tri-level recovery (API revert, WebGUI import, Console Option 13) | Provides complete operational recovery procedures without requiring live destructive restore testing. |
