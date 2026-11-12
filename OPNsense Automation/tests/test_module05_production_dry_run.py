import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs import a_05_gatewayGroups
from test_config import VALID_CONFIG


def _write_config(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
    handle.write(text)
    handle.close()
    return handle.name


def _gateways(*rows):
    return {"rows": list(rows)}


def _gateway(name, interface="wan", protocol="inet", dynamic=True):
    return {"name": name, "uuid": name, "interface": interface, "ipprotocol": protocol, "dynamic": dynamic, "gateway": "192.168.0.1", "status": "Online", "monitor_disable": "1"}


def _group(name, uuid="uuid-1", item="WAN_DHCP", item2="OPT1_DHCP", trigger="down", poolopts=""):
    return {"name": name, "uuid": uuid, "item": item, "item2": item2, "item3": "", "item4": "", "item5": "", "trigger": trigger, "poolopts": poolopts, "descr": "existing"}


class Module05ProductionDryRunTests(unittest.TestCase):
    def tearDown(self):
        path = getattr(self, "_path", None)
        if path and os.path.exists(path):
            os.unlink(path)

    def _config(self, extra=""):
        text = VALID_CONFIG + "\n[gateway_groups]\nnames = 100MTATA_Th_40MAIRTEL,40MAIRTEL_Th_100MTATA\nseqs = 12,21\n" + extra
        self._path = _write_config(text)
        return load_config(self._path)

    def _gateway_payload(self):
        return _gateways(_gateway("WAN_DHCP", "wan"), _gateway("OPT1_DHCP", "opt1"))

    def test_missing_production_group_plans_create(self):
        cfg = self._config()
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": []})
        self.assertEqual(plan["diff"][0]["decision"], "CREATE")
        self.assertEqual(plan["diff"][1]["decision"], "CREATE")

    def test_correct_production_group_plans_noop(self):
        cfg = self._config()
        rows = [
            _group("100MTATA_Th_40MAIRTEL", "u1", "WAN_DHCP", "OPT1_DHCP"),
            _group("40MAIRTEL_Th_100MTATA", "u2", "OPT1_DHCP", "WAN_DHCP"),
        ]
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": rows})
        self.assertEqual(plan["status"], "NO_OP")
        self.assertTrue(all(item["decision"] == "NO_OP" for item in plan["diff"]))

    def test_changed_production_group_plans_update(self):
        cfg = self._config()
        rows = [_group("100MTATA_Th_40MAIRTEL", "u1", "OPT1_DHCP", "WAN_DHCP")]
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": rows})
        self.assertEqual(plan["diff"][0]["decision"], "UPDATE")

    def test_required_gateway_missing_blocks(self):
        cfg = self._config()
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, _gateways(_gateway("WAN_DHCP", "wan")), gateway_group_payload={"rows": []})
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertTrue(any(item["type"] == "gateway_resolution" for item in plan["conflicts"]))

    def test_ambiguous_gateway_blocks(self):
        cfg = self._config()
        payload = _gateways(_gateway("WAN_DHCP", "wan"), _gateway("OPT1_DHCP", "opt1"), _gateway("OPT1_ALT", "opt1"))
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, payload, gateway_group_payload={"rows": []})
        self.assertEqual(plan["status"], "BLOCKED")

    def test_unexpected_unmanaged_member_conflicts(self):
        cfg = self._config()
        rows = [_group("100MTATA_Th_40MAIRTEL", "u1", "WAN_DHCP", "UNEXPECTED_GW")]
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": rows})
        self.assertTrue(any(item["type"] == "unexpected_unmanaged_member" for item in plan["conflicts"]))

    def test_uuid_identity_mismatch_duplicate_blocks(self):
        cfg = self._config()
        rows = [_group("100MTATA_Th_40MAIRTEL", "u1"), _group("100MTATA_Th_40MAIRTEL", "u2")]
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": rows})
        self.assertTrue(any(item["type"] == "duplicate_group_identity" for item in plan["conflicts"]))

    def test_production_approval_missing_blocks_write(self):
        cfg = self._config()
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": []})
        self.assertFalse(plan["approval_gate"]["allowed"])
        self.assertIn("gateway_group_approved is false", plan["approval_gate"]["reasons"])

    def test_dry_run_true_blocks_write(self):
        cfg = self._config()
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": []})
        self.assertIn("dry_run is enabled", plan["approval_gate"]["reasons"])

    def test_api_read_only_true_blocks_write(self):
        cfg = self._config()
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": []})
        self.assertIn("api.read_only is enabled", plan["approval_gate"]["reasons"])

    def test_post_write_verification_mismatch_detectable(self):
        cfg = self._config()
        rows = [_group("100MTATA_Th_40MAIRTEL", "u1", "WAN_DHCP", "WRONG")]
        desired = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": rows})["diff"][0]
        self.assertEqual(desired["decision"], "UPDATE")

    def test_rollback_plan_generation(self):
        cfg = self._config()
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": []})
        self.assertIn("create_failure", plan["rollback_plan"])
        self.assertIn("update_failure", plan["rollback_plan"])

    def test_reconfigure_failure_plan_documented(self):
        cfg = self._config()
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": []})
        self.assertIn("reconfigure_failure", plan["rollback_plan"])

    def test_duplicate_group_identity_blocks(self):
        text = VALID_CONFIG + "\n[gateway_groups]\nnames = DUP,DUP\nseqs = 12,21\n"
        if getattr(self, "_path", None) and os.path.exists(self._path):
            os.unlink(self._path)
        self._path = _write_config(text)
        cfg = load_config(self._path)
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, self._gateway_payload(), gateway_group_payload={"rows": []})
        self.assertTrue(any(item["type"] == "duplicate_desired_group_identity" for item in plan["conflicts"]))



if __name__ == "__main__":
    unittest.main()
