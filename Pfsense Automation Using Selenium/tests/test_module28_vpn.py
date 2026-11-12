import unittest
import configparser
from libs.vpn_config import (
    VpnConfigurationError,
    load_vpn_configuration,
    VpnConfiguration,
    VpnDefinition
)

class TestVpnConfig(unittest.TestCase):
    def setUp(self):
        self.parser = configparser.ConfigParser()
        self.parser.read_dict({
            'global': {'enabled': 'true'},
            'vpn_test': {
                'enabled': 'true',
                'vpn_type': 'openvpn',
                'name': 'Test_VPN',
                'mode': 'p2p_shared_key',
                'interface': 'wan',
                'protocol': 'UDP4',
                'local_port': '1194',
                'tunnel_network': '10.8.0.0/24',
                'local_networks': '192.168.1.0/24',
                'remote_networks': '192.168.2.0/24',
                'data_ciphers': 'AES-256-GCM',
                'use_auto_shared_key': 'false',
                'shared_key': 'BEGIN OpenVPN Static key V1\ndummy\nEND OpenVPN Static key V1',
                'create_wan_rule': 'true',
                'allow_source': '1.2.3.4/32',
                'allow_destination_port': '1194'
            }
        })
        with open('test_vpn.ini', 'w') as f:
            self.parser.write(f)

    def tearDown(self):
        import os
        if os.path.exists('test_vpn.ini'):
            os.remove('test_vpn.ini')

    def test_valid_vpn_configuration(self):
        config = load_vpn_configuration('test_vpn.ini')
        self.assertTrue(config.enabled)
        self.assertEqual(config.vpns[0].local_port, 1194)

    def test_unsupported_vpn_types_and_modes(self):
        self.parser.set('vpn_test', 'vpn_type', 'ipsec')
        with open('test_vpn.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(VpnConfigurationError, 'vpn_type is unsupported: ipsec'):
            load_vpn_configuration('test_vpn.ini')

    def test_invalid_ports_and_protocols(self):
        self.parser.set('vpn_test', 'local_port', '99999')
        with open('test_vpn.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(VpnConfigurationError, 'local_port must be 1-65535'):
            load_vpn_configuration('test_vpn.ini')

    def test_duplicate_vpn_names_and_listeners(self):
        self.parser['vpn_duplicate'] = dict(self.parser['vpn_test'])
        self.parser.set('vpn_duplicate', 'name', 'Test_VPN2')
        with open('test_vpn.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(VpnConfigurationError, 'duplicate VPN listener'):
            load_vpn_configuration('test_vpn.ini')

    def test_invalid_tunnel_networks(self):
        self.parser.set('vpn_test', 'tunnel_network', '10.8.0.0/8')
        with open('test_vpn.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(VpnConfigurationError, 'tunnel_network must be /24 through /30'):
            load_vpn_configuration('test_vpn.ini')

    def test_tunnel_network_overlap(self):
        self.parser.set('vpn_test', 'local_networks', '10.8.0.0/24')
        with open('test_vpn.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(VpnConfigurationError, 'overlaps vpn_test.tunnel_network'):
            load_vpn_configuration('test_vpn.ini')

    def test_invalid_dns_addresses(self):
        self.parser.set('vpn_test', 'dns_servers', '999.999.999.999')
        with open('test_vpn.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(VpnConfigurationError, 'is not a valid IP address'):
            load_vpn_configuration('test_vpn.ini')

    def test_missing_or_invalid_shared_key(self):
        self.parser.set('vpn_test', 'shared_key', 'just_a_string')
        with open('test_vpn.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(VpnConfigurationError, 'is not an OpenVPN static key block'):
            load_vpn_configuration('test_vpn.ini')

    def test_cryptographic_and_keepalive_validation(self):
        self.parser.set('vpn_test', 'keepalive_interval', '100')
        self.parser.set('vpn_test', 'keepalive_timeout', '50')
        with open('test_vpn.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(VpnConfigurationError, 'keepalive_timeout must exceed keepalive_interval'):
            load_vpn_configuration('test_vpn.ini')

    def test_unsafe_wan_firewall_rules(self):
        self.parser.set('vpn_test', 'create_wan_rule', 'true')
        self.parser.set('vpn_test', 'allow_source', 'any')
        with open('test_vpn.ini', 'w') as f:
            self.parser.write(f)
        with self.assertRaisesRegex(VpnConfigurationError, 'requires a restricted allow_source, not any'):
            load_vpn_configuration('test_vpn.ini')


from unittest.mock import patch, MagicMock
from libs.vpn_config import VpnDefinition

class TestVpnFirewall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        patcher = patch('libs.vpn_config.load_vpn_configuration')
        mock_load = patcher.start()
        mock_config = MagicMock()
        mock_config.enabled = False
        mock_config.log_max_bytes = 1048576
        mock_config.log_backup_count = 5
        mock_config.log_file = "test.log"
        mock_load.return_value = mock_config
        
        import libs.a_28_vpnAutomation
        cls.mod = libs.a_28_vpnAutomation
        
        from selenium.webdriver.common.by import By
        from selenium.common.exceptions import NoSuchElementException, TimeoutException
        cls.mod.By = By
        cls.mod.NoSuchElementException = NoSuchElementException
        cls.mod.TimeoutException = TimeoutException
        cls.mod.driver = MagicMock()
        
        patcher.stop()

    def test_wan_rule_creation_when_enabled(self):
        vpn = VpnDefinition(
            section='vpn_test', enabled=True, vpn_type='openvpn', name='Test_VPN', mode='p2p_shared_key',
            disabled=False, interface='wan', protocol='UDP4', local_port=1194, tunnel_network='10.8.0.0/24',
            tunnel_networkv6='', local_networks=('192.168.1.0/24',), remote_networks=('192.168.2.0/24',),
            dns_servers=(), dns_domain='', mtu=None, keepalive_interval=None, keepalive_timeout=None,
            max_clients=None, data_ciphers=('AES-256-GCM',), fallback_cipher='AES-256-CBC', digest='SHA256',
            compression='no', topology='subnet', use_auto_shared_key=True, shared_key='',
            create_wan_rule=True, wan_rule_description='WAN Rule', allow_source='1.2.3.4/32',
            allow_destination='wan_address', allow_destination_port=1194, monitoring_enabled=False
        )
        with patch.object(self.mod, '_add_firewall_rule') as mock_add:
            mock_add.return_value = True
            self.mod._configure_vpn_firewall(vpn)
            self.assertEqual(mock_add.call_count, 3)
            
    def test_no_wan_rule_when_disabled(self):
        vpn = VpnDefinition(
            section='vpn_test', enabled=True, vpn_type='openvpn', name='Test_VPN', mode='p2p_shared_key',
            disabled=False, interface='wan', protocol='UDP4', local_port=1194, tunnel_network='10.8.0.0/24',
            tunnel_networkv6='', local_networks=('192.168.1.0/24',), remote_networks=('192.168.2.0/24',),
            dns_servers=(), dns_domain='', mtu=None, keepalive_interval=None, keepalive_timeout=None,
            max_clients=None, data_ciphers=('AES-256-GCM',), fallback_cipher='AES-256-CBC', digest='SHA256',
            compression='no', topology='subnet', use_auto_shared_key=True, shared_key='',
            create_wan_rule=False, wan_rule_description='WAN Rule', allow_source='any',
            allow_destination='wan_address', allow_destination_port=1194, monitoring_enabled=False
        )
        with patch.object(self.mod, '_add_firewall_rule') as mock_add:
            mock_add.return_value = True
            self.mod._configure_vpn_firewall(vpn)
            self.assertEqual(mock_add.call_count, 2)
            self.assertEqual(mock_add.call_args[1]['interface_id'], 'openvpn')

    def test_openvpn_traffic_rule_with_multiple_networks(self):
        vpn = VpnDefinition(
            section='vpn_test', enabled=True, vpn_type='openvpn', name='Test_VPN', mode='p2p_shared_key',
            disabled=False, interface='wan', protocol='UDP4', local_port=1194, tunnel_network='10.8.0.0/24',
            tunnel_networkv6='', local_networks=('192.168.1.0/24', '192.168.3.0/24'), remote_networks=('192.168.2.0/24',),
            dns_servers=(), dns_domain='', mtu=None, keepalive_interval=None, keepalive_timeout=None,
            max_clients=None, data_ciphers=('AES-256-GCM',), fallback_cipher='AES-256-CBC', digest='SHA256',
            compression='no', topology='subnet', use_auto_shared_key=True, shared_key='',
            create_wan_rule=False, wan_rule_description='WAN Rule', allow_source='any',
            allow_destination='wan_address', allow_destination_port=1194, monitoring_enabled=False
        )
        with patch.object(self.mod, '_add_firewall_rule') as mock_add:
            mock_add.return_value = True
            self.mod._configure_vpn_firewall(vpn)
            self.assertEqual(mock_add.call_count, 4)

    def test_incorrect_destination_mappings(self):
        vpn = VpnDefinition(
            section='vpn_test', enabled=True, vpn_type='openvpn', name='Test_VPN', mode='p2p_shared_key',
            disabled=False, interface='opt1', protocol='TCP4', local_port=1194, tunnel_network='10.8.0.0/24',
            tunnel_networkv6='', local_networks=('192.168.1.0/24',), remote_networks=(),
            dns_servers=(), dns_domain='', mtu=None, keepalive_interval=None, keepalive_timeout=None,
            max_clients=None, data_ciphers=('AES-256-GCM',), fallback_cipher='AES-256-CBC', digest='SHA256',
            compression='no', topology='subnet', use_auto_shared_key=True, shared_key='',
            create_wan_rule=True, wan_rule_description='WAN Rule', allow_source='any',
            allow_destination='10.20.30.40/32', allow_destination_port=1194, monitoring_enabled=False
        )
        with patch.object(self.mod, '_add_firewall_rule') as mock_add:
            mock_add.return_value = True
            self.mod._configure_vpn_firewall(vpn)
            
            mock_add.assert_any_call(
                interface_id='opt1',
                description='WAN Rule',
                action='pass',
                protocol='tcp',
                source_type='any',
                source='',
                source_ports='',
                destination_type='network',
                destination='10.20.30.40/32',
                destination_ports='1194'
            )

    def test_missing_local_networks_fails_clearly(self):
        vpn = VpnDefinition(
            section='vpn_test', enabled=True, vpn_type='openvpn', name='Test_VPN', mode='p2p_shared_key',
            disabled=False, interface='wan', protocol='UDP4', local_port=1194, tunnel_network='10.8.0.0/24',
            tunnel_networkv6='', local_networks=(), remote_networks=('192.168.2.0/24',),
            dns_servers=(), dns_domain='', mtu=None, keepalive_interval=None, keepalive_timeout=None,
            max_clients=None, data_ciphers=('AES-256-GCM',), fallback_cipher='AES-256-CBC', digest='SHA256',
            compression='no', topology='subnet', use_auto_shared_key=True, shared_key='',
            create_wan_rule=False, wan_rule_description='WAN Rule', allow_source='any',
            allow_destination='wan_address', allow_destination_port=1194, monitoring_enabled=False
        )
        with self.assertRaisesRegex(RuntimeError, "Missing local_networks for VPN Test_VPN to construct safe tunnel rule"):
            self.mod._configure_vpn_firewall(vpn)

    def test_strict_field_verification_and_conflict(self):
        mock_body1 = MagicMock()
        mock_body1.get_attribute.return_value = 'traffic is passed'
        mock_body2 = MagicMock()
        mock_body2.text = 'tcp'
        mock_body_src = MagicMock()
        mock_body_src.text = '*'
        mock_body_dst = MagicMock()
        mock_body_dst.text = '*'
        mock_body_port_src = MagicMock()
        mock_body_port_src.text = '*'
        mock_body_port_dst = MagicMock()
        mock_body_port_dst.text = '*'
        mock_body3 = MagicMock()
        mock_body3.text = 'WAN Rule'
        
        mock_row = MagicMock()
        mock_row.find_elements.return_value = [MagicMock()] * 12
        mock_row.find_elements.return_value[1] = mock_body1
        mock_row.find_elements.return_value[3] = mock_body2
        mock_row.find_elements.return_value[4] = mock_body_src
        mock_row.find_elements.return_value[5] = mock_body_port_src
        mock_row.find_elements.return_value[6] = mock_body_dst
        mock_row.find_elements.return_value[7] = mock_body_port_dst
        mock_row.find_elements.return_value[11] = mock_body3
        
        mock_table = MagicMock()
        mock_table.find_elements.return_value = [mock_row]
        
        with patch.object(self.mod, 'driver') as mock_driver:
            mock_driver.find_element.return_value = mock_table
            
            # Wildcard port in table (*) fails when specific port (1195) is expected
            with self.assertRaisesRegex(RuntimeError, r"Conflict: .* ports: \*, \*"):
                self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'any', '', 'any', 'any', '', '1195')

            # Unrecognized action fails
            mock_body1.get_attribute.return_value = 'unrecognized random title'
            with self.assertRaisesRegex(RuntimeError, r"Conflict: .*\(Found: unrecognized"):
                self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'any', '', 'any', 'any', '', 'any')

            # Incorrect protocol fails (expects exact match, not substring)
            mock_body1.get_attribute.return_value = 'traffic is passed'
            mock_body2.text = 'tcp/udp'
            with self.assertRaisesRegex(RuntimeError, r"Conflict: .*\(Found: pass, tcp/udp"):
                self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'any', '', 'any', 'any', '', 'any')

            # Incorrect address mapping fails (exact comparison instead of substring)
            mock_body2.text = 'tcp'
            mock_body_src.text = 'LAN address (192.168.1.0/24)'
            with self.assertRaisesRegex(RuntimeError, r"Conflict: .*\(Found: pass, tcp, lan address \(192\.168\.1\.0/24\), \*, ports:"):
                self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'lanip', '', 'any', 'any', '', 'any')

            # CIDR broader mismatch fails (10.0.0.0/16 != 10.0.0.0/24)
            mock_body_src.text = '10.0.0.0/16'
            with self.assertRaisesRegex(RuntimeError, r"Conflict: .*\(Found: pass, tcp, 10\.0\.0\.0/16, \*, ports:"):
                self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'network', '10.0.0.0/24', 'any', 'any', '', 'any')

            # Named port mapping succeeds
            mock_body_src.text = 'WAN address'
            mock_body_port_src.text = '*'
            mock_body_port_dst.text = 'HTTPS (443)'
            result = self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'wanip', '', 'any', 'any', '', '443')
            self.assertTrue(result)
            
            # Port substring mismatch fails (1443 != 443)
            mock_body_port_dst.text = '1443'
            with self.assertRaisesRegex(RuntimeError, r"Conflict: .* ports: \*, 1443"):
                self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'wanip', '', 'any', 'any', '', '443')
                
            # Port range mismatch fails
            mock_body_port_dst.text = '443-445'
            with self.assertRaisesRegex(RuntimeError, r"Conflict: .* ports: \*, 443-445"):
                self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'wanip', '', 'any', 'any', '', '443')
                
            # Compound port list mismatch fails
            mock_body_port_dst.text = '80, 443'
            with self.assertRaisesRegex(RuntimeError, r"Conflict: .* ports: \*, 80, 443"):
                self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'wanip', '', 'any', 'any', '', '443')
                
            # Source port wildcard vs destination port specific
            mock_body_port_src.text = '*'
            mock_body_port_dst.text = '*'
            with self.assertRaisesRegex(RuntimeError, r"Conflict: .* ports: \*, \*"):
                self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'wanip', '', 'any', 'any', '', '443')
                
            mock_body_port_src.text = '*'
            mock_body_port_dst.text = '*'
            with self.assertRaisesRegex(RuntimeError, r"Conflict: .* ports: \*, \*"):
                self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'wanip', '', '443', 'any', '', 'any')

            # Valid /32 normalization mapping succeeds
            mock_body_src.text = '1.2.3.4'
            mock_body_port_dst.text = '*'
            result = self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'single', '1.2.3.4/32', 'any', 'any', '', 'any')
            self.assertTrue(result)
            
            # Both sides any/empty match
            mock_body_port_src.text = '*'
            mock_body_port_dst.text = '*'
            result2 = self.mod._verify_rule_in_table('WAN Rule', 'pass', 'tcp', 'single', '1.2.3.4/32', 'any', 'any', '', '')
            self.assertTrue(result2)

    @patch('libs.a_28_vpnAutomation._navigate')
    @patch('libs.a_28_vpnAutomation._save')
    @patch('libs.a_28_vpnAutomation._verify_rule_in_table')
    def test_idempotency_when_rules_exist(self, mock_verify, mock_save, mock_navigate):
        mock_verify.return_value = True
        result = self.mod._add_firewall_rule('wan', 'WAN Rule', 'pass', 'udp', 'any', '', '', 'wanip', '', '1194')
        self.assertFalse(result)
        mock_save.assert_not_called()

    @patch('libs.a_28_vpnAutomation._navigate')
    @patch('libs.a_28_vpnAutomation._save')
    @patch('libs.a_28_vpnAutomation._verify_rule_in_table')
    @patch('libs.a_28_vpnAutomation._select_value')
    @patch('libs.a_28_vpnAutomation._fill_if_changed')
    @patch('libs.a_28_vpnAutomation._first_element')
    @patch('libs.a_28_vpnAutomation._configure_endpoint')
    @patch('libs.a_28_vpnAutomation._configure_port_range')
    def test_verification_failure_on_save(self, mock_port, mock_end, mock_first, mock_fill, mock_select, mock_verify, mock_save, mock_navigate):
        mock_verify.side_effect = [False, False]
        with self.assertRaisesRegex(RuntimeError, "Firewall rule save did not persist: WAN Rule"):
            self.mod._add_firewall_rule('wan', 'WAN Rule', 'pass', 'udp', 'any', '', '', 'wanip', '', '1194')
            
    def test_existing_unrelated_rules_preserved(self):
        import inspect
        source_code = inspect.getsource(self.mod._add_firewall_rule)
        self.assertNotIn("delete", source_code.lower())
        self.assertNotIn("del", source_code.lower())

    def test_firewall_protocol_ipv4_udp_matches_udp(self):
        mock_body1 = MagicMock()
        mock_body1.get_attribute.return_value = 'traffic is passed'
        mock_body2 = MagicMock()
        mock_body2.text = 'IPv4 UDP'
        mock_body_src = MagicMock()
        mock_body_src.text = '*'
        mock_body_port_src = MagicMock()
        mock_body_port_src.text = '*'
        mock_body_dst = MagicMock()
        mock_body_dst.text = 'WAN address'
        mock_body_port_dst = MagicMock()
        mock_body_port_dst.text = '1195'
        mock_body_desc = MagicMock()
        mock_body_desc.text = 'Allow ADMIN_P2P_VPN'

        mock_row = MagicMock()
        mock_row.find_elements.return_value = [MagicMock()] * 12
        mock_row.find_elements.return_value[1] = mock_body1
        mock_row.find_elements.return_value[3] = mock_body2
        mock_row.find_elements.return_value[4] = mock_body_src
        mock_row.find_elements.return_value[5] = mock_body_port_src
        mock_row.find_elements.return_value[6] = mock_body_dst
        mock_row.find_elements.return_value[7] = mock_body_port_dst
        mock_row.find_elements.return_value[11] = mock_body_desc

        mock_table = MagicMock()
        mock_table.find_elements.return_value = [mock_row]

        with patch.object(self.mod, 'driver') as mock_driver:
            mock_driver.find_element.return_value = mock_table
            result = self.mod._verify_rule_in_table(
                'Allow ADMIN_P2P_VPN', 'pass', 'udp', 'any', '', '', 'wanip', '', '1195'
            )
            self.assertTrue(result)

    def test_firewall_protocol_mismatch_raises_conflict(self):
        mock_body1 = MagicMock()
        mock_body1.get_attribute.return_value = 'traffic is passed'
        mock_body2 = MagicMock()
        mock_body2.text = 'IPv4 TCP'
        mock_body_src = MagicMock()
        mock_body_src.text = '*'
        mock_body_port_src = MagicMock()
        mock_body_port_src.text = '*'
        mock_body_dst = MagicMock()
        mock_body_dst.text = 'WAN address'
        mock_body_port_dst = MagicMock()
        mock_body_port_dst.text = '1195'
        mock_body_desc = MagicMock()
        mock_body_desc.text = 'Allow ADMIN_P2P_VPN'

        mock_row = MagicMock()
        mock_row.find_elements.return_value = [MagicMock()] * 12
        mock_row.find_elements.return_value[1] = mock_body1
        mock_row.find_elements.return_value[3] = mock_body2
        mock_row.find_elements.return_value[4] = mock_body_src
        mock_row.find_elements.return_value[5] = mock_body_port_src
        mock_row.find_elements.return_value[6] = mock_body_dst
        mock_row.find_elements.return_value[7] = mock_body_port_dst
        mock_row.find_elements.return_value[11] = mock_body_desc

        mock_table = MagicMock()
        mock_table.find_elements.return_value = [mock_row]

        with patch.object(self.mod, 'driver') as mock_driver:
            mock_driver.find_element.return_value = mock_table
            with self.assertRaisesRegex(RuntimeError, r"Conflict: Rule 'Allow ADMIN_P2P_VPN' exists but properties do not match"):
                self.mod._verify_rule_in_table(
                    'Allow ADMIN_P2P_VPN', 'pass', 'udp', 'any', '', '', 'wanip', '', '1195'
                )

    def test_firewall_protocol_whitespace_normalized(self):
        mock_body1 = MagicMock()
        mock_body1.get_attribute.return_value = 'traffic is passed'
        mock_body2 = MagicMock()
        mock_body2.text = 'IPv4  *'  # Two spaces as rendered by pfSense
        mock_body_src = MagicMock()
        mock_body_src.text = '10.80.0.0/30'
        mock_body_port_src = MagicMock()
        mock_body_port_src.text = '*'
        mock_body_dst = MagicMock()
        mock_body_dst.text = '192.168.1.0/24'
        mock_body_port_dst = MagicMock()
        mock_body_port_dst.text = '*'
        mock_body_desc = MagicMock()
        mock_body_desc.text = 'ADMIN_P2P_VPN - Tunnel Traffic 0_0'

        mock_row = MagicMock()
        mock_row.find_elements.return_value = [MagicMock()] * 12
        mock_row.find_elements.return_value[1] = mock_body1
        mock_row.find_elements.return_value[3] = mock_body2
        mock_row.find_elements.return_value[4] = mock_body_src
        mock_row.find_elements.return_value[5] = mock_body_port_src
        mock_row.find_elements.return_value[6] = mock_body_dst
        mock_row.find_elements.return_value[7] = mock_body_port_dst
        mock_row.find_elements.return_value[11] = mock_body_desc

        mock_table = MagicMock()
        mock_table.find_elements.return_value = [mock_row]

        with patch.object(self.mod, 'driver') as mock_driver:
            mock_driver.find_element.return_value = mock_table
            result = self.mod._verify_rule_in_table(
                'ADMIN_P2P_VPN - Tunnel Traffic 0_0', 'pass', 'any', 'network', '10.80.0.0/30', '', 'network', '192.168.1.0/24', ''
            )
            self.assertTrue(result)


