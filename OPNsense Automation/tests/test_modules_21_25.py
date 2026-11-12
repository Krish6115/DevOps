import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs import a_21_captivePortalMAC, a_22_captivePortalIP, a_23_captivePortalSettings, a_24_dashboardSettings, a_25_installPowerRestore
from test_config import VALID_CONFIG


EXTRA = """
[captive_portal]
zone_name = office_zone
shared_secret = testsecret
interfaces = lan
auth_method = radmac
radmac_format = ietf
voucher_minutes = 60
voucher_count = 50
voucher_roll = 1
[power_restore]
ini_filename = maintenance.ini
shell_script_name = powerrestore.sh
home_directory = /home/network_admin
logs_directory = powerlogs
email_directory = emailtosend
cron_minute = */30
cron_hour = *
cron_day = *
cron_month = *
cron_weekday = *
"""

class FakeFetcher:
    def __init__(self, data):
        self.data = data
    def fetch(self, sheet):
        return self.data.get(sheet, [])

class Modules2125Tests(unittest.TestCase):
    def _write(self, text):
        handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
        handle.write(text)
        handle.close()
        self.addCleanup(lambda: os.path.exists(handle.name) and os.unlink(handle.name))
        return handle.name
    def config(self):
        return load_config(self._write(VALID_CONFIG + EXTRA))
    def zones(self):
        return {"rows": [{"uuid": "z1", "zone": "office_zone"}]}

    def test_module21_mac_blocks_when_api_unavailable(self):
        cfg = self.config()
        fetcher = FakeFetcher({"captiveportal_MACs": [["1", "aa-bb-cc-dd-ee-ff", "host", "", ""]]})
        plan = a_21_captivePortalMAC.build_captive_portal_mac_plan(cfg, self.zones(), fetcher=fetcher)
        self.assertEqual(plan["status"], "BLOCKED_DEPENDENCY")
        self.assertEqual(plan["desired_count"], 1)

    def test_module21_invalid_mac_blocks_input(self):
        cfg = self.config()
        fetcher = FakeFetcher({"captiveportal_MACs": [["1", "bad", "host", "", ""]]})
        plan = a_21_captivePortalMAC.build_captive_portal_mac_plan(cfg, self.zones(), {}, fetcher, "LIVE_VERIFIED")
        self.assertEqual(plan["status"], "BLOCKED_INPUT_DATA")

    def test_module22_ip_blocks_when_api_unavailable(self):
        cfg = self.config()
        fetcher = FakeFetcher({"captiveportal_ipaddrs": [["1", "192.168.1.20", "host", "", ""]]})
        plan = a_22_captivePortalIP.build_captive_portal_ip_plan(cfg, self.zones(), fetcher=fetcher)
        self.assertEqual(plan["status"], "BLOCKED_DEPENDENCY")

    def test_module22_invalid_ip_blocks_input(self):
        cfg = self.config()
        fetcher = FakeFetcher({"captiveportal_ipaddrs": [["1", "999.1.1.1", "host", "", ""]]})
        plan = a_22_captivePortalIP.build_captive_portal_ip_plan(cfg, self.zones(), {}, fetcher, "LIVE_VERIFIED")
        self.assertEqual(plan["status"], "BLOCKED_INPUT_DATA")

    def test_module23_missing_zone_blocks_dependency(self):
        cfg = self.config()
        plan = a_23_captivePortalSettings.build_captive_portal_settings_plan(cfg, {"rows": []}, {"zone": {}}, {}, {})
        self.assertEqual(plan["status"], "BLOCKED_DEPENDENCY")

    def test_module23_noop_when_state_contains_desired_and_cron(self):
        cfg = self.config()
        plan = a_23_captivePortalSettings.build_captive_portal_settings_plan(cfg, self.zones(), {"auth_method": "radmac", "radmac_format": "ietf"}, {}, {"rows": [{"command": "/bin/rm /var/log/radacct/datacounter/daily/*-octets-*"}]})
        self.assertEqual(plan["status"], "NO_OP")

    def test_module24_dashboard_noop(self):
        plan = a_24_dashboardSettings.build_dashboard_plan(self.config(), {"metadata": {}})
        self.assertEqual(plan["status"], "NO_OP")

    def test_module25_power_restore_blocks_file_deployment(self):
        plan = a_25_installPowerRestore.build_power_restore_plan(self.config(), {"rows": []})
        self.assertEqual(plan["status"], "BLOCKED_DEPENDENCY")
        self.assertTrue(plan["changes"])

if __name__ == "__main__":
    unittest.main()
