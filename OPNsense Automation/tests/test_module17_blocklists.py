import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs import a_17_opnsenseBlocklists
from test_config import VALID_CONFIG


class Module17BlocklistsTests(unittest.TestCase):
    def setUp(self):
        self.tmp_files = []

    def tearDown(self):
        for path in self.tmp_files:
            if os.path.exists(path):
                try:
                    os.unlink(path)
                except Exception:
                    pass

    def config(self, extra_ini=""):
        import configparser
        p = configparser.ConfigParser()
        p.read_string(VALID_CONFIG)
        if extra_ini.strip():
            extra_p = configparser.ConfigParser()
            extra_p.read_string(extra_ini)
            for sec in extra_p.sections():
                if not p.has_section(sec):
                    p.add_section(sec)
                for k, v in extra_p.items(sec):
                    p.set(sec, k, v)
        handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
        p.write(handle)
        handle.close()
        self.tmp_files.append(handle.name)
        return load_config(handle.name)

    def test_01_empty_current_state_creates_plan(self):
        cfg = self.config()
        plan = a_17_opnsenseBlocklists.build_blocklists_plan(cfg, {"rows": []})
        self.assertEqual(len(plan["changes"]), 1)
        self.assertEqual(plan["changes"][0]["decision"], "CREATE")
        self.assertEqual(plan["status"], "DRY_RUN_READY")
        self.assertEqual(plan["changes"][0]["desired"]["description"], "Office_DNSBL_Blocklist")

    def test_02_create_desired_blocklist_payload(self):
        cfg = self.config("""
[blocklists]
description = Custom_DNSBL
feed_types = ag,el,sb,hgz022
blocked_domains = youtube.com, tiktok.com
wildcard_domains = googlevideo.com
allowed_domains = s.youtube.com
source_nets = lan
""")
        desired = a_17_opnsenseBlocklists.desired_blocklists_state(cfg)
        self.assertEqual(desired["description"], "Custom_DNSBL")
        self.assertEqual(desired["type"], "ag,el,hgz022,sb")
        self.assertEqual(desired["blocklists"], "tiktok.com,youtube.com")
        self.assertEqual(desired["wildcards"], "googlevideo.com")
        self.assertEqual(desired["allowlists"], "s.youtube.com")
        self.assertEqual(desired["source_nets"], "lan")

    def test_03_existing_exact_match_returns_noop(self):
        cfg = self.config()
        current_rows = [{
            "uuid": "test-uuid-1234",
            "enabled": "1",
            "description": "Office_DNSBL_Blocklist",
            "type": "ag,el,sb",
            "blocklists": "youtube.com",
            "wildcards": "googlevideo.com",
            "allowlists": "",
            "source_nets": "",
        }]
        plan = a_17_opnsenseBlocklists.build_blocklists_plan(cfg, {"rows": current_rows})
        self.assertEqual(plan["status"], "NO_OP")
        self.assertEqual(len(plan["changes"]), 0)

    def test_04_existing_changed_configuration_returns_update(self):
        cfg = self.config()
        # Current only has 'ag', but desired has 'ag,el,sb'
        current_rows = [{
            "uuid": "test-uuid-1234",
            "enabled": "1",
            "description": "Office_DNSBL_Blocklist",
            "type": "ag",
            "blocklists": "youtube.com",
            "wildcards": "googlevideo.com",
            "allowlists": "",
            "source_nets": "",
        }]
        plan = a_17_opnsenseBlocklists.build_blocklists_plan(cfg, {"rows": current_rows})
        self.assertEqual(plan["status"], "DRY_RUN_READY")
        self.assertEqual(len(plan["changes"]), 1)
        self.assertEqual(plan["changes"][0]["decision"], "UPDATE")
        self.assertIn("type", plan["changes"][0]["diffs"])

    def test_05_duplicate_desired_entries_normalized(self):
        cfg = self.config("""
[blocklists]
blocked_domains = youtube.com, YOUTUBE.COM, youtube.com , facebook.com
feed_types = ag, ag, el, el, sb
""")
        desired = a_17_opnsenseBlocklists.desired_blocklists_state(cfg)
        self.assertEqual(desired["type"], "ag,el,sb")
        self.assertEqual(desired["blocklists"], "facebook.com,youtube.com")

    def test_06_allowlist_preservation(self):
        cfg = self.config("""
[blocklists]
allowed_domains = s.youtube.com, trusted.org
""")
        desired = a_17_opnsenseBlocklists.desired_blocklists_state(cfg)
        self.assertEqual(desired["allowlists"], "s.youtube.com,trusted.org")

    def test_07_wildcard_domain_preservation(self):
        cfg = self.config("""
[blocklists]
wildcard_domains = googlevideo.com, ytimg.com
""")
        desired = a_17_opnsenseBlocklists.desired_blocklists_state(cfg)
        self.assertEqual(desired["wildcards"], "googlevideo.com,ytimg.com")

    def test_08_source_network_preservation(self):
        cfg = self.config("""
[blocklists]
source_nets = lan, opt1
""")
        desired = a_17_opnsenseBlocklists.desired_blocklists_state(cfg)
        self.assertEqual(desired["source_nets"], "lan, opt1")

    def test_09_approval_gate_checks(self):
        # 1. Closed by default
        cfg = self.config()
        plan = a_17_opnsenseBlocklists.build_blocklists_plan(cfg, {"rows": []})
        self.assertFalse(plan["approval_gate"]["allowed"])
        self.assertIn("dry_run is enabled", plan["approval_gate"]["reasons"])

        # 2. Gate open
        cfg_open = self.config("""
[automation]
dry_run = false

[api]
read_only = false

[safety]
blocklists_approved = true
""")
        plan_open = a_17_opnsenseBlocklists.build_blocklists_plan(cfg_open, {"rows": []})
        self.assertTrue(plan_open["approval_gate"]["allowed"])

    def test_10_semantic_api_failure_raises_runtime_error(self):
        cfg_open = self.config("""
[automation]
dry_run = false

[api]
read_only = false

[safety]
blocklists_approved = true
""")
        context = MagicMock()
        context.config = cfg_open
        context.dry_run = False
        context.validation_results = {}
        api_mock = MagicMock()
        context.api_client = api_mock

        # First search returns empty (triggers CREATE)
        api_mock.get.return_value = {"rows": []}
        # Post fails semantically
        api_mock.post.return_value = {"result": "failed", "validations": {"blocklist": "Invalid"}}

        with self.assertRaises(RuntimeError) as ctx:
            a_17_opnsenseBlocklists.run(context=context)
        self.assertIn("Failed to create DNSBL entry", str(ctx.exception))

    def test_11_successful_production_write_and_reconfigure(self):
        cfg_open = self.config("""
[automation]
dry_run = false

[api]
read_only = false

[safety]
blocklists_approved = true
""")
        context = MagicMock()
        context.config = cfg_open
        context.dry_run = False
        context.validation_results = {}
        api_mock = MagicMock()
        context.api_client = api_mock

        # Sequence of calls:
        # 1. api.get(search) -> empty
        # 2. api.post(add) -> saved, uuid=abc
        # 3. api.post(reconfigure) -> ok
        # 4. api.post(dnsbl_service) -> ok
        # 5. api.get(search) -> readback returns saved item
        api_mock.get.side_effect = [
            {"rows": []},
            {
                "rows": [{
                    "uuid": "abc-123",
                    "enabled": "1",
                    "description": "Office_DNSBL_Blocklist",
                    "type": "ag,el,sb",
                    "blocklists": "youtube.com",
                    "wildcards": "googlevideo.com",
                    "allowlists": "",
                    "source_nets": "",
                }]
            },
        ]
        api_mock.post.side_effect = [
            {"result": "saved", "uuid": "abc-123"},
            {"status": "ok"},
            {"status": "ok"},
        ]

        result = a_17_opnsenseBlocklists.run(context=context)
        self.assertEqual(result.status, "PRODUCTION_COMPLETE")
        self.assertTrue(result.changed)
        self.assertEqual(result.details["created_uuid"], "abc-123")


if __name__ == "__main__":
    unittest.main()
