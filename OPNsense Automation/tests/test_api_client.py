import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_functions import ApiError, OPNsenseApiClient, ReadOnlyModeError, recursive_contains_package, redact


class ApiClientTests(unittest.TestCase):
    def test_transport_receives_method_path_payload(self):
        calls = []
        def transport(method, path, payload):
            calls.append((method, path, payload))
            return {"ok": True}
        client = OPNsenseApiClient("https://fw", "key", "secret", transport=transport, read_only=False)
        self.assertEqual(client.post("/api/test", {"a": 1}), {"ok": True})
        self.assertEqual(calls, [("POST", "/api/test", {"a": 1})])

    def test_package_detection_from_nested_payload(self):
        payload = {"rows": [{"name": "os-test", "installed": True}]}
        self.assertTrue(recursive_contains_package(payload, "os-test"))

    def test_redact_masks_secret_keys(self):
        clean = redact({"api_key": "abc", "nested": {"password": "pw", "safe": "ok"}})
        self.assertEqual(clean["api_key"], "<redacted>")
        self.assertEqual(clean["nested"]["password"], "<redacted>")
        self.assertEqual(clean["nested"]["safe"], "ok")

    def test_read_only_blocks_write_methods(self):
        client = OPNsenseApiClient("https://fw", "key", "secret", transport=lambda method, path, payload: {"ok": True}, read_only=True)
        with self.assertRaises(ReadOnlyModeError):
            client.post("/api/test", {"a": 1})

    def test_method_is_normalized_before_read_only_check(self):
        calls = []
        def transport(method, path, payload):
            calls.append((method, path, payload))
            return {"ok": True}
        client = OPNsenseApiClient("https://fw", "key", "secret", transport=transport, read_only=True)
        self.assertEqual(client.request("get", "api/test"), {"ok": True})
        self.assertEqual(calls, [("GET", "/api/test", {})])

if __name__ == "__main__":
    unittest.main()


