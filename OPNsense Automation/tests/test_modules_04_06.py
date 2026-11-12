import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs.gateway_identity import GatewayResolutionError, resolve_gateway_identity
from libs import a_04_groupsUserManager, a_05_gatewayGroups, a_06_gatewayMonitorIPs
from test_config import VALID_CONFIG


def _write_config(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
    handle.write(text)
    handle.close()
    return handle.name


def _gateways(*rows):
    return {"rows": list(rows)}


def _gateway(name, interface="wan", protocol="inet", dynamic=True):
    return {"name": name, "uuid": name, "interface": interface, "ipprotocol": protocol, "dynamic": dynamic, "status": "Online", "monitor_disable": "1"}


class GatewayIdentityTests(unittest.TestCase):
    def _config(self):
        path = _write_config(VALID_CONFIG)
        self.addCleanup(lambda: os.path.exists(path) and os.unlink(path))
        return load_config(path)

    def test_primary_gateway_found(self):
        cfg = self._config()
        result = resolve_gateway_identity(cfg, _gateways(_gateway("WAN_DHCP", "wan")), "primary_wan_ipv4")
        self.assertEqual(result["runtime_name"], "WAN_DHCP")

    def test_secondary_gateway_found(self):
        cfg = self._config()
        result = resolve_gateway_identity(cfg, _gateways(_gateway("OPT1_DHCP", "opt1")), "secondary_wan_airtel_ipv4")
        self.assertEqual(result["runtime_name"], "OPT1_DHCP")

    def test_gateway_missing(self):
        cfg = self._config()
        with self.assertRaises(GatewayResolutionError):
            resolve_gateway_identity(cfg, _gateways(_gateway("WAN_DHCP", "wan")), "secondary_wan_airtel_ipv4")

    def test_gateway_ambiguous(self):
        cfg = self._config()
        with self.assertRaises(GatewayResolutionError):
            resolve_gateway_identity(cfg, _gateways(_gateway("OPT1_DHCP", "opt1"), _gateway("OPT1_ALT", "opt1")), "secondary_wan_airtel_ipv4")


class ModulePlanningTests(unittest.TestCase):
    def _config(self):
        path = _write_config(VALID_CONFIG)
        self.addCleanup(lambda: os.path.exists(path) and os.unlink(path))
        return load_config(path)

    def test_module04_detects_user_group_collision(self):
        cfg = self._config()
        groups = {"rows": [{"name": "admins", "uuid": "1"}]}
        users = {"rows": [{"name": "root", "uuid": "1"}]}
        template = {"group": {"priv": {"page-all": {"value": "All pages"}}}}
        workbook = {
            "usergroups_previliges": [["1", "old_network_adm_grp", "All pages"]],
            "users": [["1", "network_admin", "secret", "network_adm_grp", "Network Admin"]],
        }
        plan = a_04_groupsUserManager.build_user_manager_plan(cfg, groups, users, template, workbook)
        self.assertEqual(plan["status"], "BLOCKED_SCHEMA")
        self.assertEqual(plan["conflicts"][0]["type"], "missing_group")


    def test_module04_prefix_only_privilege_is_exact(self):
        catalog = [{"id": "page-firewall-aliases", "name": "Firewall: Aliases"}]
        rows = a_04_groupsUserManager.classify_privileges(["WebCfg - Firewall: Aliases"], catalog)
        self.assertEqual(rows[0]["classification"], "EXACT_EQUIVALENT")
        self.assertEqual(rows[0]["opnsense_name"], "Firewall: Aliases")

    def test_module04_renamed_privilege_is_not_silently_exact(self):
        catalog = [{"id": "page-firewall-nat-destination", "name": "Firewall: NAT: Destination NAT"}]
        rows = a_04_groupsUserManager.classify_privileges(["WebCfg - Firewall: NAT: Port Forward"], catalog)
        self.assertEqual(rows[0]["classification"], "BROADER_EQUIVALENT")
        self.assertEqual(rows[0]["opnsense_name"], "Firewall: NAT: Destination NAT")
    def test_module05_plans_gateway_groups(self):
        cfg = self._config()
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, _gateways(_gateway("WAN_DHCP", "wan"), _gateway("OPT1_DHCP", "opt1")))
        self.assertEqual(plan["status"], "PLANNED")
        self.assertEqual(plan["desired_groups"][0]["members"][0]["runtime_name"], "WAN_DHCP")
        self.assertEqual(plan["desired_groups"][0]["members"][1]["runtime_name"], "OPT1_DHCP")
        self.assertFalse(plan["approval_gate"]["allowed"])

    def test_module05_blocks_missing_gateway(self):
        cfg = self._config()
        plan = a_05_gatewayGroups.build_gateway_group_plan(cfg, _gateways(_gateway("WAN_DHCP", "wan")))
        self.assertEqual(plan["status"], "BLOCKED")

    def test_module06_plans_monitor_ips(self):
        cfg = self._config()
        details = {"WAN_DHCP": {"gateway_item": {"name": "WAN_DHCP", "monitor": "", "monitor_disable": "1"}}, "OPT1_DHCP": {"gateway_item": {"name": "OPT1_DHCP", "monitor": "", "monitor_disable": "1"}}}
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_plan(cfg, _gateways(_gateway("WAN_DHCP", "wan"), _gateway("OPT1_DHCP", "opt1")), details)
        self.assertEqual(plan["status"], "UNVERIFIED_DYNAMIC_PERSISTENCE")
        self.assertEqual(plan["desired_monitors"][1]["desired_monitor_ip"], "8.8.4.4")
        self.assertFalse(plan["approval_gate"]["allowed"])

    def test_module06_blocks_missing_gateway(self):
        cfg = self._config()
        plan = a_06_gatewayMonitorIPs.build_gateway_monitor_plan(cfg, _gateways(_gateway("WAN_DHCP", "wan")))
        self.assertEqual(plan["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()

