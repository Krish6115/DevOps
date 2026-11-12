import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import OPNsenseApiClient, ReadOnlyModeError
from libs import a_11_freeRadius, a_12_freeRadiusMAC, a_13_freeRadiusUsers
from test_config import VALID_CONFIG


def _write_config(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
    handle.write(text)
    handle.close()
    return handle.name


class Modules1113Tests(unittest.TestCase):
    def tearDown(self):
        path = getattr(self, "_path", None)
        if path and os.path.exists(path):
            os.unlink(path)

    def _config(self):
        extra = """
[freeradius]
enabled = true
client_name = captive_portal
client_ip = 192.168.1.1
shared_secret = testSecret123
auth_port = 1812
acct_port = 1813
enable_service = true
log_authbadpass = true
log_authgoodpass = true
vlanassign = false
password_encryption = Cleartext-Password
mac_password_source = mac
"""
        self._path = _write_config(VALID_CONFIG + extra)
        return load_config(self._path)

    def test_module11_noop_when_general_and_client_match(self):
        cfg = self._config()
        general = {"general": {"enabled": "1", "log_authbadpass": "1", "log_authgoodpass": "1", "vlanassign": "0"}}
        clients = {"rows": [{"uuid": "c1", "name": "captive_portal", "ip": "192.168.1.1"}]}
        plan = a_11_freeRadius.build_freeradius_base_plan(cfg, general, clients)
        self.assertEqual(plan["status"], "NO_OP")

    def test_module11_plans_missing_client_create(self):
        cfg = self._config()
        general = {"general": {"enabled": "1", "log_authbadpass": "1", "log_authgoodpass": "1", "vlanassign": "0"}}
        plan = a_11_freeRadius.build_freeradius_base_plan(cfg, general, {"rows": []})
        self.assertEqual(plan["status"], "DRY_RUN_READY")
        self.assertEqual(plan["client_action"], "CREATE")

    def test_module11_plans_general_update(self):
        cfg = self._config()
        general = {"general": {"enabled": "0", "log_authbadpass": "0", "log_authgoodpass": "0", "vlanassign": "0"}}
        clients = {"rows": [{"uuid": "c1", "name": "captive_portal", "ip": "192.168.1.1"}]}
        plan = a_11_freeRadius.build_freeradius_base_plan(cfg, general, clients)
        self.assertEqual(plan["status"], "DRY_RUN_READY")
        self.assertTrue(any(item["scope"] == "general" for item in plan["changes"]))

    def test_module11_missing_schema_blocks(self):
        cfg = self._config()
        plan = a_11_freeRadius.build_freeradius_base_plan(cfg, {}, {"rows": []})
        self.assertEqual(plan["status"], "BLOCKED_SCHEMA_VERIFICATION")

    def test_module12_mac_noop_by_username_identity(self):
        cfg = self._config()
        rows = [["1", "aa-bb-cc-dd-ee-ff", "device", "", "", "", "", "", ""]]
        current = {"rows": [{"uuid": "u1", "username": "aa-bb-cc-dd-ee-ff", "description": "device"}]}
        plan = a_12_freeRadiusMAC.build_freeradius_mac_plan(cfg, current, rows)
        self.assertEqual(plan["status"], "NO_OP")

    def test_module12_missing_mac_plans_create(self):
        cfg = self._config()
        rows = [["1", "aa-bb-cc-dd-ee-ff", "device", "", "", "", "", "", ""]]
        plan = a_12_freeRadiusMAC.build_freeradius_mac_plan(cfg, {"rows": []}, rows)
        self.assertEqual(plan["status"], "DRY_RUN_READY")
        self.assertEqual(plan["diff"][0]["decision"], "CREATE")

    def test_module12_invalid_mac_blocks(self):
        cfg = self._config()
        rows = [["1", "not-a-mac", "device", "", "", "", "", "", ""]]
        plan = a_12_freeRadiusMAC.build_freeradius_mac_plan(cfg, {"rows": []}, rows)
        self.assertEqual(plan["status"], "BLOCKED_SCHEMA_VERIFICATION")
        self.assertTrue(any(item["type"] == "invalid_mac" for item in plan["conflicts"]))

    def test_module13_user_noop_by_username_identity(self):
        cfg = self._config()
        rows = [["1", "alice", "secret123", "", "Alice", "", "", "", "", "", ""]]
        current = {"rows": [{"uuid": "u1", "username": "alice", "description": "Alice"}]}
        plan = a_13_freeRadiusUsers.build_freeradius_users_plan(cfg, current, rows)
        self.assertEqual(plan["status"], "NO_OP")

    def test_module13_missing_user_plans_create(self):
        cfg = self._config()
        rows = [["1", "alice", "secret123", "", "Alice", "", "", "", "", "", ""]]
        plan = a_13_freeRadiusUsers.build_freeradius_users_plan(cfg, {"rows": []}, rows)
        self.assertEqual(plan["status"], "DRY_RUN_READY")
        self.assertEqual(plan["diff"][0]["decision"], "CREATE")

    def test_module13_duplicate_user_blocks(self):
        cfg = self._config()
        rows = [["1", "alice", "secret123", "", "Alice", "", "", "", "", "", ""], ["2", "alice", "secret456", "", "Alice", "", "", "", "", "", ""]]
        plan = a_13_freeRadiusUsers.build_freeradius_users_plan(cfg, {"rows": []}, rows)
        self.assertEqual(plan["status"], "BLOCKED_SCHEMA_VERIFICATION")
        self.assertTrue(any(item["type"] == "duplicate_desired_radius_user" for item in plan["conflicts"]))

    def test_module11_controlled_writer_creates_client_and_verifies(self):
        cfg = self._config()
        state = {
            "general": {"general": {"enabled": "0", "log_authbadpass": "0", "log_authgoodpass": "0", "vlanassign": "0"}},
            "clients": {"rows": []},
        }
        def transport(method, path, payload):
            if path == "/api/freeradius/general/get":
                return state["general"]
            if path == "/api/freeradius/client/search_client":
                return state["clients"]
            if path == "/api/freeradius/general/set":
                state["general"] = payload
                return {"result": "saved"}
            if path == "/api/freeradius/client/add_client":
                row = dict(payload["client"])
                row["uuid"] = "c1"
                state["clients"] = {"rows": [row]}
                return {"uuid": "c1"}
            if path == "/api/freeradius/service/reconfigure":
                return {"status": "ok"}
            return {}
        api = OPNsenseApiClient("https://example.invalid", "k", "s", read_only=False, transport=transport)
        plan = a_11_freeRadius.build_freeradius_base_plan(cfg, state["general"], state["clients"])
        result = a_11_freeRadius._apply_freeradius_base(cfg, api, plan, __import__("logging").getLogger("test"))
        self.assertTrue(result["changed"])
        self.assertEqual(result["after_plan"]["status"], "NO_OP")

    def test_module12_controlled_writer_creates_mac_and_verifies(self):
        cfg = self._config()
        state = {"users": {"rows": []}}
        def transport(method, path, payload):
            if path.startswith("/api/freeradius/user/search_user"):
                return state["users"]
            if path == "/api/freeradius/user/add_user":
                row = dict(payload["user"])
                row["uuid"] = "u1"
                state["users"] = {"rows": [row]}
                return {"uuid": "u1"}
            if path == "/api/freeradius/service/reconfigure":
                return {"status": "ok"}
            return {}
        api = OPNsenseApiClient("https://example.invalid", "k", "s", read_only=False, transport=transport)
        plan = a_12_freeRadiusMAC.build_freeradius_mac_plan(cfg, state["users"], [["1", "aa-bb-cc-dd-ee-ff", "device", "", "", "", "", "", ""]])
        result = a_12_freeRadiusMAC._apply_user_creates(cfg, api, plan, __import__("logging").getLogger("test"))
        self.assertTrue(result["changed"])
        self.assertEqual(result["after_plan"]["status"], "NO_OP")

    def test_module13_controlled_writer_creates_user_and_verifies(self):
        cfg = self._config()
        state = {"users": {"rows": []}}
        def transport(method, path, payload):
            if path.startswith("/api/freeradius/user/search_user"):
                return state["users"]
            if path == "/api/freeradius/user/add_user":
                row = dict(payload["user"])
                row["uuid"] = "u1"
                state["users"] = {"rows": [row]}
                return {"uuid": "u1"}
            if path == "/api/freeradius/service/reconfigure":
                return {"status": "ok"}
            return {}

        api = OPNsenseApiClient("https://example.invalid", "k", "s", read_only=False, transport=transport)
        plan = a_13_freeRadiusUsers.build_freeradius_users_plan(cfg, state["users"], [["1", "alice", "secret123", "", "Alice", "", "", "", "", "", ""]])
        result = a_13_freeRadiusUsers._apply_user_creates(cfg, api, plan, __import__("logging").getLogger("test"))
        self.assertTrue(result["changed"])
        self.assertEqual(result["after_plan"]["status"], "NO_OP")

    def test_read_only_blocks_freeradius_post(self):
        api = OPNsenseApiClient("https://example.invalid", "k", "s", read_only=True, transport=lambda m, p, pl: {})
        with self.assertRaises(ReadOnlyModeError):
            api.post("/api/freeradius/user/add_user", {"user": {"username": "alice"}})


if __name__ == "__main__":
    unittest.main()
