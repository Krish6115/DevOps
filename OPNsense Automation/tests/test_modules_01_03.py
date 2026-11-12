import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import build_context
from libs import a_01_initialBootstrap, a_02_basicSettings, a_03_installPackages
from test_config import VALID_CONFIG


class ModuleTests(unittest.TestCase):
    def _write(self, text):
        handle = tempfile.NamedTemporaryFile("w", suffix=".ini", delete=False)
        handle.write(text)
        handle.close()
        self.addCleanup(lambda: os.path.exists(handle.name) and os.unlink(handle.name))
        return handle.name

    def test_module01_skips_without_api(self):
        path = self._write(VALID_CONFIG)
        result = a_01_initialBootstrap.run(path)
        self.assertEqual(result.status, "SKIPPED")

    def test_module02_dry_run_with_api_transport(self):
        cfg_text = VALID_CONFIG.replace("enabled = false", "enabled = true", 1).replace("key = env:OPNSENSE_API_KEY", "key = testkey").replace("secret = env:OPNSENSE_API_SECRET", "secret = testsecret")
        path = self._write(cfg_text)
        config = load_config(path)
        def transport(method, path, payload):
            return {"path": path, "ok": True}
        context = build_context(config, "test.module02", transport=transport)
        result = a_02_basicSettings.run(path, context=context)
        self.assertEqual(result.status, "DRY_RUN")

    def test_module03_no_packages_passes(self):
        path = self._write(VALID_CONFIG)
        result = a_03_installPackages.run(path)
        self.assertEqual(result.status, "PASS")


if __name__ == "__main__":
    unittest.main()
