"""
OPNsense Backup and Preflight Integrity Module
==============================================
Provides automated, reliable, and secure backup export, validation, and integrity
verification for OPNsense configurations using native REST API endpoints.

Endpoints used:
  - GET /api/core/backup/download/this (downloads current running config.xml)
  - GET /api/core/backup/backups/this (inspects revision history metadata)
  - GET /api/core/firmware/info (retrieves active firmware/product details)

Security & Safety:
  - Backups are written to local backups/ directory.
  - Secret fields (keys, hashes, passwords) are NEVER logged or printed.
  - Metadata JSON contains only cryptographic and structural verification info.
  - Fail-closed behavior: raises BackupError on any failure or invalid data.
"""

import os
import time
import json
import hashlib
import logging
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from libs.a_00_includes_functions import OPNsenseApiClient, ApiError


class BackupError(Exception):
    """Raised when backup acquisition, validation, or integrity verification fails."""
    pass


@dataclass
class BackupValidationResult:
    is_valid: bool
    size_bytes: int
    sha256: str
    hostname: str = ""
    domain: str = ""
    firmware_version: str = ""
    revision_time: str = ""
    revision_description: str = ""
    sections_found: Dict[str, bool] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


REQUIRED_XML_SECTIONS = [
    "system",
    "interfaces",
    "OPNsense",
]

MODULE_XML_PATHS = {
    "M01_M02_System_Interfaces": ["system", "interfaces"],
    "M04_Users_Groups": ["system/user"],
    "M05_Gateway_Groups": ["gateways/gateway_group"],
    "M06_Gateway_Monitor": ["OPNsense/Gateways/gateway_item"],
    "M07_M08_DNS_Unbound": ["OPNsense/unboundplus"],
    "M09_M10_DHCP_Kea": ["OPNsense/Kea/dhcp4"],
    "M11_M12_M13_FreeRADIUS": ["OPNsense/freeradius"],
    "M14_Watchdog_Monit": ["OPNsense/monit"],
    "M15_DynDNS": ["OPNsense/DynDNS"],
    "M16_WOL": ["wol"],
    "M17_DNSBL": ["OPNsense/unboundplus/dnsbl"],
    "M18_TrafficShaper": ["OPNsense/TrafficShaper"],
    "M19_Firewall": ["OPNsense/Firewall", "nat"],
    "M20_M21_M22_CaptivePortal": ["OPNsense/captiveportal"],
    "M23_M25_Cron": ["OPNsense/cron"],
}


def validate_backup_xml(xml_bytes: bytes) -> BackupValidationResult:
    """
    Validates that the downloaded backup bytes represent valid, non-empty OPNsense config.xml
    with expected root element and critical subsystems.
    """
    errors: List[str] = []
    if not xml_bytes or len(xml_bytes) == 0:
        errors.append("Backup content is empty (0 bytes).")
        return BackupValidationResult(
            is_valid=False,
            size_bytes=0,
            sha256="",
            errors=errors,
        )

    sha256_hash = hashlib.sha256(xml_bytes).hexdigest()
    size_bytes = len(xml_bytes)

    if size_bytes < 1024:
        errors.append(f"Backup size is suspiciously small ({size_bytes} bytes).")

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        errors.append(f"Failed to parse backup XML: {exc}")
        return BackupValidationResult(
            is_valid=False,
            size_bytes=size_bytes,
            sha256=sha256_hash,
            errors=errors,
        )

    if root.tag.lower() != "opnsense":
        errors.append(f"Unexpected root tag '{root.tag}' (expected 'opnsense').")

    # Check required top-level sections
    sections_found: Dict[str, bool] = {}
    for req_sec in REQUIRED_XML_SECTIONS:
        found = root.find(req_sec) is not None
        sections_found[req_sec] = found
        if not found:
            errors.append(f"Required configuration section <{req_sec}> is missing.")

    # Check module path coverage
    for mod_name, paths in MODULE_XML_PATHS.items():
        matched = False
        for p in paths:
            parts = p.split("/")
            curr = root
            for pt in parts:
                if curr is None:
                    break
                curr = curr.find(pt)
            if curr is not None:
                matched = True
                break
        sections_found[mod_name] = matched

    # Extract metadata fields
    hostname = ""
    domain = ""
    sys_elem = root.find("system")
    if sys_elem is not None:
        h_elem = sys_elem.find("hostname")
        if h_elem is not None and h_elem.text:
            hostname = h_elem.text.strip()
        d_elem = sys_elem.find("domain")
        if d_elem is not None and d_elem.text:
            domain = d_elem.text.strip()

    rev_time = ""
    rev_descr = ""
    rev_elem = root.find("revision")
    if rev_elem is not None:
        t_elem = rev_elem.find("time")
        if t_elem is not None and t_elem.text:
            rev_time = t_elem.text.strip()
        desc_elem = rev_elem.find("description")
        if desc_elem is not None and desc_elem.text:
            rev_descr = desc_elem.text.strip()

    is_valid = len(errors) == 0
    return BackupValidationResult(
        is_valid=is_valid,
        size_bytes=size_bytes,
        sha256=sha256_hash,
        hostname=hostname,
        domain=domain,
        revision_time=rev_time,
        revision_description=rev_descr,
        sections_found=sections_found,
        errors=errors,
    )


