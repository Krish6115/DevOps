import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs.module05_production_writer import (
    APPROVED_GROUPS,
    Module05ProductionWriteError,
    _replace_ini_values_preserving_layout,
    _verify_live_groups,
    _verify_no_target_groups,
    _verify_plan_is_exact_create,
)
from libs import a_05_gatewayGroups
from test_config import VALID_CONFIG


def _write_config(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
    handle.write(text)
    handle.close()
    return handle.name


def _gateways(*rows):
    return {"rows": list(rows)}


def _gateway(name, interface="wan", protocol="inet", dynamic=True):
    return {"name": name, "uuid": name, "interface": interface, "ipprotocol": protocol, "dynamic": dynamic, "gateway": "192.168.0.1", "status": "Online"}


def _group(name, uuid, item, item2):
    return {"name": name, "uuid": uuid, "trigger": "down", "poolopts": "", "item": item, "item2": item2, "item3": "", "item4": "", "item5": "", "gateways": {"1": [{"name": item}], "2": [{"name": item2}]}}


class Module05ProductionWriterTests(unittest.TestCase):
    def tearDown(self):
        path = getattr(self, "_path", None)
        if path and os.path.exists(path):
            os.unlink(path)

    def _config(self):
        text = VALID_CONFIG + "\n[gateway_groups]\nnames = 100MTATA_Th_40MAIRTEL,40MAIRTEL_Th_100MTATA\nseqs = 12,21\n"
        self._path = _write_config(text)
        return load_config(self._path)

    def _plan(self):
        cfg = self._config()
        gateways = _gateways(_gateway("WAN_DHCP", "wan"), _gateway("OPT1_DHCP", "opt1"))
        return a_05_gatewayGroups.build_gateway_group_plan(cfg, gateways, gateway_group_payload={"rows": []})

    def test_approved_group_set_is_exact(self):
        self.assertEqual(APPROVED_GROUPS, {"100MTATA_Th_40MAIRTEL", "40MAIRTEL_Th_100MTATA"})

    def test_exact_create_plan_allowed_for_verifier(self):
        _verify_plan_is_exact_create(self._plan())

    def test_existing_target_group_blocks(self):
        plan = self._plan()
        plan["current_groups"] = [{"name": "100MTATA_Th_40MAIRTEL", "uuid": "existing"}]
        with self.assertRaises(Module05ProductionWriteError):
            _verify_no_target_groups(plan)

    def test_update_plan_rejected_for_this_phase(self):
        plan = self._plan()
        plan["diff"][0]["decision"] = "UPDATE"
        with self.assertRaises(Module05ProductionWriteError):
            _verify_plan_is_exact_create(plan)

    def test_unapproved_group_rejected(self):
        plan = self._plan()
        plan["desired_groups"][0]["name"] = "OTHER"
        with self.assertRaises(Module05ProductionWriteError):
            _verify_plan_is_exact_create(plan)

    def test_live_verification_requires_expected_group(self):
        plan = self._plan()
        with self.assertRaises(Module05ProductionWriteError):
            _verify_live_groups(plan, {"gateway_groups": {"rows": []}}, {})

    def test_live_verification_detects_uuid_mismatch(self):
        plan = self._plan()
        after = {"gateway_groups": {"rows": [_group("100MTATA_Th_40MAIRTEL", "wrong", "WAN_DHCP", "OPT1_DHCP"), _group("40MAIRTEL_Th_100MTATA", "u2", "OPT1_DHCP", "WAN_DHCP")]}}
        with self.assertRaises(Module05ProductionWriteError):
            _verify_live_groups(plan, after, {"100MTATA_Th_40MAIRTEL": "u1", "40MAIRTEL_Th_100MTATA": "u2"})

    def test_live_verification_passes_expected_rows(self):
        plan = self._plan()
        after = {"gateway_groups": {"rows": [_group("100MTATA_Th_40MAIRTEL", "u1", "WAN_DHCP", "OPT1_DHCP"), _group("40MAIRTEL_Th_100MTATA", "u2", "OPT1_DHCP", "WAN_DHCP")]}}
        _verify_live_groups(plan, after, {"100MTATA_Th_40MAIRTEL": "u1", "40MAIRTEL_Th_100MTATA": "u2"})

    def test_ini_gate_updates_preserve_comments_and_restore_values(self):
        text = "[automation]\n# keep this comment\ndry_run = true\n\n[api]\nread_only = true\n\n[safety]\ngateway_group_approved = false\ngateway_group_schema_verification_approved = true\n"
        self._path = _write_config(text)
        path = Path(self._path)
        _replace_ini_values_preserving_layout(path, {("automation", "dry_run"): "false", ("api", "read_only"): "false", ("safety", "gateway_group_approved"): "true"})
        updated = path.read_text()
        self.assertIn("# keep this comment", updated)
        self.assertIn("dry_run = false", updated)
        self.assertIn("read_only = false", updated)
        self.assertIn("gateway_group_approved = true", updated)


if __name__ == "__main__":
    unittest.main()
