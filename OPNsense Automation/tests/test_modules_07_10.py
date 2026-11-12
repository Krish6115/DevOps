import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs import a_07_dnsResolver, a_08_dnsOverrides, a_09_dhcpServer, a_10_dhcpMappings
from test_config import VALID_CONFIG


def _write_config(text):
    handle=tempfile.NamedTemporaryFile('w', suffix='.ini', delete=False)
    handle.write(text)
    handle.close()
    return handle.name


class Modules0710Tests(unittest.TestCase):
    def tearDown(self):
        path=getattr(self,'_path',None)
        if path and os.path.exists(path): os.unlink(path)
    def _config(self):
        self._path=_write_config(VALID_CONFIG)
        return load_config(self._path)

    def test_module07_plans_unbound_changes(self):
        cfg=self._config()
        payload={'unbound': {'general': {'enabled':'1','active_interface': {'lan': {'selected':0}, 'wan': {'selected':0}, 'opt1': {'selected':0}}, 'outgoing_interface': {'lan': {'selected':0}, 'wan': {'selected':0}, 'opt1': {'selected':0}}, 'regdhcp':'0','regdhcpstatic':'0'}}}
        plan=a_07_dnsResolver.build_dns_resolver_plan(cfg,payload)
        self.assertEqual(plan['status'],'DRY_RUN_READY')
        self.assertTrue(any(c['field']=='regdhcp' for c in plan['changes']))
        self.assertIn('payload', plan)

    def test_module07_noop_when_unbound_matches(self):
        cfg=self._config()
        selected={'lan': {'selected':1}, 'wan': {'selected':0}, 'opt1': {'selected':0}}
        outgoing={'lan': {'selected':1}, 'wan': {'selected':1}, 'opt1': {'selected':1}}
        payload={'unbound': {'general': {'enabled':'1','active_interface': selected, 'outgoing_interface': outgoing, 'regdhcp':'1','regdhcpstatic':'1'}}}
        self.assertEqual(a_07_dnsResolver.build_dns_resolver_plan(cfg,payload)['status'],'NO_OP')

    def test_module08_uses_hostname_domain_identity(self):
        cfg=self._config()
        rows=[['1','host.example.com','192.168.1.10','desc']]
        current={'rows':[{'hostname':'host','domain':'example.com','server':'192.168.1.10','uuid':'u1'}]}
        plan=a_08_dnsOverrides.build_dns_overrides_plan(cfg,current,rows)
        self.assertEqual(plan['status'],'NO_OP')
        self.assertEqual(plan['diff'][0]['decision'],'NO_OP')

    def test_module08_detects_collision(self):
        cfg=self._config()
        rows=[['1','host.example.com','192.168.1.20','desc']]
        current={'rows':[{'hostname':'host','domain':'example.com','server':'192.168.1.10','uuid':'u1'}]}
        plan=a_08_dnsOverrides.build_dns_overrides_plan(cfg,current,rows)
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='host_override_collision' for c in plan['conflicts']))

    def test_module08_detects_duplicate_desired_identity(self):
        cfg=self._config()
        rows=[['1','host.example.com','192.168.1.10',''], ['2','host.example.com','192.168.1.11','']]
        plan=a_08_dnsOverrides.build_dns_overrides_plan(cfg,{'rows':[]},rows)
        self.assertTrue(any(c['type']=='duplicate_desired_override' for c in plan['conflicts']))


    def test_module07_missing_schema_blocks(self):
        cfg=self._config()
        plan=a_07_dnsResolver.build_dns_resolver_plan(cfg,{})
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='missing_unbound_general' for c in plan['conflicts']))

    def test_module07_missing_interface_option_blocks(self):
        cfg=self._config()
        payload={'unbound': {'general': {'enabled':'1','active_interface': {'lan': {'selected':0}}, 'outgoing_interface': {'lan': {'selected':0}}, 'regdhcp':'0','regdhcpstatic':'0'}}}
        plan=a_07_dnsResolver.build_dns_resolver_plan(cfg,payload)
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='missing_interface_option' for c in plan['conflicts']))

    def test_module08_invalid_fqdn_blocks(self):
        cfg=self._config()
        rows=[['1','singlelabel','192.168.1.10','desc']]
        plan=a_08_dnsOverrides.build_dns_overrides_plan(cfg,{'rows':[]},rows)
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='invalid_fqdn' for c in plan['conflicts']))

    def test_module08_invalid_target_ip_blocks(self):
        cfg=self._config()
        rows=[['1','host.example.com','not-an-ip','desc']]
        plan=a_08_dnsOverrides.build_dns_overrides_plan(cfg,{'rows':[]},rows)
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='invalid_override_ip' for c in plan['conflicts']))

    def test_module09_detects_kea_backend_and_missing_subnet_create_plan(self):
        cfg=self._config()
        kea={'dhcpv4': {'general': {'enabled':'0','interfaces': {'lan': {'selected':0}}, 'valid_lifetime':'4000'}}}
        template={'subnet4': {'subnet':'', 'pools':'', 'option_data':{}, 'option_data_autocollect':'1'}}
        plan=a_09_dhcpServer.build_dhcp_server_plan(cfg,kea,{'rows': [], 'total': 0},template)
        self.assertEqual(plan['backend'],'kea')
        self.assertEqual(plan['status'],'DRY_RUN_READY')
        self.assertTrue(any(c['type']=='missing_kea_subnet' for c in plan['warnings']))

    def test_module10_mac_identity_noop(self):
        cfg=self._config()
        rows=[['1','aa:bb:cc:dd:ee:ff','','192.168.1.10','host','desc']]
        reservations={'rows':[{'hw_address':'aa:bb:cc:dd:ee:ff','ip_address':'192.168.1.10','uuid':'u1'}]}
        plan=a_10_dhcpMappings.build_dhcp_mappings_plan(cfg,{'rows':[{'uuid':'subnet1'}]},reservations,rows)
        self.assertEqual(plan['status'],'NO_OP')

    def test_module10_mac_collision_blocks(self):
        cfg=self._config()
        rows=[['1','aa:bb:cc:dd:ee:ff','','192.168.1.20','host','desc']]
        reservations={'rows':[{'hw_address':'aa:bb:cc:dd:ee:ff','ip_address':'192.168.1.10','uuid':'u1'}]}
        plan=a_10_dhcpMappings.build_dhcp_mappings_plan(cfg,{'rows':[{'uuid':'subnet1'}]},reservations,rows)
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='reservation_mac_collision' for c in plan['conflicts']))

    def test_module10_missing_subnet_blocks(self):
        cfg=self._config()
        rows=[['1','aa:bb:cc:dd:ee:ff','','192.168.1.20','host','desc']]
        plan=a_10_dhcpMappings.build_dhcp_mappings_plan(cfg,{'rows':[]},{'rows':[]},rows)
        self.assertEqual(plan['status'],'BLOCKED_DEPENDENCY')
        self.assertTrue(any(c['type']=='missing_kea_subnet' for c in plan['conflicts']))

    def test_module10_outside_lan_subnet_blocks(self):
        cfg=self._config()
        rows=[['1','aa:bb:cc:dd:ee:ff','','10.0.0.20','host','desc']]
        plan=a_10_dhcpMappings.build_dhcp_mappings_plan(cfg,{'rows':[{'uuid':'subnet1'}]},{'rows':[]},rows)
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='mapping_outside_lan_subnet' for c in plan['conflicts']))


    def test_module10_invalid_mac_blocks(self):
        cfg=self._config()
        rows=[['1','bad-mac','','192.168.1.20','host','desc']]
        plan=a_10_dhcpMappings.build_dhcp_mappings_plan(cfg,{'rows':[{'uuid':'subnet1'}]},{'rows':[]},rows)
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='invalid_mac' for c in plan['conflicts']))

    def test_module10_invalid_ip_blocks(self):
        cfg=self._config()
        rows=[['1','aa:bb:cc:dd:ee:ff','','bad-ip','host','desc']]
        plan=a_10_dhcpMappings.build_dhcp_mappings_plan(cfg,{'rows':[{'uuid':'subnet1'}]},{'rows':[]},rows)
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='invalid_ip' for c in plan['conflicts']))

    def test_module10_duplicate_desired_ip_blocks(self):
        cfg=self._config()
        rows=[['1','aa:bb:cc:dd:ee:01','','192.168.1.20','host1',''], ['2','aa:bb:cc:dd:ee:02','','192.168.1.20','host2','']]
        plan=a_10_dhcpMappings.build_dhcp_mappings_plan(cfg,{'rows':[{'uuid':'subnet1'}]},{'rows':[]},rows)
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='duplicate_desired_ip' for c in plan['conflicts']))

    def test_module10_duplicate_desired_mac_blocks(self):
        cfg=self._config()
        rows=[['1','aa:bb:cc:dd:ee:01','','192.168.1.20','host1',''], ['2','aa:bb:cc:dd:ee:01','','192.168.1.21','host2','']]
        plan=a_10_dhcpMappings.build_dhcp_mappings_plan(cfg,{'rows':[{'uuid':'subnet1'}]},{'rows':[]},rows)
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='duplicate_desired_mac' for c in plan['conflicts']))

    def test_module10_inside_dynamic_pool_blocks(self):
        cfg=self._config()
        rows=[['1','aa:bb:cc:dd:ee:ff','','192.168.1.220','host','desc']]
        plan=a_10_dhcpMappings.build_dhcp_mappings_plan(cfg,{'rows':[{'uuid':'subnet1'}]},{'rows':[]},rows)
        self.assertEqual(plan['status'],'BLOCKED_SCHEMA_VERIFICATION')
        self.assertTrue(any(c['type']=='mapping_inside_dynamic_pool' for c in plan['conflicts']))

    def test_module07_sets_top_level_forwarding_when_schema_exposes_it(self):
        cfg=self._config()
        payload={'unbound': {'general': {'enabled':'1','active_interface': {'lan': {'selected':1}}, 'outgoing_interface': {'lan': {'selected':1}, 'wan': {'selected':1}, 'opt1': {'selected':1}}, 'regdhcp':'1', 'regdhcpstatic':'1'}, 'forwarding': {'enabled':'0'}}}
        plan=a_07_dnsResolver.build_dns_resolver_plan(cfg,payload)
        self.assertEqual(plan['status'],'DRY_RUN_READY')
        self.assertTrue(any(c['field']=='forwarding_enabled' for c in plan['changes']))
        self.assertEqual(plan['payload']['unbound']['forwarding']['enabled'],'1')

    def test_module09_blocks_when_dnsmasq_ipv4_dhcp_active_on_lan(self):
        cfg=self._config()
        kea={'dhcpv4': {'general': {'enabled':'0','interfaces': {'lan': {'selected':0}}, 'valid_lifetime':'4000'}}}
        template={'subnet4': {'subnet':'', 'pools':'', 'option_data':{}, 'option_data_autocollect':'1'}}
        dnsmasq={'dnsmasq': {'dhcp_ranges': {'r1': {'interface': {'lan': {'selected':1}}, 'start_addr':'192.168.1.41', 'end_addr':'192.168.1.245'}}}}
        plan=a_09_dhcpServer.build_dhcp_server_plan(cfg,kea,{'rows': [], 'total': 0},template,dnsmasq)
        self.assertTrue(any(c['type']=='active_dnsmasq_dhcp_on_interface' for c in plan['conflicts']))

    def test_module10_requires_matching_subnet_when_schema_provides_subnet(self):
        cfg=self._config()
        rows=[['1','aa:bb:cc:dd:ee:ff','','192.168.1.20','host','desc']]
        plan=a_10_dhcpMappings.build_dhcp_mappings_plan(cfg,{'rows':[{'uuid':'other','subnet':'10.0.0.0/24'}]},{'rows':[]},rows)
        self.assertEqual(plan['status'],'BLOCKED_DEPENDENCY')
        self.assertEqual(plan['conflict_summary']['missing_kea_subnet'],1)


if __name__ == '__main__':
    unittest.main()