def verify_backup_artifacts(xml_path: str, sha256_path: str, metadata_path: str) -> bool:
    """
    Verifies that written backup files on disk are non-empty, match the SHA-256 digest,
    and have consistent metadata JSON.
    """
    if not os.path.exists(xml_path):
        raise BackupError(f"Backup XML file missing: {xml_path}")
    if not os.path.exists(sha256_path):
        raise BackupError(f"Backup SHA-256 file missing: {sha256_path}")
    if not os.path.exists(metadata_path):
        raise BackupError(f"Backup metadata file missing: {metadata_path}")

    # Verify SHA-256 on disk
    with open(xml_path, "rb") as f:
        content = f.read()
    if len(content) == 0:
        raise BackupError(f"Backup XML file on disk is empty: {xml_path}")

    computed_sha = hashlib.sha256(content).hexdigest()

    with open(sha256_path, "r", encoding="utf-8") as f:
        sha_line = f.read().strip()
    recorded_sha = sha_line.split()[0] if sha_line else ""

    if computed_sha != recorded_sha:
        raise BackupError(f"SHA-256 mismatch: computed={computed_sha} vs recorded={recorded_sha}")

    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    if metadata.get("sha256") != computed_sha:
        raise BackupError(f"Metadata SHA-256 mismatch: {metadata.get('sha256')} vs {computed_sha}")

    return True


