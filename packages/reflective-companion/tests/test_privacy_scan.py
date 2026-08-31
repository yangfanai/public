from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_module():
    path = ROOT / "scripts" / "privacy_scan.py"
    spec = importlib.util.spec_from_file_location("privacy_scan", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class PrivacyScanTests(unittest.TestCase):
    def setUp(self):
        self.module = load_module()

    def test_public_package_has_no_detected_private_markers(self):
        self.assertEqual([], self.module.scan(ROOT))

    def test_detects_private_markers_in_fixture(self):
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            private_path = "".join(("/", "Users", "/", "sample", "/", "private.txt"))
            email = "".join(("person", "@", "example.com"))
            token = "".join(("ghp_", "A" * 30))
            (root / "fixture.md").write_text(
                "\n".join((private_path, email, token)) + "\n",
                encoding="utf-8",
            )
            rules = {finding["rule"] for finding in self.module.scan(root)}
            self.assertTrue({"mac_home_path", "email_address", "github_token"}.issubset(rules))


if __name__ == "__main__":
    unittest.main()
