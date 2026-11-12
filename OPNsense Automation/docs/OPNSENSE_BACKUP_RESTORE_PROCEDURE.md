# OPNsense Disaster Recovery & Configuration Restore Procedure

**Target System:** OPNsense 26.7.4_1  
**Project Workspace:** `C:\Users\Admin\Desktop\Opnsense`  
**Backup Artifact Directory:** [`backups/`](file:///c:/Users/Admin/Desktop/Opnsense/backups)  
**Date:** 2026-09-22  

---

## 1. Overview & Validation Status

- **BACKUP VALIDATION:** COMPLETE
- **RESTORE PROCEDURE:** DOCUMENTED
- **RESTORE EXECUTION TEST:** NOT PERFORMED
- **REASON:** No isolated OPNsense VM/clone was available and live destructive restore testing was prohibited.
- **Important Note:** End-to-end restore validation has NOT been executed on the live production firewall. The procedures below document official, supported recovery mechanisms for operational readiness.

This document provides step-by-step operational recovery instructions for restoring an OPNsense firewall configuration in the event that an automated production write causes an unexpected or undesirable system state.

Depending on the operational reachability of the firewall, recovery can be performed via three standard tiers:
1. **Tier 1 (Fastest / Online):** REST API Snapshot Revert
2. **Tier 2 (Interactive Web):** WebGUI XML Configuration Restore
3. **Tier 3 (Out-of-Band / Disconnected):** Physical / Serial / IPMI Console Menu


---

## 2. Recovery Procedures

### Method 1: REST API Instant Snapshot Revert (Tier 1)
*Use this method when REST API access is still functioning and you wish to revert immediately to the pre-production snapshot stored in the firewall's internal `/conf/backup/` history.*

1. **Identify the Pre-Production Backup ID**:
   Inspect the backup metadata JSON file generated during the preflight backup (e.g. `backups/<timestamp>_opnsense_config_metadata.json`):
   ```json
   "live_revision_id": "config-1789836585.018.xml"
   ```
2. **Execute Revert API Call**:
   Using Python or curl, issue an authenticated POST request:
   ```bash
   curl -k -u "$OPNSENSE_API_KEY:$OPNSENSE_API_SECRET" \
     -X POST \
     https://192.168.1.1/api/core/backup/revertBackup/config-1789836585.018.xml
   ```
   Or using Python with project helpers:
   ```python
   from libs.a_00_includes_config import load_config
   from libs.a_00_includes_functions import build_api_client

   cfg = load_config()
   client = build_api_client(cfg)
   response = client.post("/api/core/backup/revertBackup/config-1789836585.018.xml")
   print("Revert Status:", response)
   # Expected response: {"status": "reverted"}
   ```
3. **Trigger Service Reconfiguration / Reload**:
   ```python
   client.post("/api/core/system/reboot") # or reconfigure services
   ```

---

### Method 2: WebGUI XML Configuration Import (Tier 2)
*Use this method when the OPNsense WebGUI is reachable via browser at `https://192.168.1.1`.*

1. **Locate Backup File**:
   Identify the local XML backup in `backups/<timestamp>_opnsense_config.xml`.
2. **Access WebGUI**:
   Log in to `https://192.168.1.1` with administrative credentials.
3. **Navigate to Backups**:
   Go to **System > Configuration > Backups** (`https://192.168.1.1/diag_backup.php`).
4. **Upload Configuration**:
   - In the **Restore Configuration** section:
     - **Restore Area:** Select `ALL` (full restore).
     - **Configuration file:** Click *Browse* and select `backups/<timestamp>_opnsense_config.xml`.
     - **Reboot this firewall:** Check the box (Recommended to ensure clean kernel and subsystem reload).
     - Click **Restore Configuration**.
5. **System Reload**:
   The firewall will parse the XML, update `/conf/config.xml`, record a new revision, and reboot. Once rebooted (typically ~60 seconds), verify connectivity.

---

### Method 3: Out-of-Band / Physical Console Menu (Tier 3)
*Use this method if network connectivity, WebGUI, or API access has been completely severed.*

1. **Connect Console**:
   Attach directly via physical monitor and keyboard, serial console (115200 baud), or Proxmox / IPMI virtual console.
2. **Access Menu**:
   You will see the standard OPNsense console menu:
   ```
   *** OPNsense 26.7.4_1 (amd64) ***

   0) Logout                     7) Ping host
   1) Assign interfaces          8) Shell
   2) Set interface IP address   9) pfTop
   3) Reset web GUI password    10) Filter logs
   4) Reset to factory defaults 11) Restart web GUI
   5) Power off system          12) Upgrade from console
   6) Reboot system             13) Restore a backup
   ```
3. **Select Option 13 (`Restore a backup`)**:
   Type `13` and press **Enter**.
4. **Choose Backup File**:
   A list of historical configuration files stored in `/conf/backup/config-*.xml` will be displayed with dates and descriptions.
   - Select the number corresponding to the preflight backup timestamp.
   - Confirm the restore prompt.
5. **Reboot**:
   Type `6` and press **Enter** to reboot the firewall with the restored configuration.

---

### Method 4: Direct CLI / SSH Recovery (Tier 4)
*Use this method if SSH shell access is available.*

1. **Copy Backup XML to Firewall**:
   ```bash
   scp backups/<timestamp>_opnsense_config.xml root@192.168.1.1:/conf/config.xml
   ```
2. **Reload / Reboot via SSH**:
   ```bash
   ssh root@192.168.1.1 "/usr/local/etc/rc.reload_all"
   # Or full reboot:
   ssh root@192.168.1.1 "/sbin/shutdown -r now"
   ```

---

## 3. Post-Restore Verification Checklist

After restoring:
1. Verify LAN ping: `ping 192.168.1.1`.
2. Verify WebGUI access: `https://192.168.1.1`.
3. Verify REST API connectivity: `GET /api/core/system/status`.
4. Verify critical host reservations (Module 10):
   - `proxmoxA` -> `192.168.1.20`
   - `proxmoxj` -> `192.168.1.21`
   - `Legend` -> `192.168.1.25`
   - `Tulip` -> `192.168.1.26`
   - `xamppserver` -> `192.168.1.30`
5. Verify Multi-WAN Gateway Groups (Module 05): `100MTATA_Th_40MAIRTEL` & `40MAIRTEL_Th_100MTATA`.
6. Verify Unbound DNS resolution (Module 07).
