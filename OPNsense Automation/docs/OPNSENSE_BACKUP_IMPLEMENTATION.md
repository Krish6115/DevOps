# OPNsense Preflight Backup Implementation Architecture

**Target Firewall:** OPNsense 26.7.4_1  
**Project Workspace:** `C:\Users\Admin\Desktop\Opnsense`  
**Core Implementation File:** [`libs/opnsense_backup.py`](file:///c:/Users/Admin/Desktop/Opnsense/libs/opnsense_backup.py)  
**Composite Integration:** [`composite_run.py`](file:///c:/Users/Admin/Desktop/Opnsense/composite_run.py)  
**Date:** 2026-09-22  

---

## 1. Overview

The OPNsense preflight backup mechanism establishes an automated, deterministic, and cryptographically verified snapshot of the firewall configuration prior to executing any production module write. It removes the production blocker by ensuring that a full system rollback artifact is captured and validated on disk before any mutable API call can occur.

---

## 2. Architecture & Component Structure

```
                      +-----------------------------+
                      |       composite_run.py      |
                      |   (Production Composite)    |
                      +--------------+--------------+
                                     |
                         [ Preflight Verification ]
                                     |
                                     v
                      +-----------------------------+
                      |    run_preflight(config)    |
                      |  - Verify safety state      |
                      |  - Check write permissions  |
                      +--------------+--------------+
                                     |
                        [ If CONTROLLED_WRITE ]
                                     |
                                     v
                      +-----------------------------+
                      |   libs/opnsense_backup.py   |
                      |   preflight_backup_check()  |
                      +--------------+--------------+
                                     |
       +-----------------------------+-----------------------------+
       |                             |                             |
       v                             v                             v
[ GET Firmware Info ]     [ GET Revision History ]     [ Download config.xml ]
/api/core/firmware/info   /api/core/backup/backups/this /api/core/backup/download/this
       |                             |                             |
       +-----------------------------+-----------------------------+
                                     |
                                     v
                      +-----------------------------+
                      |    validate_backup_xml()    |
                      |  - Check non-empty (>1 KB)  |
                      |  - Parse ElementTree        |
                      |  - Verify root <opnsense>   |
                      |  - Verify required sections |
                      |  - Verify M01-25 coverage   |
                      |  - Compute SHA-256 digest   |
                      +--------------+--------------+
                                     |
                         [ Pass / Fail-Closed ]
                                     |
                                     v
                      +-----------------------------+
                      | Write Artifacts to backups/ |
                      |  1. <timestamp>_config.xml  |
                      |  2. <timestamp>_config.sha  |
                      |  3. <timestamp>_meta.json   |
                      +--------------+--------------+
                                     |
                                     v
                      +-----------------------------+
                      |  verify_backup_artifacts()  |
                      |  - Re-read disk files       |
                      |  - Verify SHA-256 match     |
                      |  - Verify JSON consistency  |
                      +--------------+--------------+
                                     |
                      [ Preflight Check Verified ]
                                     |
                                     v
                      +-----------------------------+
                      | Execute Modules 01 - 25     |
                      +-----------------------------+
```

---

## 3. Storage Model & Artifacts

All backup artifacts are created in the local `backups/` directory using an immutable timestamp prefix (`YYYYMMDD_HHMMSS`):

1. **Configuration XML (`<timestamp>_opnsense_config.xml`)**:
   - The verbatim, uncompressed running configuration downloaded from OPNsense.
   - Contains all traditional sections (`system`, `interfaces`, `filter`, `nat`, `gateways`, `wol`) and modern MVC models (`OPNsense/Kea`, `OPNsense/Firewall`, `OPNsense/unboundplus`, `OPNsense/captiveportal`, `OPNsense/monit`, `OPNsense/freeradius`, `OPNsense/DynDNS`, `OPNsense/TrafficShaper`, `OPNsense/cron`).

2. **Cryptographic Checksum (`<timestamp>_opnsense_config.sha256`)**:
   - Standard Unix-formatted SHA-256 digest: `<sha256_hex>  <filename>`.
   - Allows external verification via standard tools (`sha256sum -c`).

3. **Verification Metadata (`<timestamp>_opnsense_config_metadata.json`)**:
   - Machine-readable JSON summary of the backup containing:
     - UTC creation timestamp.
     - Filename and file size in bytes.
     - SHA-256 digest.
     - OPNsense product and firmware version (`26.7.4_1`).
     - Hostname and domain.
     - Last configuration revision timestamp and description.
     - Live configuration ID (`config-<timestamp>.xml`).
     - Module configuration coverage dictionary (`modules_coverage`).
   - **Zero Secret Exposure**: Contains no API keys, secrets, passwords, or hashes.

---

## 4. Security & Safety Controls

1. **Version Control Exclusion**:
   - `.gitignore` explicitly excludes `backups/` and `*.sha256` to prevent accidental commits of operational firewall configurations.
2. **Log Redaction & Cleanliness**:
   - Backups are processed in binary and ElementTree streams; raw XML containing credentials is never logged or dumped to console.
   - Metadata files store structural and cryptographic hashes, omitting sensitive attribute values.
3. **Read-Only / Safe Mode Compliance**:
   - The backup acquisition uses exclusively HTTP `GET` requests (`/api/core/backup/download/this`, `/api/core/backup/backups/this`, `/api/core/firmware/info`).
   - It performs zero configuration writes, does not invalidate active sessions, and does not trigger service reloads.
4. **Preservation of Existing Backups**:
   - Each backup generates unique timestamped filenames. Previous backups are never overwritten or deleted automatically.

---

## 5. Fail-Closed Enforcement

The implementation adheres to strict fail-closed semantics:
- If the HTTP status is not 200, an `ApiError` is raised.
- If the downloaded payload is empty (0 bytes) or under 1,024 bytes, a `BackupError` is raised.
- If the XML fails to parse or lacks the `<opnsense>` root element, a `BackupError` is raised.
- If any required core section (`system`, `interfaces`, `OPNsense`) is missing, a `BackupError` is raised.
- If the SHA-256 recalculated from the written disk file does not match the computed digest, a `BackupError` is raised.
- In `composite_run.py`, any `BackupError` halts execution immediately before Module 01 is invoked.
