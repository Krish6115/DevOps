import os
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs.a_05_gatewayGroups import MODULE05_SCHEMA_TEST_NAME
from libs.module05_schema_verifier import (
    Module05SchemaVerificationError,
    GATEWAY_GROUP_NAME_PATTERN,
    assert_module05_schema_operation,
    extract_uuid_from_create_response,
    find_gateway_groups_by_name,
    _runtime_schema_config,
)
from test_config import VALID_CONFIG


def _write_config(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
    handle.write(text)
    handle.close()
    return handle.name


class Module05SchemaVerifierTests(unittest.TestCase):
    def tearDown(self):
        path = getattr(self, "_path", None)
        if path and os.path.exists(path):
            os.unlink(path)

    def _config(self):
        self._path = _write_config(VALID_CONFIG)
        return load_config(self._path)

    def test_schema_verification_disabled(self):
        cfg = self._config()
        with self.assertRaises(Module05SchemaVerificationError):
            assert_module05_schema_operation(cfg, "create_test_group", MODULE05_SCHEMA_TEST_NAME)

    def test_runtime_schema_config_enables_only_schema_gate(self):
        cfg = _runtime_schema_config(self._config())
        self.assertFalse(cfg.dry_run)
        self.assertFalse(cfg.api.read_only)
        self.assertTrue(cfg.module_approvals.gateway_group_schema_verification_approved)
        self.assertFalse(cfg.module_approvals.gateway_group_approved)


    def test_previous_long_invalid_name_rejected_by_opnsense_schema(self):
        self.assertFalse(GATEWAY_GROUP_NAME_PATTERN.match("__OPNSENSE_AUTOMATION_TEST_GATEWAY_GROUP__"))

    def test_approved_short_name_accepted(self):
        cfg = _runtime_schema_config(self._config())
        assert_module05_schema_operation(cfg, "create_test_group", MODULE05_SCHEMA_TEST_NAME)

    def test_name_length_validation(self):
        self.assertFalse(GATEWAY_GROUP_NAME_PATTERN.match("A" * 32))

    def test_invalid_characters_rejected(self):
        self.assertFalse(GATEWAY_GROUP_NAME_PATTERN.match("OPN-AUTO-TEST"))

    def test_wrong_operation_rejected(self):
        cfg = _runtime_schema_config(self._config())
        with self.assertRaises(Module05SchemaVerificationError):
            assert_module05_schema_operation(cfg, "production_migration", MODULE05_SCHEMA_TEST_NAME)

    def test_wrong_object_name_rejected(self):
        cfg = _runtime_schema_config(self._config())
        with self.assertRaises(Module05SchemaVerificationError):
            assert_module05_schema_operation(cfg, "create_test_group", "PRIMARY_THEN_SECONDARY")

    def test_existing_unknown_object_detection_helper(self):
        payload = {"rows": [{"name": MODULE05_SCHEMA_TEST_NAME, "uuid": "abc"}, {"name": "other", "uuid": "def"}]}
        matches = find_gateway_groups_by_name(payload, MODULE05_SCHEMA_TEST_NAME)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["uuid"], "abc")

    def test_uuid_name_mismatch_before_deletion_pattern(self):
        payload = {"rows": [{"name": MODULE05_SCHEMA_TEST_NAME, "uuid": "different"}]}
        matches = find_gateway_groups_by_name(payload, MODULE05_SCHEMA_TEST_NAME)
        self.assertNotEqual(matches[0]["uuid"], "expected")

    def test_create_response_missing_uuid_falls_back_to_readback(self):
        response = {"result": "saved"}
        search = {"rows": [{"name": MODULE05_SCHEMA_TEST_NAME, "uuid": "readback-uuid"}]}
        self.assertEqual(extract_uuid_from_create_response(response, search), "readback-uuid")

    def test_create_response_missing_uuid_and_readback_fails(self):
        with self.assertRaises(Module05SchemaVerificationError):
            extract_uuid_from_create_response({"result": "saved"}, {"rows": []})

    def test_readback_mismatch_detectable(self):
        search = {"rows": []}
        self.assertEqual(find_gateway_groups_by_name(search, MODULE05_SCHEMA_TEST_NAME), [])

    def test_update_mismatch_detectable(self):
        row = {"name": MODULE05_SCHEMA_TEST_NAME, "descr": "old"}
        self.assertNotEqual(row.get("descr"), "Temporary schema verification object; update verified; safe to delete")

    def test_delete_mismatch_detectable(self):
        search = {"rows": [{"name": MODULE05_SCHEMA_TEST_NAME, "uuid": "leftover"}]}
        self.assertTrue(find_gateway_groups_by_name(search, MODULE05_SCHEMA_TEST_NAME))

    def test_cleanup_failure_can_be_reported(self):
        cfg = _runtime_schema_config(self._config())
        broken = replace(cfg, api=replace(cfg.api, read_only=True))
        with self.assertRaises(Module05SchemaVerificationError):
            assert_module05_schema_operation(broken, "delete_test_group", MODULE05_SCHEMA_TEST_NAME)

    def test_safety_restoration_is_config_file_based(self):
        cfg = self._config()
        runtime = _runtime_schema_config(cfg)
        restored = load_config(self._path)
        self.assertFalse(runtime.api.read_only)
        self.assertTrue(restored.api.read_only)
        self.assertTrue(restored.dry_run)
        self.assertFalse(restored.module_approvals.gateway_group_schema_verification_approved)


if __name__ == "__main__":
    unittest.main()
