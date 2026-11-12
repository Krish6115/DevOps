import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs import a_02_basicSettings
from test_config import VALID_CONFIG


def _interfaces(*rows):
    return {"rows": list(rows)}


def _row(identifier, device, status="up", description=""):
    return {"identifier": identifier, "device": device, "status": status, "description": description}


def _gateways(*rows):
    return {"rows": list(rows)}


def _gateway(name, interface="opt1", protocol="inet"):
    return {"name": name, "uuid": name, "interface": interface, "ipprotocol": protocol, "dynamic": True, "status": "Online"}


class Module02PlanningTests(unittest.TestCase):
    def _config(self, extra=""):
        cfg_text = VALID_CONFIG + extra
        handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
        handle.write(cfg_text)
        handle.close()
        self.addCleanup(lambda: os.path.exists(handle.name) and os.unlink(handle.name))
        return load_config(handle.name)

    def test_vtnet2_unassigned_and_opt1_missing_requires_assignment(self):
        cfg = self._config()
        plan = a_02_basicSettings.build_interface_assignment_plan(cfg, _interfaces(_row("wan", "vtnet0"), _row("lan", "vtnet1"), _row("", "vtnet2")), _gateways())
        self.assertEqual(plan["status"], "READY_FOR_APPROVAL")
        self.assertTrue(plan["diff"]["assignment_required"])
        self.assertFalse(plan["approval_gate"]["allowed"])

    def test_opt1_already_mapped_to_vtnet2_is_already_configured(self):
        cfg = self._config()
        plan = a_02_basicSettings.build_interface_assignment_plan(cfg, _interfaces(_row("wan", "vtnet0"), _row("lan", "vtnet1"), _row("opt1", "vtnet2")), _gateways(_gateway("OPT1_DHCP")))
        self.assertEqual(plan["status"], "ALREADY_CONFIGURED")
        self.assertFalse(plan["diff"]["assignment_required"])
        self.assertEqual(plan["gateway_discovery"]["status"], "FOUND")

    def test_opt1_mapped_to_wrong_device_blocks(self):
        cfg = self._config()
        plan = a_02_basicSettings.build_interface_assignment_plan(cfg, _interfaces(_row("wan", "vtnet0"), _row("lan", "vtnet1"), _row("opt1", "vtnet3"), _row("", "vtnet2")), _gateways())
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertTrue(any(item["status"] == "CONFLICT" for item in plan["conflicts"]))

    def test_vtnet2_assigned_elsewhere_blocks(self):
        cfg = self._config()
        plan = a_02_basicSettings.build_interface_assignment_plan(cfg, _interfaces(_row("wan", "vtnet0"), _row("lan", "vtnet1"), _row("opt2", "vtnet2")), _gateways())
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertTrue(any("already assigned" in item["detail"] for item in plan["conflicts"]))

    def test_wan_mapping_changed_blocks(self):
        cfg = self._config()
        plan = a_02_basicSettings.build_interface_assignment_plan(cfg, _interfaces(_row("wan", "vtnet9"), _row("lan", "vtnet1"), _row("", "vtnet2")), _gateways())
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertTrue(any(item["check"] == "wan_mapping" for item in plan["conflicts"]))

    def test_lan_mapping_changed_blocks(self):
        cfg = self._config()
        plan = a_02_basicSettings.build_interface_assignment_plan(cfg, _interfaces(_row("wan", "vtnet0"), _row("lan", "vtnet9"), _row("", "vtnet2")), _gateways())
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertTrue(any(item["check"] == "lan_mapping" for item in plan["conflicts"]))

    def test_ambiguous_gateway_discovery(self):
        cfg = self._config()
        desired = a_02_basicSettings.build_secondary_wan_desired_state(cfg)
        plan = a_02_basicSettings.build_secondary_gateway_discovery_plan(cfg, _gateways(_gateway("OPT1_DHCP"), _gateway("OPT1_DHCP2")), desired)
        self.assertEqual(plan["status"], "AMBIGUOUS")

    def test_gateway_not_discovered(self):
        cfg = self._config()
        desired = a_02_basicSettings.build_secondary_wan_desired_state(cfg)
        plan = a_02_basicSettings.build_secondary_gateway_discovery_plan(cfg, _gateways(_gateway("WAN_DHCP", "wan")), desired)
        self.assertEqual(plan["status"], "NOT_DISCOVERED")

    def test_approval_gate_not_satisfied(self):
        cfg = self._config()
        gate = a_02_basicSettings.is_interface_assignment_write_allowed(cfg, "READY_FOR_APPROVAL")
        self.assertFalse(gate["allowed"])
        self.assertIn("dry_run is enabled", gate["reasons"])
        self.assertIn("api.read_only is enabled", gate["reasons"])
        self.assertIn("interface_assignment_approved is false", gate["reasons"])


if __name__ == "__main__":
    unittest.main()
