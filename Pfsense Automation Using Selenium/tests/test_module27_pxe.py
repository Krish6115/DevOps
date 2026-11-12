import unittest
import configparser
from libs.pxe_config import (
    PxeConfigurationError,
    load_pxe_configuration,
    PxeConfiguration,
    PxeEnvironment,
    PxeServerConfiguration,
    PxeCustomOption
)

class TestPxeConfig(unittest.TestCase):
    def setUp(self):
        self.parser = configparser.ConfigParser()
        self.parser.read_dict({
            'global': {'enabled': 'true'},
            'pxe_server': {
                'enabled': 'true',
                'package_name': 'tftpd',
                'bind_ip': '10.30.0.1',
                'boot_files': 'pxelinux.0'
            },
            'pxe_vlan_guest': {
                'enabled': 'true',
                'interface': 'opt2',
                'dhcp_start': '10.30.0.100',
                'dhcp_end': '10.30.0.200',
                'network_boot_enabled': 'true',
                'next_server': '10.30.0.1',
                'tftp_server': '10.30.0.1',
                'boot_filename': 'pxelinux.0'
            }
        })
        with open('test_pxe.ini', 'w') as f:
            self.parser.write(f)
            
        with open('pxelinux.0', 'w') as f:
            f.write("dummy")

    def tearDown(self):
        import os
        if os.path.exists('test_pxe.ini'):
            os.remove('test_pxe.ini')
        if os.path.exists('pxelinux.0'):
            os.remove('pxelinux.0')

    def test_valid_pxe_configuration(self):
        config = load_pxe_configuration('test_pxe.ini')
        self.assertTrue(config.enabled)
        self.assertEqual(config.server.bind_ip, '10.30.0.1')
        self.assertEqual(config.environments[0].next_server, '10.30.0.1')

    def test_missing_required_fields(self):
        self.parser.remove_option('pxe_vlan_guest', 'next_server')
        with open('test_pxe.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(PxeConfigurationError, 'next_server is required'):
            load_pxe_configuration('test_pxe.ini')

    def test_invalid_ip_addresses_and_cidrs(self):
        self.parser.set('pxe_vlan_guest', 'dhcp_start', '256.256.256.256')
        with open('test_pxe.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(PxeConfigurationError, 'not a valid IP address'):
            load_pxe_configuration('test_pxe.ini')

    def test_invalid_overlapping_dhcp_ranges(self):
        self.parser.set('pxe_vlan_guest', 'dhcp_start', '10.30.0.200')
        self.parser.set('pxe_vlan_guest', 'dhcp_end', '10.30.0.100')
        with open('test_pxe.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(PxeConfigurationError, 'DHCP start is after DHCP end'):
            load_pxe_configuration('test_pxe.ini')

    def test_missing_boot_filenames(self):
        self.parser.remove_option('pxe_vlan_guest', 'boot_filename')
        with open('test_pxe.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(PxeConfigurationError, 'at least one boot filename is required'):
            load_pxe_configuration('test_pxe.ini')

    def test_invalid_boot_filename_paths(self):
        self.parser.set('pxe_vlan_guest', 'boot_filename', 'C:\\Windows\\System32\\cmd.exe')
        with open('test_pxe.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(PxeConfigurationError, 'must use forward slashes'):
            load_pxe_configuration('test_pxe.ini')

    def test_tftp_bind_address_consistency(self):
        self.parser.set('pxe_server', 'bind_ip', '10.30.0.2')
        with open('test_pxe.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(PxeConfigurationError, 'must match pxe_server.bind_ip'):
            load_pxe_configuration('test_pxe.ini')

    def test_duplicate_custom_options(self):
        self.parser['pxe_option_1'] = {'pxe_section': 'pxe_vlan_guest', 'number': '66', 'item_type': 'text', 'value': '10.30.0.1'}
        with open('test_pxe.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(PxeConfigurationError, 'use built-in PXE fields instead of custom option 66'):
            load_pxe_configuration('test_pxe.ini')

    def test_write_access_safety_defaults(self):
        # By default, load_pxe_configuration uses PxeServerConfiguration which defaults write_access to False
        config = load_pxe_configuration('test_pxe.ini')
        self.assertFalse(config.server.write_access)

    def test_boot_payload_absent(self):
        import os
        os.remove('pxelinux.0')
        with self.assertRaisesRegex(PxeConfigurationError, 'pxe_server.boot_files does not exist'):
            load_pxe_configuration('test_pxe.ini')


from unittest.mock import patch, MagicMock


class TestPxeAutomation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        patcher = patch('libs.pxe_config.load_pxe_configuration')
        mock_load = patcher.start()
        mock_config = MagicMock()
        mock_config.enabled = False
        mock_config.log_max_bytes = 1048576
        mock_config.log_backup_count = 5
        mock_config.log_file = "test.log"
        mock_load.return_value = mock_config

        import libs.a_27_dhcpPxeBoot
        cls.mod = libs.a_27_dhcpPxeBoot

        from selenium.webdriver.common.by import By
        from selenium.common.exceptions import NoSuchElementException, TimeoutException
        cls.mod.By = By
        cls.mod.NoSuchElementException = NoSuchElementException
        cls.mod.TimeoutException = TimeoutException

        patcher.stop()

    def test_select_match_returns_true_only_on_change(self):
        mock_el = MagicMock()
        mock_opt1 = MagicMock()
        mock_opt1.get_attribute.return_value = "text"
        mock_opt1.text = "Text"
        mock_opt1.is_selected.return_value = True

        mock_opt2 = MagicMock()
        mock_opt2.get_attribute.return_value = "string"
        mock_opt2.text = "String"
        mock_opt2.is_selected.return_value = False

        with patch.object(self.mod, '_first_element', return_value=mock_el), \
             patch('libs.a_27_dhcpPxeBoot.Select') as mock_select:
            mock_sel_inst = mock_select.return_value
            mock_sel_inst.options = [mock_opt1, mock_opt2]

            # Already selected -> no change, returns False
            res1 = self.mod._select_match("itemtype0", "text")
            self.assertFalse(res1)
            mock_sel_inst.select_by_visible_text.assert_not_called()

            # Different option -> selects and returns True
            res2 = self.mod._select_match("itemtype0", "string")
            self.assertTrue(res2)
            mock_sel_inst.select_by_visible_text.assert_called_with("String")

    def test_environment_matches_detects_dhcp_enabled_discrepancy(self):
        env = PxeEnvironment(
            section='pxe_test', enabled=True, interface='opt2', description='Test',
            dhcp_enabled=True, dhcp_start='10.30.0.100', dhcp_end='10.30.0.200',
            gateway='10.30.0.1', dns_servers=(), lease_time=None, max_lease_time=None,
            network_boot_enabled=True, next_server='10.30.0.1', boot_filename='pxelinux.0',
            bios_filename='', uefi_32_filename='', uefi_64_filename='',
            uefi_32_arm_filename='', uefi_64_arm_filename='', http_boot_url='',
            root_path='', tftp_server='10.30.0.1', custom_options=()
        )
        mock_enable = MagicMock()
        mock_enable.is_selected.return_value = False

        with patch.object(self.mod, '_first_element') as mock_first:
            mock_first.side_effect = lambda ids, required=False: mock_enable if "enable" in ids else MagicMock()
            # Since dhcp_enabled is True in env, but UI element is_selected() is False, should not match
            self.assertFalse(self.mod._environment_matches(env))

            # When UI element is_selected() matches True
            mock_enable.is_selected.return_value = True
            with patch.object(self.mod, '_field_value') as mock_val:
                mock_val.side_effect = lambda field: {
                    'range_from': '10.30.0.100',
                    'range_to': '10.30.0.200',
                    'gateway': '10.30.0.1',
                    'nextserver': '10.30.0.1',
                    'filename': 'pxelinux.0',
                    'tftp': '10.30.0.1'
                }.get(field, '')
                self.assertTrue(self.mod._environment_matches(env))

    def test_environment_matches_detects_custom_option_itemtype_discrepancy(self):
        opt = PxeCustomOption(
            section='pxe_option_test', pxe_section='pxe_test',
            number=209, item_type='string', value='boot.cfg', enabled=True
        )
        env = PxeEnvironment(
            section='pxe_test', enabled=True, interface='opt2', description='Test',
            dhcp_enabled=None, dhcp_start='', dhcp_end='',
            gateway='', dns_servers=(), lease_time=None, max_lease_time=None,
            network_boot_enabled=True, next_server='10.30.0.1', boot_filename='pxelinux.0',
            bios_filename='', uefi_32_filename='', uefi_64_filename='',
            uefi_32_arm_filename='', uefi_64_arm_filename='', http_boot_url='',
            root_path='', tftp_server='', custom_options=(opt,)
        )
        mock_netboot = MagicMock()
        mock_netboot.is_selected.return_value = True
        mock_type_el = MagicMock()
        mock_opt = MagicMock()
        mock_opt.get_attribute.return_value = "text"
        mock_opt.text = "Text"

        with patch.object(self.mod, '_find_custom_option', return_value=0), \
             patch.object(self.mod, '_field_value') as mock_val, \
             patch.object(self.mod, '_first_element') as mock_first, \
             patch('libs.a_27_dhcpPxeBoot.Select') as mock_sel:
            mock_val.side_effect = lambda field: 'boot.cfg' if field == 'value0' else {
                'nextserver': '10.30.0.1', 'filename': 'pxelinux.0'
            }.get(field, '')
            mock_first.side_effect = lambda ids, required=False: mock_netboot if 'netboot' in ids else mock_type_el
            mock_sel.return_value.first_selected_option = mock_opt
            # Current selected in UI is 'text', expected is 'string' -> False
            self.assertFalse(self.mod._environment_matches(env))

            # When UI is 'string' -> True
            mock_opt.get_attribute.return_value = "string"
            mock_opt.text = "String"
            self.assertTrue(self.mod._environment_matches(env))

    def test_configure_environment_idempotent_no_save_called(self):
        env = PxeEnvironment(
            section='pxe_test', enabled=True, interface='opt2', description='Test',
            dhcp_enabled=None, dhcp_start='', dhcp_end='',
            gateway='', dns_servers=(), lease_time=None, max_lease_time=None,
            network_boot_enabled=True, next_server='10.30.0.1', boot_filename='pxelinux.0',
            bios_filename='', uefi_32_filename='', uefi_64_filename='',
            uefi_32_arm_filename='', uefi_64_arm_filename='', http_boot_url='',
            root_path='', tftp_server='', custom_options=()
        )
        with patch.object(self.mod, '_navigate'), \
             patch.object(self.mod, '_show_advanced'), \
             patch.object(self.mod, '_environment_matches', return_value=True), \
             patch.object(self.mod, '_save') as mock_save:
            res = self.mod._configure_environment(env)
            self.assertFalse(res['changed'])
            mock_save.assert_not_called()

    def test_configure_tftp_server_skips_install_when_service_row_exists(self):
        server = PxeServerConfiguration(
            enabled=True, install_package=True, package_name='tftpd',
            bind_ip='10.30.0.1', ipv4_only=True, max_block_size=None,
            write_access=False, request_logging=True, start_service=False,
            verify_service=False, boot_files=()
        )
        mock_row = MagicMock()
        mock_install = MagicMock()
        self.mod.installPackage = mock_install
        mock_elem = MagicMock()
        mock_elem.is_selected.return_value = True
        mock_elem.get_attribute.return_value = '10.30.0.1'
        with patch.object(self.mod, '_navigate'), \
             patch.object(self.mod, '_service_row', return_value=mock_row), \
             patch.object(self.mod, '_set_checkbox', return_value=False), \
             patch.object(self.mod, '_fill_if_changed', return_value=False), \
             patch.object(self.mod, '_upload_boot_files', return_value=0), \
             patch.object(self.mod, '_first_element', return_value=mock_elem), \
             patch.object(self.mod, '_tftpd_running', return_value=True):
            res = self.mod._configure_tftp_server(server)
            self.assertTrue(res['enabled'])
            mock_install.assert_not_called()


if __name__ == '__main__':
    unittest.main()
