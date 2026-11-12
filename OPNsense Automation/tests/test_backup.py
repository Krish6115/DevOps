import os
import json
import hashlib
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import OPNsenseApiClient, ApiError, build_context
from libs.opnsense_backup import (
    validate_backup_xml,
    verify_backup_artifacts,
    create_backup,
    preflight_backup_check,
    BackupError,
    BackupValidationResult,
)
from composite_run import run_preflight


SAMPLE_VALID_XML = b"""<?xml version="1.0"?>
<opnsense>
  <theme>opnsense</theme>
  <system>
    <hostname>OPNsense</hostname>
    <domain>localdomain</domain>
    <user>
      <name>root</name>
    </user>
  </system>
  <interfaces>
    <lan>
      <if>vtnet0</if>
      <ipaddr>192.168.1.1</ipaddr>
    </lan>
  </interfaces>
  <revision>
    <time>1789836585.02</time>
    <description>Test revision</description>
  </revision>
  <OPNsense>
    <Kea>
      <dhcp4>
        <reservations>
          <reservation>
            <hostname>test</hostname>
          </reservation>
        </reservations>
      </dhcp4>
    </Kea>
    <Firewall>
      <Filter>
        <rules>
          <rule>
            <description>Test rule</description>
          </rule>
        </rules>
      </Filter>
    </Firewall>
    <unboundplus>
      <hosts/>
      <dnsbl>
        <blocklist>
          <enabled>1</enabled>
        </blocklist>
      </dnsbl>
    </unboundplus>
    <captiveportal>
      <zones/>
    </captiveportal>
    <TrafficShaper>
      <pipes/>
    </TrafficShaper>
    <monit>
      <service/>
    </monit>
    <freeradius>
      <user/>
    </freeradius>
    <DynDNS>
      <accounts/>
    </DynDNS>
    <Gateways>
      <gateway_item/>
    </Gateways>
    <cron>
      <jobs/>
    </cron>
  </OPNsense>
  <gateways>
    <gateway_group/>
  </gateways>
  <wol>
    <wolentry/>
  </wol>
  <nat>
    <outbound/>
  </nat>
</opnsense>"""


