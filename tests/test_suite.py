from __future__ import annotations

import importlib.util
import json
import re
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_validator():
    path = ROOT / "scripts" / "validate_packages.py"
    spec = importlib.util.spec_from_file_location("suite_validator", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class SuiteContractTests(unittest.TestCase):
    def test_all_packages_validate(self):
        validator = load_validator()
        for package_id in validator.package_ids():
            errors = validator.validate_package(ROOT / "packages" / package_id, run_tests=False)
            self.assertEqual([], errors, f"{package_id}: {errors}")

    def test_built_archives_are_independent(self):
        dist = ROOT / "dist"
        if not dist.exists():
            self.skipTest("build packages before archive isolation test")
        manifest = json.loads((dist / "release-manifest.json").read_text())
        self.assertEqual("public", manifest["suite"])
        self.assertEqual("1.0.0", manifest["version"])
        for archive in dist.glob("*.zip"):
            with tempfile.TemporaryDirectory() as temp:
                with zipfile.ZipFile(archive) as handle:
                    handle.extractall(temp)
                roots = [p for p in Path(temp).iterdir() if p.is_dir()]
                self.assertEqual(1, len(roots), archive.name)
                self.assertTrue((roots[0] / "SKILL.md").is_file())
                self.assertTrue((roots[0] / "references" / "schemas").is_dir())

    def test_shared_task_card_schema_matches_product_contract(self):
        schema = json.loads((ROOT / "shared-core" / "schemas" / "task-card.schema.json").read_text())
        properties = schema["properties"]
        self.assertIn("blocking_questions", properties)
        self.assertNotIn("questions", properties)
        self.assertEqual("object", properties["deliverables"]["items"]["type"])
        self.assertEqual("object", properties["available_materials"]["items"]["type"])
        self.assertEqual(3, properties["blocking_questions"]["maxItems"])
        example = (
            ROOT / "packages" / "requirement-clarifier" / "examples" / "example-task-card.yaml"
        ).read_text()
        status_match = re.search(r"^status:\s*([^#\s]+)", example, flags=re.MULTILINE)
        self.assertIsNotNone(status_match)
        self.assertIn(status_match.group(1), properties["status"]["enum"])

    def test_shared_review_schema_matches_product_contract(self):
        schema = json.loads((ROOT / "shared-core" / "schemas" / "review-report.schema.json").read_text())
        required = set(schema["required"])
        self.assertTrue({"conclusion", "review_scope", "roles"}.issubset(required))
        self.assertNotIn("result", required)
        self.assertNotIn("reviewed_version", required)
        self.assertEqual("object", schema["properties"]["missing_materials"]["items"]["type"])

    def test_credit_review_gate_is_persisted(self):
        package = ROOT / "packages" / "credit-investigation-team"
        review = (package / "templates" / "independent-review.md").read_text()
        manifest = (package / "templates" / "completion-manifest.yaml").read_text()
        orchestration = (package / "AGENTS.md").read_text()
        self.assertIn("独立性状态", review)
        self.assertIn("review_independence", manifest)
        self.assertIn("task_status: conditional", manifest)
        self.assertIn("pass + independent", orchestration)

    def test_portability_and_honest_review_wording(self):
        preference = (
            ROOT / "packages" / "personal-work-assistant" / "references" / "preference-store.md"
        ).read_text()
        decision_readme = (ROOT / "packages" / "decision-advisor" / "README.md").read_text()
        decision_skill = (ROOT / "packages" / "decision-advisor" / "SKILL.md").read_text()
        self.assertIn(".personal-work-assistant/preferences.yaml", preference)
        self.assertNotIn("独立反方观点", decision_readme)
        self.assertIn("不冒充独立审计", decision_skill)

    def test_agent_catalog_covers_all_packages(self):
        validator = load_validator()
        catalog = json.loads((ROOT / "agent-catalog.json").read_text())
        entries = {entry["id"]: entry for entry in catalog["packages"]}
        self.assertEqual(set(validator.package_ids()), set(entries))
        self.assertEqual("yangfanai/public", catalog["repository"])
        for package_id, entry in entries.items():
            self.assertEqual(
                f"https://yangfanai.github.io/public/#{package_id}",
                entry["links"]["page"],
            )
            self.assertTrue(entry["links"]["download_latest"].endswith(f"{package_id}-v{entry['version']}.zip"))

    def test_pages_catalog_matches_canonical_catalog(self):
        canonical = json.loads((ROOT / "agent-catalog.json").read_text())
        pages = json.loads((ROOT / "docs" / "catalog.json").read_text())
        self.assertEqual(canonical, pages)
        html = (ROOT / "docs" / "index.html").read_text()
        self.assertIn("./catalog.json", (ROOT / "docs" / "app.js").read_text())
        self.assertIn("https://yangfanai.github.io/public/", html)


if __name__ == "__main__":
    unittest.main()
