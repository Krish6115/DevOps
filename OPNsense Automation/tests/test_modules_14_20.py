import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs import a_14_watchdog, a_15_DynDNS, a_16_WOL, a_17_opnsenseBlocklists, a_18_limiters, a_19_fwAliasesRulesNAT, a_20_captivePortalZone
from test_config import VALID_CONFIG


class FakeFetcher:
    def __init__(self, data):
        self.data = data
    def fetch(self, sheet):
        return self.data.get(sheet, [])


class Modules1420Tests(unittest.TestCase):
    def config(self):
        return load_config(self._write(VALID_CONFIG))

    def _write(self, text):
        import os, tempfile
        handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
        handle.write(text)
        handle.close()
        self.addCleanup(lambda: os.path.exists(handle.name) and os.unlink(handle.name))
        return handle.name

    def test_module14_watchdog_plan_create_and_noop(self):
        cfg = self.config()
        fetcher = FakeFetcher({"watchdogservices": [["1", "unbound"]]})
        create = a_14_watchdog.build_watchdog_plan(cfg, {"monit": {}}, {"status": "ok"}, fetcher)
        self.assertEqual(create["diff"][0]["decision"], "CREATE")
        noop = a_14_watchdog.build_watchdog_plan(cfg, {"monit": {"service": "unbound"}}, {}, fetcher)
        self.assertEqual(noop["status"], "NO_OP")

    def test_module15_dyndns_blocks_when_api_missing(self):
        plan = a_15_DynDNS.build_dyndns_plan(self.config())
        self.assertEqual(plan["status"], "BLOCKED_DEPENDENCY")

    def test_module16_wol_plan_blocks_without_api(self):
        cfg = self.config()
        fetcher = FakeFetcher({"WOLs": [["1", "LAN", "aa:bb:cc:dd:ee:ff", "host"]]})
        plan = a_16_WOL.build_wol_plan(cfg, fetcher=fetcher)
        self.assertEqual(plan["status"], "BLOCKED_DEPENDENCY")
        self.assertEqual(plan["desired_entries"][0]["mac"], "aa:bb:cc:dd:ee:ff")

    def test_module17_blocklists_plan_create_and_noop(self):
        cfg = self.config()
        create = a_17_opnsenseBlocklists.build_blocklists_plan(cfg, {"rows": []})
        self.assertEqual(create["changes"][0]["decision"], "CREATE")
        noop = a_17_opnsenseBlocklists.build_blocklists_plan(cfg, {
            "rows": [{
                "uuid": "u1",
                "enabled": "1",
                "description": "Office_DNSBL_Blocklist",
                "type": "ag,el,sb",
                "blocklists": "youtube.com",
                "wildcards": "googlevideo.com",
                "allowlists": "",
            }]
        })
        self.assertEqual(noop["status"], "NO_OP")

    def test_module18_limiter_blocks_without_speeds(self):
        plan = a_18_limiters.build_limiter_plan(self.config(), {"ts": {}})
        self.assertEqual(plan["status"], "BLOCKED_INPUT_DATA")

    def test_module19_firewall_detects_legacy_interface_conflicts(self):
        cfg = self.config()
        fetcher = FakeFetcher({
            "aliases": [["1", "Server", "Host(s)", "", "192.168.1.2", ""]],
            "fw_rules": [["1", "Pass", "VDSL_40MBPS_AIRTEL", "Any", "", "any", "", "", "", "any", "", "", "", "", "", "legacy"]],
            "NATs": [],
        })
        plan = a_19_fwAliasesRulesNAT.build_firewall_plan(cfg, {"rows": []}, {"rows": []}, {"rows": []}, fetcher)
        self.assertEqual(plan["status"], "BLOCKED_INPUT_DATA")
        self.assertEqual(plan["conflicts"][0]["type"], "unknown_interface_reference")

    def test_module20_captive_portal_zone_create_and_noop(self):
        cfg = self.config()
        create = a_20_captivePortalZone.build_captive_portal_zone_plan(cfg, {"rows": []})
        self.assertEqual(create["diff"][0]["decision"], "CREATE")
        noop = a_20_captivePortalZone.build_captive_portal_zone_plan(cfg, {"rows": [{"uuid": "u1", "zone": "CaptivePortal"}]})
        self.assertEqual(noop["status"], "NO_OP")


if __name__ == "__main__":
    unittest.main()
