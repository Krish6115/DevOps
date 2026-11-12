"""Offline API contract tests; these do not prove live appliance compatibility."""

from __future__ import annotations

import io
import json
import socket
import unittest
from urllib.error import HTTPError, URLError
from unittest.mock import patch

from firewall_config.backends.opnsense import OPNsenseBackend
from firewall_config.opnsense_api import OPNsenseApiClient, OPNsenseApiError
from firewall_config.opnsense_live_verify import OPNsenseLiveVerifier


class FakeHttpResponse:
    def __init__(self, payload, status=200):
        self.payload = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return self.payload


class OPNsenseApiOfflineContractTests(unittest.TestCase):
    def setUp(self):
        self.client = OPNsenseApiClient("https://opnsense.test", "contract-key", "contract-secret")

    @patch("firewall_config.opnsense_api.urlopen")
    def test_authentication_header_and_json_contract(self, mocked):
        mocked.return_value = FakeHttpResponse({"status": "ok"})
        response = self.client.get("/api/core/system/status")
        request = mocked.call_args.args[0]
        self.assertTrue(request.get_header("Authorization").startswith("Basic "))
        self.assertNotIn("contract-secret", request.full_url)
        self.assertEqual("ok", response["status"])

    @patch("firewall_config.opnsense_api.urlopen", side_effect=URLError(socket.timeout()))
    def test_timeout_is_classified(self, _mocked):
        with self.assertRaises(OPNsenseApiError) as raised:
            self.client.get("/api/core/system/status")
        self.assertEqual("TCP_TIMEOUT", raised.exception.category)

    def test_http_authentication_authorization_and_endpoint_errors(self):
        for status, expected in ((401, "AUTHENTICATION"), (403, "AUTHORIZATION"), (404, "ENDPOINT_UNAVAILABLE")):
            error = HTTPError("https://opnsense.test/api/x/y/z", status, "error", {}, io.BytesIO(b"secret must not leak"))
            with self.subTest(status=status), patch("firewall_config.opnsense_api.urlopen", side_effect=error):
                with self.assertRaises(OPNsenseApiError) as raised:
                    self.client.get("/api/x/y/z")
                self.assertEqual(expected, raised.exception.category)
                self.assertNotIn("secret must not leak", str(raised.exception))

    @patch("firewall_config.opnsense_api.urlopen")
    def test_invalid_json_is_classified(self, mocked):
        mocked.return_value = FakeHttpResponse(b"<html>not json</html>")
        with self.assertRaises(OPNsenseApiError) as raised:
            self.client.get("/api/core/system/status")
        self.assertEqual("INVALID_RESPONSE", raised.exception.category)

    def test_path_validation_blocks_non_api_targets(self):
        with self.assertRaises(ValueError):
            self.client.get("/not-api")


class MutableObjectClient:
    def __init__(self, current=None, malformed_search=False, verification_override=None,
                 duplicate=False, missing_uuid=False, fail_set=False):
        self.current = current
        self.malformed_search = malformed_search
        self.verification_override = verification_override
        self.duplicate = duplicate
        self.missing_uuid = missing_uuid
        self.fail_set = fail_set
        self.posts = []

    def post(self, path, payload=None):
        self.posts.append((path, payload))
        if "search" in path:
            if self.malformed_search:
                return {"rows": "malformed"}
            rows = [] if self.current is None else [{"uuid": "u1", "name": self.current.get("name", "")}]
            if self.duplicate and rows:
                rows.append({"uuid": "u2", "name": self.current.get("name", "")})
            return {"rows": rows}
        if "add" in path:
            self.current = dict((payload or {}).get("alias", {}))
            return {} if self.missing_uuid else {"uuid": "u1"}
        if "set" in path:
            if self.fail_set:
                raise OPNsenseApiError("HTTP_ERROR", "apply failed", 500)
            self.current = dict((payload or {}).get("alias", {}))
            return {"result": "saved"}
        return {"result": "ok"}

    def get(self, path, query=None):
        return {"alias": dict(self.verification_override if self.verification_override is not None else self.current or {})}