class TestVpnServerVerification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import libs.a_28_vpnAutomation
        cls.mod = libs.a_28_vpnAutomation
        cls.mod.driver = MagicMock()
        cls.mod.By = MagicMock()

    def _sample_vpn(self, **overrides):
        defaults = dict(
            section='vpn_test', enabled=True, vpn_type='openvpn', name='ADMIN_P2P_VPN',
            mode='p2p_shared_key', disabled=False, interface='wan', protocol='UDP',
            local_port=1195, tunnel_network='10.80.0.0/30', tunnel_networkv6='',
            local_networks=('192.168.1.0/24',), remote_networks=(), dns_servers=('192.168.1.1',),
            dns_domain='', mtu=None, keepalive_interval=10, keepalive_timeout=60,
            max_clients=None, data_ciphers=('AES-256-GCM', 'AES-128-GCM'),
            fallback_cipher='AES-256-CBC', digest='SHA256', compression='no',
            topology='subnet', use_auto_shared_key=True, shared_key='',
            create_wan_rule=False, wan_rule_description='Allow ADMIN_P2P_VPN',
            allow_source='any', allow_destination='wan_address',
            allow_destination_port=1195, monitoring_enabled=False
        )
        defaults.update(overrides)
        return VpnDefinition(**defaults)

    def test_server_verification_success(self):
        vpn = self._sample_vpn()
        values = {
            "description": "ADMIN_P2P_VPN",
            "mode": "p2p_shared_key",
            "protocol": "UDP",
            "interface": "wan",
            "local_port": "1195",
            "tunnel_network": "10.80.0.0/30",
            "local_network": "192.168.1.0/24",
            "remote_network": "",
        }
        with patch.object(self.mod, '_field_value', side_effect=lambda k: values.get(k, '')):
            mock_elem = MagicMock()
            mock_elem.is_selected.return_value = False
            with patch.object(self.mod, '_first_element', return_value=mock_elem):
                # Should not raise
                self.mod._verify_openvpn_server(vpn)

    def test_server_verification_detects_port_discrepancy(self):
        vpn = self._sample_vpn()
        values = {
            "description": "ADMIN_P2P_VPN",
            "mode": "p2p_shared_key",
            "protocol": "UDP",
            "interface": "wan",
            "local_port": "1194",  # Discrepancy!
            "tunnel_network": "10.80.0.0/30",
            "local_network": "192.168.1.0/24",
            "remote_network": "",
        }
        with patch.object(self.mod, '_field_value', side_effect=lambda k: values.get(k, '')):
            with self.assertRaisesRegex(RuntimeError, r"local_port=1194 expected 1195"):
                self.mod._verify_openvpn_server(vpn)

    def test_server_verification_detects_mode_discrepancy(self):
        vpn = self._sample_vpn()
        values = {
            "description": "ADMIN_P2P_VPN",
            "mode": "server_tls",  # Discrepancy!
            "protocol": "UDP",
            "interface": "wan",
            "local_port": "1195",
            "tunnel_network": "10.80.0.0/30",
            "local_network": "192.168.1.0/24",
            "remote_network": "",
        }
        with patch.object(self.mod, '_field_value', side_effect=lambda k: values.get(k, '')):
            with self.assertRaisesRegex(RuntimeError, r"mode=server_tls expected p2p_shared_key"):
                self.mod._verify_openvpn_server(vpn)

    def test_server_verification_detects_tunnel_discrepancy(self):
        vpn = self._sample_vpn()
        values = {
            "description": "ADMIN_P2P_VPN",
            "mode": "p2p_shared_key",
            "protocol": "UDP",
            "interface": "wan",
            "local_port": "1195",
            "tunnel_network": "10.99.0.0/30",  # Discrepancy!
            "local_network": "192.168.1.0/24",
            "remote_network": "",
        }
        with patch.object(self.mod, '_field_value', side_effect=lambda k: values.get(k, '')):
            with self.assertRaisesRegex(RuntimeError, r"tunnel_network=10\.99\.0\.0/30 expected 10\.80\.0\.0/30"):
                self.mod._verify_openvpn_server(vpn)

    def test_server_verification_detects_disabled_discrepancy(self):
        vpn = self._sample_vpn(disabled=False)
        values = {
            "description": "ADMIN_P2P_VPN",
            "mode": "p2p_shared_key",
            "protocol": "UDP",
            "interface": "wan",
            "local_port": "1195",
            "tunnel_network": "10.80.0.0/30",
            "local_network": "192.168.1.0/24",
            "remote_network": "",
        }
        with patch.object(self.mod, '_field_value', side_effect=lambda k: values.get(k, '')):
            mock_elem = MagicMock()
            mock_elem.is_selected.return_value = True  # Discrepancy: server is disabled
            with patch.object(self.mod, '_first_element', return_value=mock_elem):
                with self.assertRaisesRegex(RuntimeError, r"OpenVPN disabled state verification failed"):
                    self.mod._verify_openvpn_server(vpn)

    @patch('libs.a_28_vpnAutomation._navigate')
    @patch('libs.a_28_vpnAutomation._save')
    @patch('libs.a_28_vpnAutomation._verify_openvpn_server')
    @patch('libs.a_28_vpnAutomation._configure_vpn_firewall')
    @patch('libs.a_28_vpnAutomation._find_openvpn_edit_url')
    @patch('libs.a_28_vpnAutomation._fill_if_changed')
    @patch('libs.a_28_vpnAutomation._select_value')
    @patch('libs.a_28_vpnAutomation._select_multiple_values')
    @patch('libs.a_28_vpnAutomation._set_checkbox')
    def test_configure_openvpn_server_repairs_discrepancy(
        self, mock_checkbox, mock_multiselect, mock_select, mock_fill, mock_find_url,
        mock_firewall, mock_verify, mock_save, mock_navigate
    ):
        vpn = self._sample_vpn()
        mock_find_url.return_value = "http://10.0.0.1/vpn_openvpn_server.php?act=edit&id=0"
        # Simulate local_port was changed/repaired
        mock_fill.side_effect = lambda field, val, **kw: field == "local_port"
        mock_select.return_value = False
        mock_multiselect.return_value = False
        mock_checkbox.return_value = False

        result = self.mod._configure_openvpn_server(vpn)
        self.assertTrue(result["changed"])
        mock_save.assert_called_once()
        mock_verify.assert_called_once_with(vpn)
        mock_firewall.assert_called_once_with(vpn)

    @patch('libs.a_28_vpnAutomation._navigate')
    @patch('libs.a_28_vpnAutomation._save')
    @patch('libs.a_28_vpnAutomation._verify_openvpn_server')
    @patch('libs.a_28_vpnAutomation._configure_vpn_firewall')
    @patch('libs.a_28_vpnAutomation._find_openvpn_edit_url')
    @patch('libs.a_28_vpnAutomation._fill_if_changed')
    @patch('libs.a_28_vpnAutomation._select_value')
    @patch('libs.a_28_vpnAutomation._select_multiple_values')
    @patch('libs.a_28_vpnAutomation._set_checkbox')
    def test_configure_openvpn_server_idempotent_no_save(
        self, mock_checkbox, mock_multiselect, mock_select, mock_fill, mock_find_url,
        mock_firewall, mock_verify, mock_save, mock_navigate
    ):
        vpn = self._sample_vpn()
        mock_find_url.return_value = "http://10.0.0.1/vpn_openvpn_server.php?act=edit&id=0"
        mock_fill.return_value = False
        mock_select.return_value = False
        mock_multiselect.return_value = False
        mock_checkbox.return_value = False

        result = self.mod._configure_openvpn_server(vpn)
        self.assertFalse(result["changed"])
        mock_save.assert_not_called()
        mock_verify.assert_called_once_with(vpn)
        mock_firewall.assert_called_once_with(vpn)


if __name__ == '__main__':
    unittest.main()





