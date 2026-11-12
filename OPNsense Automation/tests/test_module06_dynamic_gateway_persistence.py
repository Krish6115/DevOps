import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs.module06_dynamic_gateway_persistence import (
    DECISION_CANDIDATE_AVAILABLE,
    DECISION_UNSAFE,
    analyze_isolated_dhcp_gateway_feasibility,
)
from test_config import VALID_CONFIG


def _write_config(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
    handle.write(text)
    handle.close()
    return handle.name


def _iface(identifier, device, status="up"):
    return {"identifier": identifier, "device": device, "description": identifier.upper() if identifier else "Unassigned Interface", "status": status}


def _gateway(name, interface, dynamic=True):
    return {"name": name, "uuid": name, "interface": interface, "if": "vtnet9", "ipprotocol": "inet", "dynamic": dynamic, "monitor_disable": "1"}


def _group(name):
    return {"name": name, "uuid": name, "item": "WAN_DHCP", "item2": "OPT1_DHCP", "trigger": "down"}


class Module06DynamicGatewayPersistenceFeasibilityTests(unittest.TestCase):
    def tearDown(self):
        path = getattr(self, "_path", None)
        if path and os.path.exists(path):
            os.unlink(path)

    def _config(self):
        self._path = _write_config(VALID_CONFIG)
        return load_config(self._path)

    def test_current_style_topology_is_unsafe_for_isolated_dhcp_gateway_test(self):
        cfg = self._config()
        interfaces = {"rows": [_iface("wan", "vtnet0"), _iface("lan", "vtnet1"), _iface("opt1", "vtnet2"), _iface("", "enc0", "down"), _iface("", "pflog0", "down")]}
        gateways = {"rows": [_gateway("WAN_DHCP", "wan"), _gateway("OPT1_DHCP", "opt1")]}
        groups = {"rows": [_group("100MTATA_Th_40MAIRTEL"), _group("40MAIRTEL_Th_100MTATA")]}
        result = analyze_isolated_dhcp_gateway_feasibility(cfg, interfaces, gateways, groups)
        self.assertEqual(result.decision, DECISION_UNSAFE)
        self.assertFalse(result.safe_candidates)
        self.assertTrue(any("No non-production assigned interface" in reason for reason in result.reasons))

    def test_nonproduction_dynamic_interface_can_be_identified_as_candidate(self):
        cfg = self._config()
        interfaces = {"rows": [_iface("wan", "vtnet0"), _iface("lan", "vtnet1"), _iface("opt1", "vtnet2"), _iface("opt2", "vtnet3")]}
        gateways = {"rows": [_gateway("WAN_DHCP", "wan"), _gateway("OPT1_DHCP", "opt1"), _gateway("OPT2_DHCP", "opt2")]}
        groups = {"rows": [_group("100MTATA_Th_40MAIRTEL"), _group("40MAIRTEL_Th_100MTATA")]}
        result = analyze_isolated_dhcp_gateway_feasibility(cfg, interfaces, gateways, groups)
        self.assertEqual(result.decision, DECISION_CANDIDATE_AVAILABLE)
        self.assertEqual(result.safe_candidates[0]["interface"], "opt2")

    def test_unassigned_interface_is_not_a_candidate(self):
        cfg = self._config()
        interfaces = {"rows": [_iface("wan", "vtnet0"), _iface("", "vtnet3", "down")]}
        gateways = {"rows": [_gateway("WAN_DHCP", "wan"), _gateway("OPT2_DHCP", "opt2")]}
        groups = {"rows": [_group("100MTATA_Th_40MAIRTEL"), _group("40MAIRTEL_Th_100MTATA")]}
        result = analyze_isolated_dhcp_gateway_feasibility(cfg, interfaces, gateways, groups)
        self.assertEqual(result.decision, DECISION_UNSAFE)
        self.assertTrue(any("unassigned" in reason for reason in result.reasons))


if __name__ == "__main__":
    unittest.main()
