from __future__ import annotations

import os
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from firewall_config import load_configuration, validate_configuration
from firewall_config.backends.opnsense import OPNsenseBackend
from firewall_config.coverage import LIVE_UNVERIFIED, build_coverage
from firewall_config.opnsense_api import OPNsenseApiClient, OPNsenseApiError
from firewall_config.opnsense_inspector import OPNsenseInspector
from firewall_config.platform_settings import load_opnsense_settings


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ProjectConfigurationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.configuration = load_configuration(PROJECT_ROOT / "config.ini", PROJECT_ROOT / "pf.xls")

    def test_active_legacy_row_counts_are_preserved(self):
        self.assertEqual(71, len(self.configuration.dhcp_reservations))
        self.assertEqual(16, len(self.configuration.aliases))
        self.assertEqual(9, len(self.configuration.nat_rules))
        self.assertEqual(10, len(self.configuration.firewall_rules))
        self.assertEqual(1, len(self.configuration.groups))

    def test_legacy_destination_typo_is_supported(self):
        self.assertTrue(any(rule.destination_endpoint.ports == "53" for rule in self.configuration.firewall_rules))

    def test_gateway_groups_are_valid_policy_routes(self):
        report = validate_configuration(self.configuration)
        self.assertFalse(any("unknown gateway" in issue.reason.lower() for issue in report.errors))

    def test_deployed_sources_have_no_blocking_validation_errors(self):
        report = validate_configuration(self.configuration)
        self.assertEqual([], report.errors)

    def test_dry_run_requires_no_opnsense_credentials(self):
        backend = OPNsenseBackend(dry_run=True)
        result = backend.execute(self.configuration)
        self.assertTrue(result.success)
        self.assertTrue(result.dry_run)
        self.assertGreater(len(result.operations), 0)

    def test_dry_run_does_not_overstate_unimplemented_apply_features(self):
        result = OPNsenseBackend(dry_run=True).execute(self.configuration)
        implemented = {"aliases", "firewall_rules"}
        overstated = [
            operation for operation in result.operations
            if operation.feature not in implemented and operation.support == "SUPPORTED"
        ]
        self.assertEqual([], overstated)

    def test_safe_dict_redacts_user_passwords(self):
        safe = self.configuration.safe_dict()
        self.assertNotEqual(self.configuration.users[0].password, safe["users"][0]["password"])
        self.assertEqual("<redacted>", safe["dynamic_dns"][0]["credential"])
        self.assertEqual("<redacted>", safe["captive_portal_zones"][0]["shared_secret"])

    def test_dry_run_plan_does_not_contain_runtime_secrets(self):
        operations = OPNsenseBackend(dry_run=True).build_plan(self.configuration)
        serialized = json.dumps([item.safe_dict() for item in operations])
        self.assertNotIn(self.configuration.dynamic_dns[0].credential, serialized)
        self.assertNotIn(self.configuration.captive_portal_zones[0].shared_secret, serialized)

    def test_all_current_config_categories_have_normalized_models(self):
        self.assertEqual(1, len(self.configuration.dynamic_dns))
        self.assertEqual(1, len(self.configuration.dns_blocklists))
        self.assertEqual(1, len(self.configuration.power_restore))
        self.assertEqual(1, len(self.configuration.captive_portal_zones))

    def test_invalid_dynamic_dns_fails_before_backend(self):
        configuration = copy.deepcopy(self.configuration)
        configuration.dynamic_dns[0].credential = ""
        report = validate_configuration(configuration)
        self.assertTrue(any("Dynamic DNS credential" in issue.reason for issue in report.errors))

    def test_opnsense_plan_is_deterministic_and_explicit(self):
        backend = OPNsenseBackend(dry_run=True)
        first = [item.safe_dict() for item in backend.build_plan(self.configuration)]
        second = [item.safe_dict() for item in backend.build_plan(self.configuration)]
        self.assertEqual(first, second)
        self.assertTrue(all(item["deployment_status"] in {"needs_live_verification", "blocked", "unsupported"} for item in first))

    def test_coverage_report_includes_every_declared_source(self):
        entries = build_coverage(self.configuration)
        self.assertGreaterEqual(len(entries), 24)
        self.assertTrue(all(item.live_verification_status == LIVE_UNVERIFIED for item in entries))