class TestOpnsenseBackup(unittest.TestCase):

    def setUp(self):
        self.config = load_config("config.ini")

    def test_01_validate_valid_xml(self):
        """Test XML validation on well-formed, complete backup XML."""
        res = validate_backup_xml(SAMPLE_VALID_XML)
        self.assertTrue(res.is_valid)
        self.assertEqual(res.hostname, "OPNsense")
        self.assertEqual(res.domain, "localdomain")
        self.assertEqual(res.revision_time, "1789836585.02")
        self.assertEqual(res.revision_description, "Test revision")
        self.assertTrue(res.sections_found.get("system"))
        self.assertTrue(res.sections_found.get("interfaces"))
        self.assertTrue(res.sections_found.get("OPNsense"))
        self.assertTrue(res.sections_found.get("M09_M10_DHCP_Kea"))
        self.assertEqual(len(res.errors), 0)

    def test_02_empty_backup_fails(self):
        """Test validation fails closed on empty (0 bytes) content."""
        res = validate_backup_xml(b"")
        self.assertFalse(res.is_valid)
        self.assertIn("Backup content is empty", res.errors[0])

    def test_03_corrupted_xml_fails(self):
        """Test validation fails closed on invalid XML syntax."""
        res = validate_backup_xml(b"This is not XML <opnsense>")
        self.assertFalse(res.is_valid)
        self.assertTrue(any("parse backup XML" in err for err in res.errors))

    def test_04_wrong_root_tag_fails(self):
        """Test validation fails closed if root tag is not opnsense."""
        bad_xml = b"""<?xml version="1.0"?><pfsense><system/></pfsense>"""
        res = validate_backup_xml(bad_xml)
        self.assertFalse(res.is_valid)
        self.assertTrue(any("Unexpected root tag" in err for err in res.errors))

    def test_05_missing_required_section_fails(self):
        """Test validation fails closed if required section <interfaces> is missing."""
        incomplete_xml = b"""<?xml version="1.0"?>
        <opnsense>
          <system><hostname>test</hostname></system>
          <OPNsense/>
        </opnsense>"""
        res = validate_backup_xml(incomplete_xml)
        self.assertFalse(res.is_valid)
        self.assertTrue(any("<interfaces> is missing" in err for err in res.errors))

    def test_06_checksum_mismatch_verification(self):
        """Test artifact verification catches SHA-256 tamper/mismatch."""
        with tempfile.TemporaryDirectory() as tmpdir:
            xml_path = os.path.join(tmpdir, "test.xml")
            sha_path = os.path.join(tmpdir, "test.sha256")
            meta_path = os.path.join(tmpdir, "test_metadata.json")

            with open(xml_path, "wb") as f:
                f.write(SAMPLE_VALID_XML)
            with open(sha_path, "w") as f:
                f.write("0000000000000000000000000000000000000000000000000000000000000000  test.xml\n")
            with open(meta_path, "w") as f:
                json.dump({"sha256": "0000000000000000000000000000000000000000000000000000000000000000"}, f)

            with self.assertRaises(BackupError) as ctx:
                verify_backup_artifacts(xml_path, sha_path, meta_path)
            self.assertIn("SHA-256 mismatch", str(ctx.exception))

    def test_07_successful_mock_backup(self):
        """Test end-to-end backup creation workflow with mock transport."""
        def mock_transport(method, path, payload):
            if path == "/api/core/firmware/info":
                return {"product": {"product_version": "26.7.4_1"}}
            if path == "/api/core/backup/backups/this":
                return {"items": [{"id": "config-test.xml"}]}
            if path == "/api/core/backup/download/this":
                return SAMPLE_VALID_XML
            return {}

        with tempfile.TemporaryDirectory() as tmpdir:
            client = OPNsenseApiClient("https://127.0.0.1", "key", "secret", transport=mock_transport)
            context = build_context(self.config, "test.backup", transport=mock_transport)
            context.api_client = client

            result = create_backup(self.config, context=context, output_dir=tmpdir, timestamp="test_ts")
            self.assertEqual(result["status"], "SUCCESS")
            self.assertTrue(os.path.exists(result["xml_path"]))
            self.assertTrue(os.path.exists(result["sha256_path"]))
            self.assertTrue(os.path.exists(result["metadata_path"]))

            # Verify metadata does not contain secrets
            with open(result["metadata_path"], "r") as f:
                meta = json.load(f)
            self.assertEqual(meta["firmware_version"], "26.7.4_1")
            self.assertEqual(meta["system_hostname"], "OPNsense")
            self.assertNotIn("key", meta)
            self.assertNotIn("secret", meta)
            self.assertNotIn("password", meta)

    def test_08_api_http_failure_raises_backup_error(self):
        """Test API HTTP 500 error raises BackupError (fails closed)."""
        def failing_transport(method, path, payload):
            if path == "/api/core/backup/download/this":
                raise ApiError("OPNsense API HTTP error 500 for /api/core/backup/download/this")
            return {}

        with tempfile.TemporaryDirectory() as tmpdir:
            client = OPNsenseApiClient("https://127.0.0.1", "key", "secret", transport=failing_transport)
            context = build_context(self.config, "test.backup", transport=failing_transport)
            context.api_client = client

            with self.assertRaises(BackupError) as ctx:
                create_backup(self.config, context=context, output_dir=tmpdir)
            self.assertIn("Backup download failed", str(ctx.exception))

    def test_09_auth_failure_raises_backup_error(self):
        """Test API 401 Unauthorized raises BackupError (fails closed)."""
        def auth_fail_transport(method, path, payload):
            raise ApiError("OPNsense API HTTP error 401 for /api/core/backup/download/this")

        with tempfile.TemporaryDirectory() as tmpdir:
            client = OPNsenseApiClient("https://127.0.0.1", "key", "secret", transport=auth_fail_transport)
            context = build_context(self.config, "test.backup", transport=auth_fail_transport)
            context.api_client = client

            with self.assertRaises(BackupError) as ctx:
                create_backup(self.config, context=context, output_dir=tmpdir)
            self.assertIn("Backup download failed", str(ctx.exception))

    def test_10_preflight_fails_closed_in_production_mode(self):
        """Test run_preflight halts execution if backup fails in CONTROLLED_WRITE mode."""
        def failing_transport(method, path, payload):
            raise ApiError("Backup endpoint failed")

        context = build_context(self.config, "test.preflight", transport=failing_transport)
        client = OPNsenseApiClient("https://127.0.0.1", "key", "secret", transport=failing_transport, read_only=False)
        context.api_client = client

        # Create mock config with dry_run=False and read_only=False (controlled write mode)
        mock_cfg = MagicMock()
        mock_cfg.dry_run = False
        mock_cfg.api.read_only = False
        mock_cfg.api.enabled = True
        mock_cfg.api.key = "key"
        mock_cfg.api.secret = "secret"

        with self.assertRaises(BackupError):
            run_preflight(mock_cfg, context)

    def test_11_backup_preservation_no_overwrite(self):
        """Test backups with unique timestamps do not overwrite prior backups."""
        def mock_transport(method, path, payload):
            if path == "/api/core/backup/download/this":
                return SAMPLE_VALID_XML
            return {}

        with tempfile.TemporaryDirectory() as tmpdir:
            client = OPNsenseApiClient("https://127.0.0.1", "key", "secret", transport=mock_transport)
            context = build_context(self.config, "test.backup", transport=mock_transport)
            context.api_client = client

            res1 = create_backup(self.config, context=context, output_dir=tmpdir, timestamp="ts_001")
            res2 = create_backup(self.config, context=context, output_dir=tmpdir, timestamp="ts_002")

            self.assertTrue(os.path.exists(res1["xml_path"]))
            self.assertTrue(os.path.exists(res2["xml_path"]))
            self.assertNotEqual(res1["xml_path"], res2["xml_path"])


if __name__ == "__main__":
    unittest.main()