class OPNsenseIdempotencyOfflineContractTests(unittest.TestCase):
    desired = {"enabled": "1", "name": "AUTOMATION_TEST", "type": "host", "content": "192.0.2.1", "description": "contract"}

    def _upsert(self, client):
        backend = OPNsenseBackend(dry_run=False, allow_partial=True)
        backend.client = client
        return backend._upsert(
            "/api/firewall/alias/search_item", "/api/firewall/alias/add_item",
            "/api/firewall/alias/get_item", "/api/firewall/alias/set_item",
            "alias", "name", "AUTOMATION_TEST", self.desired,
        )

    def test_first_run_creates_second_run_is_unchanged(self):
        client = MutableObjectClient()
        self.assertTrue(self._upsert(client))
        post_count = len(client.posts)
        self.assertFalse(self._upsert(client))
        self.assertEqual(post_count + 1, len(client.posts))  # second run performs search only

    def test_changed_configuration_updates(self):
        current = dict(self.desired, content="192.0.2.2")
        client = MutableObjectClient(current)
        self.assertTrue(self._upsert(client))
        self.assertTrue(any("set_item" in path for path, _ in client.posts))

    def test_read_after_write_failure_is_not_success(self):
        client = MutableObjectClient(verification_override={"name": "AUTOMATION_TEST"})
        with self.assertRaises(OPNsenseApiError):
            self._upsert(client)

    def test_malformed_search_does_not_claim_success(self):
        client = MutableObjectClient(malformed_search=True)
        with self.assertRaises(OPNsenseApiError):
            self._upsert(client)

    def test_duplicate_semantic_keys_are_rejected(self):
        client = MutableObjectClient(dict(self.desired), duplicate=True)
        with self.assertRaises(OPNsenseApiError) as raised:
            self._upsert(client)
        self.assertEqual("CONFLICT", raised.exception.category)

    def test_create_without_uuid_is_rejected(self):
        client = MutableObjectClient(missing_uuid=True)
        with self.assertRaises(OPNsenseApiError):
            self._upsert(client)

    def test_update_api_failure_is_propagated(self):
        client = MutableObjectClient(dict(self.desired, content="192.0.2.2"), fail_set=True)
        with self.assertRaises(OPNsenseApiError) as raised:
            self._upsert(client)
        self.assertEqual("HTTP_ERROR", raised.exception.category)


class LiveVerifierContractClient:
    base_url = "https://opnsense.test"

    def __init__(self):
        self.alias = None
        self.rule = None

    def get(self, path, query=None):
        static = {
            "/api/core/system/status": {"product_name": "OPNsense", "product_version": "25.7"},
            "/api/core/firmware/info": {"packages": []},
            "/api/interfaces/overview/interfaces_info/true": {"interfaces": {"lan": {"description": "LAN"}}},
            "/api/routes/gateway/status": {"items": []},
            "/api/diagnostics/interface/get_routes": {"routes": []},
            "/api/core/menu/tree": {"items": []},
            "/api/kea/service/status": {"status": "running"},
            "/api/trafficshaper/settings/get": {"shaper": {}},
            "/api/captiveportal/settings/get": {"zone": {}},
            "/api/ids/settings/get": {"ids": {}},
            "/api/unbound/overview/is_block_list_enabled": {"enabled": False},
        }
        if path in static:
            return static[path]
        if "/api/firewall/alias/get_item/" in path:
            return {"alias": dict(self.alias or {})}
        if "/api/firewall/filter/get_rule/" in path:
            return {"rule": dict(self.rule or {})}
        raise OPNsenseApiError("ENDPOINT_UNAVAILABLE", "not available", 404)

    def post(self, path, payload=None):
        payload = payload or {}
        if path == "/api/core/service/search":
            return {"rows": []}
        if path == "/api/firewall/alias/search_item":
            return {"rows": [] if self.alias is None else [{"uuid": "a1", "name": self.alias["name"]}]}
        if path == "/api/firewall/filter/search_rule":
            return {"rows": [] if self.rule is None else [{"uuid": "r1", "description": self.rule["description"]}]}
        if path == "/api/firewall/alias/add_item":
            self.alias = dict(payload["alias"])
            return {"uuid": "a1"}
        if path.startswith("/api/firewall/alias/set_item/"):
            self.alias = dict(payload["alias"])
            return {"result": "saved"}
        if path == "/api/firewall/filter/add_rule":
            self.rule = dict(payload["rule"])
            return {"uuid": "r1"}
        if path.startswith("/api/firewall/filter/set_rule/"):
            self.rule = dict(payload["rule"])
            return {"result": "saved"}
        if path.startswith("/api/firewall/alias/del_item/"):
            self.alias = None
            return {"result": "deleted"}
        if path.startswith("/api/firewall/filter/del_rule/"):
            self.rule = None
            return {"result": "deleted"}
        if path in {"/api/firewall/alias/reconfigure", "/api/firewall/filter/apply"}:
            return {"result": "ok"}
        raise OPNsenseApiError("ENDPOINT_UNAVAILABLE", "not available", 404)


class OPNsenseLiveVerifierOfflineContractTests(unittest.TestCase):
    def test_write_gate_prevents_test_objects_by_default(self):
        client = LiveVerifierContractClient()
        result = OPNsenseLiveVerifier(client).verify(False)
        self.assertFalse(result.success)
        self.assertIsNone(client.alias)
        self.assertIsNone(client.rule)

    def test_controlled_test_objects_are_created_updated_and_cleaned(self):
        client = LiveVerifierContractClient()
        result = OPNsenseLiveVerifier(client).verify(True)
        self.assertTrue(result.success, result.errors + result.cleanup_errors)
        self.assertIsNone(client.alias)
        self.assertIsNone(client.rule)
        self.assertTrue(any("Cleanup verified" in step for step in result.steps))
