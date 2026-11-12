import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs import a_06_gatewayMonitorIPs
from test_config import VALID_CONFIG


def _write_config(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
    handle.write(text)
    handle.close()
    return handle.name


def _gateway(name, interface="wan", dynamic=True, monitor_disable="1", monitor=None):
    row = {
        "name": name,
        "uuid": name,
        "interface": interface,
        "if": "vtnet0" if interface == "wan" else "vtnet2",
        "ipprotocol": "inet",
        "dynamic": dynamic,
        "gateway": "192.168.0.1",
        "status": "Online",
        "monitor_disable": monitor_disable,
        "monitor_noroute": "0",
    }
    if monitor is not None:
        row["monitor"] = monitor
    return row


def _gateway_payload(*rows):
    return {"rows": list(rows)}


def _detail(name, interface="wan", monitor="", monitor_disable="1"):
    return {
        "gateway_item": {
            "name": name,
            "interface": {
                "wan": {"selected": 1 if interface == "wan" else 0, "value": "WAN"},
                "opt1": {"selected": 1 if interface == "opt1" else 0, "value": "OPT1"},
            },
            "ipprotocol": {"inet": {"selected": 1, "value": "IPv4"}},
            "gateway": "",
            "monitor": monitor,
            "monitor_disable": monitor_disable,
            "monitor_noroute": "0",
            "descr": "test",
        }
    }


class Module06GatewayMonitorPlanTests(unittest.TestCase):
    def tearDown(self):
        path = getattr(self, "_path", None)
        if path and os.path.exists(path):
            os.unlink(path)

    def _config(self, text=VALID_CONFIG):
        self._path = _write_config(text)
        return load_config(self._path)


    def _static_config(self):
        text = VALID_CONFIG + "\n[gateway_identity.primary_wan_ipv4]\nlogical_gateway = WAN_PRIMARY_GW\ninterface = wan\nipprotocol = inet\ndynamic = false\nconfigured_name = WAN_DHCP\nexpected_runtime_name = WAN_DHCP\n\n[gateway_identity.secondary_wan_airtel_ipv4]\nlogical_gateway = OPT1_SECONDARY_GW\ninterface = opt1\nipprotocol = inet\ndynamic = false\nconfigured_name = OPT1_DHCP\nexpected_runtime_name = OPT1_DHCP\n"
        return self._config(text)

    def test_dynamic_dhcp_gateway_changes_are_marked_unverified(self):
        cfg = self._config()
        payload = _gateway_payload(_gateway("WAN_DHCP", "wan"), _gateway("OPT1_DHCP", "opt1"))
        details = {"WAN_DHCP": _detail("WAN_DHCP", "wan"), "OPT1_DHCP": _detail("OPT1_DHCP", "opt1")}
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_plan(cfg, payload, details)
        self.assertEqual(plan["status"], "UNVERIFIED_DYNAMIC_PERSISTENCE")
        self.assertEqual(plan["diff"][0]["decision"], "UNVERIFIED_DYNAMIC_PERSISTENCE")
        self.assertEqual(plan["diff"][0]["desired_state"], {"monitor": "8.8.8.8", "monitor_disable": "0"})
        self.assertIn("dynamic DHCP gateway monitor persistence is unverified", plan["approval_gate"]["reasons"])
        self.assertFalse(plan["approval_gate"]["allowed"])

    def test_static_gateway_monitor_change_is_planned(self):
        cfg = self._static_config()
        payload = _gateway_payload(_gateway("WAN_DHCP", "wan", dynamic=False), _gateway("OPT1_DHCP", "opt1", dynamic=False))
        details = {"WAN_DHCP": _detail("WAN_DHCP", "wan"), "OPT1_DHCP": _detail("OPT1_DHCP", "opt1")}
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_plan(cfg, payload, details)
        self.assertEqual(plan["status"], "PLANNED")
        self.assertEqual([row["decision"] for row in plan["diff"]], ["CHANGE", "CHANGE"])
        self.assertIn("gateway monitor production write not implemented in this checkpoint", plan["approval_gate"]["reasons"])

    def test_noop_when_monitor_and_enabled_match(self):
        cfg = self._config()
        payload = _gateway_payload(_gateway("WAN_DHCP", "wan", monitor_disable="0"), _gateway("OPT1_DHCP", "opt1", monitor_disable="0"))
        details = {"WAN_DHCP": _detail("WAN_DHCP", "wan", "8.8.8.8", "0"), "OPT1_DHCP": _detail("OPT1_DHCP", "opt1", "8.8.4.4", "0")}
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_plan(cfg, payload, details)
        self.assertEqual(plan["status"], "NO_OP")
        self.assertEqual([row["decision"] for row in plan["diff"]], ["NO_OP", "NO_OP"])

    def test_existing_different_monitor_is_conflict(self):
        cfg = self._config()
        payload = _gateway_payload(_gateway("WAN_DHCP", "wan"), _gateway("OPT1_DHCP", "opt1"))
        details = {"WAN_DHCP": _detail("WAN_DHCP", "wan", "1.1.1.1", "0"), "OPT1_DHCP": _detail("OPT1_DHCP", "opt1")}
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_plan(cfg, payload, details)
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertTrue(any(item["type"] == "unexpected_existing_monitor" for item in plan["conflicts"]))

    def test_missing_gateway_detail_is_conflict(self):
        cfg = self._config()
        payload = _gateway_payload(_gateway("WAN_DHCP", "wan"), _gateway("OPT1_DHCP", "opt1"))
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_plan(cfg, payload, {})
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertTrue(any(item["type"] == "missing_gateway_detail" for item in plan["conflicts"]))

    def test_write_payload_preserves_existing_gateway_fields(self):
        detail = _detail("WAN_DHCP", "wan", "", "1")["gateway_item"]
        payload = a_06_gatewayMonitorIPs._build_set_payload(detail, "59.95.160.1", "0")
        self.assertEqual(payload["gateway_item"]["monitor"], "59.95.160.1")
        self.assertEqual(payload["gateway_item"]["monitor_disable"], "0")
        self.assertEqual(payload["gateway_item"]["name"], "WAN_DHCP")
        self.assertIn("interface", payload["gateway_item"])

    def test_rollback_plan_restores_prior_monitor_fields(self):
        cfg = self._static_config()
        payload = _gateway_payload(_gateway("WAN_DHCP", "wan", dynamic=False), _gateway("OPT1_DHCP", "opt1", dynamic=False))
        details = {"WAN_DHCP": _detail("WAN_DHCP", "wan", "", "1"), "OPT1_DHCP": _detail("OPT1_DHCP", "opt1", "", "1")}
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_plan(cfg, payload, details)
        rollback = plan["diff"][0]["rollback"]
        self.assertEqual(rollback["restore_monitor"], "")
        self.assertEqual(rollback["restore_monitor_disable"], "1")
        self.assertTrue(rollback["requires_name_uuid_match"])


if __name__ == "__main__":
    unittest.main()
