import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs import a_15_DynDNS
from test_config import VALID_CONFIG


class Module15DynDNSTests(unittest.TestCase):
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

    def test_01_empty_target_configuration_returns_noop(self):
        cfg = self.config()
        plan = a_15_DynDNS.build_dyndns_plan(cfg, {"rows": []})
        self.assertEqual(plan["status"], "NO_OP")
        self.assertEqual(plan["desired_count"], 0)
        self.assertEqual(len(plan["changes"]), 0)

    def test_02_create_plan_when_account_configured_and_missing(self):
        cfg = self.config("""
[dyndns]
enabled = true
service = duckdns
interface = wan
hostnames = office.duckdns.org
username = token-123
description = Primary_DynDNS
""")
        plan = a_15_DynDNS.build_dyndns_plan(cfg, {"rows": []})
        self.assertEqual(plan["status"], "DRY_RUN_READY")
        self.assertEqual(plan["desired_count"], 1)
        self.assertEqual(len(plan["changes"]), 1)
        self.assertEqual(plan["changes"][0]["decision"], "CREATE")
        self.assertEqual(plan["changes"][0]["desired"]["hostnames"], "office.duckdns.org")

    def test_03_existing_exact_match_returns_noop(self):
        cfg = self.config("""
[dyndns_account.primary]
enabled = true
service = duckdns
interface = wan
hostnames = office.duckdns.org
username = token-123
description = Primary_DynDNS
""")
        current_rows = [{
            "uuid": "u1",
            "enabled": "1",
            "service": "duckdns",
            "interface": "wan",
            "hostnames": "office.duckdns.org",
            "checkip": "web_cloudflare",
            "description": "Primary_DynDNS",
        }]
        plan = a_15_DynDNS.build_dyndns_plan(cfg, {"rows": current_rows})
        self.assertEqual(plan["status"], "NO_OP")
        self.assertEqual(len(plan["changes"]), 0)

    def test_04_existing_diff_returns_update(self):
        cfg = self.config("""
[dyndns_account.primary]
enabled = true
service = duckdns
interface = wan
hostnames = office.duckdns.org
username = token-123
description = Primary_DynDNS
""")
        # Current has interface opt1, desired has wan
        current_rows = [{
            "uuid": "u1",
            "enabled": "1",
            "service": "duckdns",
            "interface": "opt1",
            "hostnames": "office.duckdns.org",
            "checkip": "web_cloudflare",
            "description": "Primary_DynDNS",
        }]
        plan = a_15_DynDNS.build_dyndns_plan(cfg, {"rows": current_rows})
        self.assertEqual(plan["status"], "DRY_RUN_READY")
        self.assertEqual(len(plan["changes"]), 1)
        self.assertEqual(plan["changes"][0]["decision"], "UPDATE")
        self.assertIn("interface", plan["changes"][0]["diffs"])

    def test_05_multiple_accounts_supported(self):
        cfg = self.config("""
[dyndns_account.wan1]
enabled = true
service = cloudflare
interface = wan
hostnames = vpn.company.com
description = WAN1_Cloudflare

[dyndns_account.wan2]
enabled = true
service = noip
interface = opt1
hostnames = backup.noip.org
description = WAN2_NoIP
""")
        desired = a_15_DynDNS.desired_dyndns_accounts(cfg)
        self.assertEqual(len(desired), 2)
        descriptions = [a["description"] for a in desired]
        self.assertIn("WAN1_Cloudflare", descriptions)
        self.assertIn("WAN2_NoIP", descriptions)

    def test_06_disabled_account_ignored(self):
        cfg = self.config("""
[dyndns_account.disabled_acc]
enabled = false
service = duckdns
interface = wan
hostnames = disabled.duckdns.org
""")
        desired = a_15_DynDNS.desired_dyndns_accounts(cfg)
        self.assertEqual(len(desired), 0)

    def test_07_secure_secret_handling_resolves_env(self):
        os.environ["TEST_DYNDNS_PASS"] = "super-secret-token"
        try:
            cfg = self.config("""
[dyndns_account.primary]
enabled = true
service = duckdns
interface = wan
hostnames = office.duckdns.org
password = env:TEST_DYNDNS_PASS
""")
            desired = a_15_DynDNS.desired_dyndns_accounts(cfg)
            self.assertEqual(len(desired), 1)
            self.assertEqual(desired[0]["password"], "super-secret-token")
        finally:
            os.environ.pop("TEST_DYNDNS_PASS", None)

    def test_08_approval_gate_safety_rules(self):
        # 1. Closed by default
        cfg = self.config("""
[dyndns_account.test]
enabled = true
service = duckdns
interface = wan
hostnames = test.duckdns.org
""")
        plan = a_15_DynDNS.build_dyndns_plan(cfg, {"rows": []})
        self.assertFalse(plan["approval_gate"]["allowed"])
        self.assertIn("dry_run is enabled", plan["approval_gate"]["reasons"])

        # 2. Gate open
        cfg_open = self.config("""
[automation]
dry_run = false

[api]
read_only = false

[safety]
dyndns_approved = true

[dyndns_account.test]
enabled = true
service = duckdns
interface = wan
hostnames = test.duckdns.org
""")
        plan_open = a_15_DynDNS.build_dyndns_plan(cfg_open, {"rows": []})
        self.assertTrue(plan_open["approval_gate"]["allowed"])

    def test_09_semantic_api_failure_raises_runtime_error(self):
        cfg_open = self.config("""
[automation]
dry_run = false

[api]
read_only = false

[safety]
dyndns_approved = true

[dyndns_account.test]
enabled = true
service = duckdns
interface = wan
hostnames = test.duckdns.org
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
        api_mock.post.return_value = {"result": "failed", "validations": {"account.checkip": "Required"}}

        with self.assertRaises(RuntimeError) as ctx:
            a_15_DynDNS.run(context=context)
        self.assertIn("Failed to create DynDNS account", str(ctx.exception))

    def test_10_missing_api_payload_blocks_dependency(self):
        cfg = self.config()
        plan = a_15_DynDNS.build_dyndns_plan(cfg, None)
        self.assertEqual(plan["status"], "BLOCKED_DEPENDENCY")


if __name__ == "__main__":
    unittest.main()
