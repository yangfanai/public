from __future__ import annotations

import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_schema_validator():
    path = ROOT / "scripts" / "validate_schema.py"
    scripts_path = str(ROOT / "scripts")
    sys.path.insert(0, scripts_path)
    try:
        spec = importlib.util.spec_from_file_location("catalog_schema_validator", path)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(scripts_path)


class CatalogSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_schema_validator()
        cls.schema = json.loads((ROOT / "agent-catalog.schema.json").read_text())
        cls.catalog = json.loads((ROOT / "agent-catalog.json").read_text())

    def test_catalog_validates_with_published_schema(self):
        self.assertEqual([], self.module.validation_errors(self.catalog, self.schema))

    def test_schema_rejects_invalid_contracts(self):
        invalid_cases = {}

        wrong_kind = copy.deepcopy(self.catalog)
        wrong_kind["packages"][0]["kind"] = "workflow"
        invalid_cases["wrong kind"] = wrong_kind

        missing_required = copy.deepcopy(self.catalog)
        del missing_required["packages"][0]["outputs"]
        invalid_cases["missing outputs"] = missing_required

        bad_uri = copy.deepcopy(self.catalog)
        bad_uri["packages"][0]["links"]["page"] = "not a URI"
        invalid_cases["bad URI"] = bad_uri

        bad_install = copy.deepcopy(self.catalog)
        bad_install["packages"][0]["install"]["format"] = "tar"
        invalid_cases["bad install format"] = bad_install

        bad_category = copy.deepcopy(self.catalog)
        bad_category["packages"][0]["category"] = "unknown-category"
        invalid_cases["bad category"] = bad_category

        bad_workflow = copy.deepcopy(self.catalog)
        bad_workflow["workflows"][0]["package_ids"] = ["requirement-clarifier"]
        invalid_cases["bad workflow package"] = bad_workflow

        for label, instance in invalid_cases.items():
            with self.subTest(label=label):
                self.assertTrue(self.module.validation_errors(instance, self.schema))


if __name__ == "__main__":
    unittest.main()