class SecurityTests(unittest.TestCase):
    def test_api_requires_https(self):
        with self.assertRaises(ValueError):
            OPNsenseApiClient("http://firewall", "key", "secret")

    def test_environment_secret_references(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.ini"
            config_path.write_text(
                "[opnsense]\nurl=env:OPNSENSE_URL\napi_key=env:OPNSENSE_API_KEY\n"
                "api_secret=env:OPNSENSE_API_SECRET\nverify_ssl=true\ntimeout=30\n",
                encoding="utf-8",
            )
            values = {
                "OPNSENSE_URL": "https://opnsense.test",
                "OPNSENSE_API_KEY": "test-key",
                "OPNSENSE_API_SECRET": "test-secret",
            }
            with patch.dict(os.environ, values, clear=False):
                settings = load_opnsense_settings(str(config_path))
            self.assertEqual("https://opnsense.test", settings.url)
            self.assertEqual("test-key", settings.api_key)
            self.assertTrue(settings.verify_ssl)

    def test_invalid_tls_boolean_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.ini"
            config_path.write_text(
                "[opnsense]\nurl=https://opnsense.test\napi_key=x\napi_secret=y\nverify_ssl=maybe\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_opnsense_settings(str(config_path))


class FakeApiClient:
    def __init__(self, current=None):
        self.current = current
        self.posts = []

    def post(self, path, payload=None):
        self.posts.append((path, payload))
        if "search" in path:
            return {"rows": [] if self.current is None else [{"uuid": "u1", "name": self.current.get("name", "")}]}
        if "add" in path:
            self.current = dict((payload or {}).get("alias", {}))
            return {"uuid": "u1"}
        if "set" in path:
            self.current = dict((payload or {}).get("alias", {}))
            return {"result": "saved"}
        return {"result": "ok"}

    def get(self, path, query=None):
        return {"alias": dict(self.current or {})}


class BackendIdempotencyTests(unittest.TestCase):
    def test_upsert_leaves_matching_alias_unchanged(self):
        desired = {"enabled": "1", "name": "TEST", "type": "host", "content": "192.0.2.1", "description": "test"}
        backend = OPNsenseBackend(dry_run=False, allow_partial=True)
        backend.client = FakeApiClient(desired)
        changed = backend._upsert(
            "/api/firewall/alias/search_item", "/api/firewall/alias/add_item",
            "/api/firewall/alias/get_item", "/api/firewall/alias/set_item",
            "alias", "name", "TEST", desired,
        )
        self.assertFalse(changed)
        self.assertFalse(any("set_item" in path for path, _ in backend.client.posts))

    def test_upsert_creates_and_verifies_missing_alias(self):
        desired = {"enabled": "1", "name": "TEST", "type": "host", "content": "192.0.2.1", "description": "test"}
        backend = OPNsenseBackend(dry_run=False, allow_partial=True)
        backend.client = FakeApiClient()
        changed = backend._upsert(
            "/api/firewall/alias/search_item", "/api/firewall/alias/add_item",
            "/api/firewall/alias/get_item", "/api/firewall/alias/set_item",
            "alias", "name", "TEST", desired,
        )
        self.assertTrue(changed)

    def test_full_opnsense_apply_aborts_before_partial_configuration(self):
        configuration = load_configuration(PROJECT_ROOT / "config.ini", PROJECT_ROOT / "pf.xls")
        result = OPNsenseBackend(dry_run=False, allow_partial=False).execute(configuration)
        self.assertFalse(result.success)
        self.assertIn("aborted before changes", result.messages[0])


class FakeInspectionClient:
    base_url = "https://opnsense.test"

    def get(self, path, query=None):
        responses = {
            "/api/core/system/status": {"product_name": "OPNsense", "product_version": "25.7"},
            "/api/core/firmware/info": {"packages": [{"name": "os-haproxy"}, {"name": "base"}]},
            "/api/interfaces/overview/interfaces_info/true": {"interfaces": {"lan": {"description": "LAN"}}},
            "/api/routes/gateway/status": {"items": [{"name": "WAN_GW", "status": "online"}]},
            "/api/core/menu/tree": {"items": [{"module": "firewall"}, {"module": "kea"}]},
            "/api/kea/service/status": {"status": "running"},
            "/api/diagnostics/interface/get_routes": {"rows": [{"network": "default"}]},
            "/api/trafficshaper/settings/get": {"shaper": {}},
            "/api/captiveportal/settings/get": {"zone": {}},
            "/api/ids/settings/get": {"ids": {}},
            "/api/unbound/overview/is_block_list_enabled": {"enabled": False},
        }
        if path in responses:
            return responses[path]
        raise OPNsenseApiError("ENDPOINT_UNAVAILABLE", "not available", 404)

    def post(self, path, payload=None):
        if path == "/api/core/service/search":
            return {"rows": [{"name": "configd", "running": 1}]}
        raise OPNsenseApiError("ENDPOINT_UNAVAILABLE", "not available", 404)


class OPNsenseInspectionTests(unittest.TestCase):
    def test_read_only_inventory_extracts_live_capabilities(self):
        inventory = OPNsenseInspector(FakeInspectionClient()).inspect()
        self.assertTrue(inventory.connectivity)
        self.assertTrue(inventory.authentication)
        self.assertEqual("25.7", inventory.version)
        self.assertEqual(["os-haproxy"], inventory.plugins)
        self.assertEqual("kea", inventory.dhcp_backend)
        self.assertEqual("LAN", inventory.interfaces[0]["description"])
        self.assertEqual("DETECTED", inventory.capabilities["haproxy"])
        self.assertEqual("NOT_DETECTED", inventory.capabilities["freeradius"])


@unittest.skipUnless(
    all(os.environ.get(name) for name in ("OPNSENSE_URL", "OPNSENSE_API_KEY", "OPNSENSE_API_SECRET")),
    "Live OPNsense API credentials are not configured",
)
class LiveOPNsenseReadOnlyTests(unittest.TestCase):
    def test_system_status(self):
        settings = load_opnsense_settings(str(PROJECT_ROOT / "config.ini"))
        client = OPNsenseApiClient(settings.url, settings.api_key, settings.api_secret, settings.timeout, settings.verify_ssl)
        response = client.probe()
        self.assertIsInstance(response, dict)
        self.assertTrue(response)
