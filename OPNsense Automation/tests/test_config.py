import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import ConfigError, load_config


VALID_CONFIG = """
[platform]
name = opnsense
[automation]
dry_run = true
[management]
base_url = https://192.168.1.1
[api]
enabled = false
base_url = https://192.168.1.1
key = env:OPNSENSE_API_KEY
secret = env:OPNSENSE_API_SECRET
verify_ssl = false
timeout = 30
[selenium]
enabled = false
firefox_binary = C:\\Program Files\\Mozilla Firefox\\firefox.exe
geckodriver = geckodriver.exe
timeout = 60
implicit_wait = 5
headless = false
[logging]
log_file = logs\\test.log
max_bytes = 1024
backup_count = 1
level = INFO
[system]
hostname = opnsense
domain = localdomain
timezone = Asia/Kolkata
ipv6_enabled = false
[lan]
interface_id = lan
ip = 192.168.1.1
subnet_bits = 24
[wan]
interface_ids = wan,opt1
interface_names = WAN,OPT1
interface_ips = dhcp,dhcp
subnet_bits = dhcp,dhcp
[gateway]
names = WAN_DHCP,OPT1_DHCP
ips = dhcp,dhcp
monitor_ips = 8.8.8.8,8.8.4.4
[dns]
servers = 8.8.8.8,8.8.4.4
[dhcp]
backend = auto
interface = lan
range_start = 192.168.1.220
range_end = 192.168.1.250
default_lease_time = 31536000
max_lease_time = 31536001
[packages]
capabilities =
"""


class ConfigTests(unittest.TestCase):
    def _write(self, text):
        handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
        handle.write(text)
        handle.close()
        self.addCleanup(lambda: os.path.exists(handle.name) and os.unlink(handle.name))
        return handle.name

    def test_valid_config_loads(self):
        cfg = load_config(self._write(VALID_CONFIG))
        self.assertEqual(cfg.platform, "opnsense")
        self.assertEqual(cfg.lan_ip, "192.168.1.1")
        self.assertTrue(cfg.dry_run)

    def test_invalid_dhcp_range_fails(self):
        bad = VALID_CONFIG.replace("range_start = 192.168.1.220", "range_start = 192.168.1.251")
        with self.assertRaises(ConfigError):
            load_config(self._write(bad))

    def test_gateway_count_must_match(self):
        bad = VALID_CONFIG.replace("names = WAN_DHCP,OPT1_DHCP", "names = WAN_DHCP")
        with self.assertRaises(ConfigError):
            load_config(self._write(bad))


if __name__ == "__main__":
    unittest.main()
