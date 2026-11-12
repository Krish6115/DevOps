import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs import a_04_groupsUserManager, a_05_gatewayGroups, a_06_gatewayMonitorIPs
from test_config import VALID_CONFIG


def _write_config(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
    handle.write(text)
    handle.close()
    return handle.name


def _config(text=VALID_CONFIG):
    path = _write_config(text)
    return path, load_config(path)


def _gateways(*rows):
    return {"rows": list(rows)}


def _gateway(name, interface="wan", protocol="inet", dynamic=True):
    return {"name": name, "uuid": name + "-uuid", "interface": interface, "ipprotocol": protocol, "dynamic": dynamic, "gateway": "", "status": "Online", "monitor_disable": "1"}


class Phase2SchemaVerificationTests(unittest.TestCase):
    def tearDown(self):
        for attr in ("_path",):
            path = getattr(self, attr, None)
            if path and os.path.exists(path):
                os.unlink(path)

    def _load(self, text=VALID_CONFIG):
        self._path, cfg = _config(text)
        return cfg

    def test_config_defaults_schema_approvals_false(self):
        cfg = self._load()
        self.assertFalse(cfg.module_approvals.gateway_group_schema_verification_approved)
        self.assertFalse(cfg.module_approvals.gateway_monitor_schema_verification_approved)
        self.assertFalse(cfg.module_approvals.user_manager_schema_verification_approved)

    def test_module05_schema_verification_requires_approval(self):
        cfg = self._load()
        plan = a_05_gatewayGroups.build_gateway_group_schema_verification_plan(cfg, _gateways(_gateway("WAN_DHCP"), _gateway("OPT1_DHCP", "opt1")))
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertIn("gateway_group_schema_verification_approved is false", plan["approval_gate"]["reasons"])

    def test_module05_rejects_production_object_for_schema_test(self):
        cfg = self._load()
        plan = a_05_gatewayGroups.build_gateway_group_schema_verification_plan(cfg, _gateways(_gateway("WAN_DHCP"), _gateway("OPT1_DHCP", "opt1")), "PRIMARY_THEN_SECONDARY")
        self.assertTrue(any(item["type"] == "temporary_name_required" for item in plan["conflicts"]))
        self.assertTrue(any(item["type"] == "production_object_rejected" for item in plan["conflicts"]))

    def test_module05_requires_temporary_object_name(self):
        cfg = self._load()
        plan = a_05_gatewayGroups.build_gateway_group_schema_verification_plan(cfg, _gateways(_gateway("WAN_DHCP"), _gateway("OPT1_DHCP", "opt1")), "SCHEMA_TEST")
        self.assertTrue(any(item["type"] == "temporary_name_required" for item in plan["conflicts"]))

    def test_module05_generates_rollback_plan(self):
        cfg = self._load()
        plan = a_05_gatewayGroups.build_gateway_group_schema_verification_plan(cfg, _gateways(_gateway("WAN_DHCP"), _gateway("OPT1_DHCP", "opt1")))
        self.assertIn("delete_endpoint", plan["rollback"])
        self.assertIn("reconfigure_endpoint", plan["rollback"])

    def test_module06_blocks_production_gateway_modification(self):
        cfg = self._load()
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_schema_verification_plan(cfg, _gateways(_gateway("WAN_DHCP"), _gateway("OPT1_DHCP", "opt1")), "WAN_DHCP")
        self.assertTrue(any(item["type"] == "temporary_name_required" for item in plan["conflicts"]))
        self.assertTrue(any(item["type"] == "production_object_rejected" for item in plan["conflicts"]))

    def test_module06_prefers_temporary_object(self):
        cfg = self._load()
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_schema_verification_plan(cfg, _gateways(_gateway("WAN_DHCP"), _gateway("OPT1_DHCP", "opt1")))
        self.assertTrue(plan["temporary_object_preferred"])
        self.assertFalse(plan["production_gateways_modified"])

    def test_module06_detects_dynamic_gateway_ambiguity(self):
        cfg = self._load()
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_schema_verification_plan(cfg, _gateways(_gateway("WAN_DHCP"), _gateway("OPT1_DHCP", "opt1")))
        self.assertTrue(any(item["type"] == "dynamic_gateway_ambiguity" for item in plan["conflicts"]))

    def test_module06_monitor_update_blocked_without_approval(self):
        cfg = self._load()
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_schema_verification_plan(cfg, _gateways(_gateway("WAN_DHCP", dynamic=False), _gateway("OPT1_DHCP", "opt1", dynamic=False)))
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertIn("gateway_monitor_schema_verification_approved is false", plan["approval_gate"]["reasons"])

    def test_module04_schema_verification_blocked_without_approval(self):
        cfg = self._load()
        plan = a_04_groupsUserManager.build_user_manager_schema_verification_plan(cfg, {"group": {}}, {"user": {}}, {"rows": []})
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertIn("user_manager_schema_verification_approved is false", plan["approval_gate"]["reasons"])

    def test_module04_requires_temporary_group_name(self):
        cfg = self._load()
        plan = a_04_groupsUserManager.build_user_manager_schema_verification_plan(cfg, {"group": {}}, {"user": {}}, {"rows": []}, test_group_name="network_admins")
        self.assertTrue(any(item["type"] == "temporary_name_required" and item["object_type"] == "group" for item in plan["conflicts"]))

    def test_module04_requires_temporary_user_name(self):
        cfg = self._load()
        plan = a_04_groupsUserManager.build_user_manager_schema_verification_plan(cfg, {"group": {}}, {"user": {}}, {"rows": []}, test_username="operator")
        self.assertTrue(any(item["type"] == "temporary_name_required" and item["object_type"] == "user" for item in plan["conflicts"]))

    def test_module04_rejects_production_username(self):
        cfg = self._load()
        plan = a_04_groupsUserManager.build_user_manager_schema_verification_plan(cfg, {"group": {}}, {"user": {}}, {"rows": []}, test_username="root")
        self.assertTrue(any(item["type"] == "production_object_rejected" for item in plan["conflicts"]))

    def test_module04_redacts_schema_password(self):
        cfg = self._load()
        plan = a_04_groupsUserManager.build_user_manager_schema_verification_plan(cfg, {"group": {}}, {"user": {}}, {"rows": []})
        self.assertEqual(plan["user_payload"]["user"]["password"], "<redacted>")

    def test_module04_ambiguous_privilege_mapping_blocked(self):
        cfg = self._load()
        payload = {"rows": [{"id": "a", "name": "System: Status"}, {"id": "b", "name": "System: Status"}]}
        plan = a_04_groupsUserManager.build_user_manager_schema_verification_plan(cfg, {"group": {}}, {"user": {}}, payload)
        self.assertTrue(any(item["type"] == "ambiguous_privilege_mapping" for item in plan["conflicts"]))

    def test_module04_match_privilege_text_reports_ambiguous(self):
        catalog = [{"id": "a", "name": "Firewall: Rules"}, {"id": "b", "name": "Firewall: Rules"}]
        result = a_04_groupsUserManager.match_privilege_text("Firewall: Rules", catalog)
        self.assertEqual(result["status"], "AMBIGUOUS")


if __name__ == "__main__":
    unittest.main()