def create_backup(
    config,
    context=None,
    output_dir: str = "backups",
    timestamp: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Acquires, validates, and archives a complete OPNsense configuration backup.

    Parameters:
      config: Loaded OPNsenseConfig instance.
      context: Optional RunContext with logger and api_client.
      output_dir: Local directory to store backups (default: 'backups').
      timestamp: Optional custom timestamp for testing/reproducibility.

    Returns:
      Dictionary containing status, artifact paths, sha256, and metadata summary.

    Raises:
      BackupError: If backup download, validation, or file writing fails.
    """
    logger = context.logger if context and context.logger else logging.getLogger("opnsense.backup")

    if not config.api.enabled:
        raise BackupError("Cannot perform OPNsense configuration backup: API is disabled in config.ini")
    if not config.api.key or not config.api.secret:
        raise BackupError("Cannot perform OPNsense configuration backup: API key/secret missing")

    api_client = context.api_client if context and context.api_client else None
    if api_client is None:
        from libs.a_00_includes_functions import build_api_client
        api_client = build_api_client(config, logger=logger)
    if api_client is None:
        raise BackupError("Failed to initialize OPNsense API client for backup")

    logger.info("backup_preflight_start base_url=%s", config.api.base_url)

    # 1. Query firmware version if accessible
    firmware_version = "UNKNOWN"
    try:
        fw_info = api_client.get("/api/core/firmware/info")
        if isinstance(fw_info, dict) and "product" in fw_info:
            firmware_version = fw_info["product"].get("product_version", "UNKNOWN")
    except Exception as exc:
        logger.warning("backup_firmware_query_notice error=%s", exc)

    # 2. Query latest backup history revision if accessible
    live_revision_id = ""
    try:
        history = api_client.get("/api/core/backup/backups/this")
        if isinstance(history, dict) and "items" in history and history["items"]:
            live_revision_id = history["items"][0].get("id", "")
    except Exception as exc:
        logger.warning("backup_history_query_notice error=%s", exc)

    # 3. Download configuration XML
    logger.info("backup_download_start endpoint=/api/core/backup/download/this")
    try:
        xml_bytes = api_client.download_bytes("/api/core/backup/download/this")
    except ApiError as exc:
        logger.error("backup_download_failed error=%s", exc)
        raise BackupError(f"Backup download failed: {exc}")
    except Exception as exc:
        logger.error("backup_download_unexpected_error error=%s", exc)
        raise BackupError(f"Unexpected error downloading backup: {exc}")

    # 4. Validate downloaded XML
    validation = validate_backup_xml(xml_bytes)
    validation.firmware_version = firmware_version
    if not validation.is_valid:
        error_msg = "; ".join(validation.errors)
        logger.error("backup_validation_failed errors=%s", error_msg)
        raise BackupError(f"Backup validation failed: {error_msg}")

    logger.info(
        "backup_validation_success size_bytes=%s sha256=%s hostname=%s.%s",
        validation.size_bytes,
        validation.sha256[:16] + "...",
        validation.hostname,
        validation.domain,
    )

    # 5. Determine artifact paths
    if timestamp is None:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    os.makedirs(output_dir, exist_ok=True)
    xml_filename = f"{timestamp}_opnsense_config.xml"
    sha_filename = f"{timestamp}_opnsense_config.sha256"
    meta_filename = f"{timestamp}_opnsense_config_metadata.json"

    xml_path = os.path.join(output_dir, xml_filename)
    sha_path = os.path.join(output_dir, sha_filename)
    meta_path = os.path.join(output_dir, meta_filename)

    # 6. Write XML artifact
    with open(xml_path, "wb") as f:
        f.write(xml_bytes)

    # 7. Write SHA-256 artifact
    with open(sha_path, "w", encoding="utf-8") as f:
        f.write(f"{validation.sha256}  {xml_filename}\n")

    # 8. Write Metadata artifact (strictly omitting secrets)
    metadata = {
        "backup_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "xml_filename": xml_filename,
        "file_size_bytes": validation.size_bytes,
        "sha256": validation.sha256,
        "firmware_version": firmware_version,
        "system_hostname": validation.hostname,
        "system_domain": validation.domain,
        "revision_time": validation.revision_time,
        "revision_description": validation.revision_description,
        "live_revision_id": live_revision_id,
        "modules_coverage": validation.sections_found,
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    # 9. Verify written artifacts on disk
    verify_backup_artifacts(xml_path, sha_path, meta_path)

    logger.info(
        "backup_complete xml_path=%s sha_path=%s meta_path=%s",
        xml_path,
        sha_path,
        meta_path,
    )

    return {
        "status": "SUCCESS",
        "timestamp": timestamp,
        "xml_path": xml_path,
        "sha256_path": sha_path,
        "metadata_path": meta_path,
        "size_bytes": validation.size_bytes,
        "sha256": validation.sha256,
        "firmware_version": firmware_version,
        "hostname": validation.hostname,
        "domain": validation.domain,
        "modules_coverage": validation.sections_found,
    }


def preflight_backup_check(config, context=None) -> Dict[str, Any]:
    """
    Mandatory production preflight verification.
    Executes a backup and confirms integrity before any writes are permitted.
    Fails closed if the backup fails.
    """
    logger = context.logger if context and context.logger else logging.getLogger("opnsense.preflight")
    logger.info("production_preflight_backup_initiated")
    try:
        result = create_backup(config=config, context=context)
        logger.info(
            "production_preflight_backup_passed xml_path=%s sha256=%s",
            result["xml_path"],
            result["sha256"][:16] + "...",
        )
        return result
    except Exception as exc:
        logger.error("production_preflight_backup_failed error=%s", exc)
        raise BackupError(f"Production preflight backup check failed: {exc}")
