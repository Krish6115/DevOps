import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs import a_09_dhcpServer
from test_config import VALID_CONFIG


def _write_config(text):
    handle = tempfile.NamedTemporaryFile('w', suffix='.ini', delete=False)
    handle.write(text)
    handle.close()
    return handle.name


class Module09KeaSchemaTests(unittest.TestCase):
    def tearDown(self):
        path = getattr(self, '_path', None)
        if path and os.path.exists(path):
            os.unlink(path)

    def _config(self, text=VALID_CONFIG):
        self._path = _write_config(text)
        return load_config(self._path)

    def _kea_payload(self, enabled='0', selected=0, lifetime='4000'):
        return {'dhcpv4': {'general': {'enabled': enabled, 'interfaces': {'lan': {'selected': selected, 'value': 'LAN'}, 'wan': {'selected': 0, 'value': 'WAN'}}, 'valid_lifetime': lifetime, 'fwrules': '1', 'manual_config': '0'}}}

    def _subnet_template(self):
        return {'subnet4': {'subnet': '', 'pools': '', 'valid_lifetime': '', 'description': '', 'option_data_autocollect': '1', 'option_data': {'routers': {'': {'selected': 1, 'value': ''}}, 'domain_name_servers': {'': {'selected': 1, 'value': ''}}, 'domain_name': '', 'boot_file_name': '', 'tftp_server_name': ''}, 'match-client-id': '1'}}

    def test_subnet_payload_contains_verified_kea_fields(self):
        cfg = self._config()
        payload = a_09_dhcpServer.build_kea_subnet_payload(cfg, self._subnet_template())
        subnet = payload['subnet4']
        self.assertEqual(subnet['subnet'], '192.168.1.0/24')
        self.assertEqual(subnet['pools'], '192.168.1.220-192.168.1.250')
        self.assertEqual(subnet['valid_lifetime'], '31536000')
        self.assertEqual(subnet['option_data_autocollect'], '0')
        self.assertIn('192.168.1.1', subnet['option_data']['routers'])
        self.assertIn('8.8.8.8', subnet['option_data']['domain_name_servers'])

    def test_general_payload_enables_kea_and_lan_only(self):
        cfg = self._config()
        payload = a_09_dhcpServer.build_kea_general_payload(cfg, self._kea_payload())
        general = payload['dhcpv4']['general']
        self.assertEqual(general['enabled'], '1')
        self.assertEqual(general['valid_lifetime'], '31536000')
        self.assertEqual(general['interfaces']['lan']['selected'], 1)
        self.assertEqual(general['interfaces']['wan']['selected'], 0)

    def test_matching_subnet_no_create_when_present(self):
        cfg = self._config()
        plan = a_09_dhcpServer.build_dhcp_server_plan(
            cfg,
            self._kea_payload(enabled='1', selected=1, lifetime='31536000'),
            {'rows': [{'uuid': 'subnet1', 'subnet': '192.168.1.0/24', 'description': 'LAN'}]},
            self._subnet_template(),
        )
        self.assertFalse(any(change.get('field') == 'subnet4' for change in plan['changes']))
        self.assertNotIn('missing_kea_subnet', [c['type'] for c in plan['conflicts']])

    def test_missing_subnet_remains_schema_blocked(self):
        cfg = self._config()
        plan = a_09_dhcpServer.build_dhcp_server_plan(cfg, self._kea_payload(), {'rows': [], 'total': 0}, self._subnet_template())
        self.assertEqual(plan['status'], 'DRY_RUN_READY')
        self.assertTrue(any(c['type'] == 'missing_kea_subnet' for c in plan['warnings']))
        self.assertEqual(plan['controlled_write_test']['status'], 'UNSAFE_TO_CREATE_TEST_KEA_SUBNET')

    def test_invalid_template_blocks_schema(self):
        cfg = self._config()
        plan = a_09_dhcpServer.build_dhcp_server_plan(cfg, self._kea_payload(), {'rows': [], 'total': 0}, {'subnet4': {'subnet': ''}})
        self.assertTrue(any(c['type'] == 'unverified_subnet_template' for c in plan['conflicts']))

    def test_range_outside_lan_subnet_blocks(self):
        cfg = self._config(VALID_CONFIG.replace('range_start = 192.168.1.220', 'range_start = 10.0.0.10').replace('range_end = 192.168.1.250', 'range_end = 10.0.0.20'))
        plan = a_09_dhcpServer.build_dhcp_server_plan(cfg, self._kea_payload(), {'rows': [], 'total': 0}, self._subnet_template())
        self.assertTrue(any(c['type'] == 'range_outside_lan_subnet' for c in plan['conflicts']))

    def test_rollback_plan_documents_create_and_update(self):
        cfg = self._config()
        plan = a_09_dhcpServer.build_dhcp_server_plan(cfg, self._kea_payload(), {'rows': [], 'total': 0}, self._subnet_template())
        self.assertIn('subnet_create', plan['rollback_plan'])
        self.assertIn('subnet_update', plan['rollback_plan'])
        self.assertIn('add_subnet', plan['api_paths'])
        self.assertIn('set_subnet', plan['api_paths'])


if __name__ == '__main__':
    unittest.main()
