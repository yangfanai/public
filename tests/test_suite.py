from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import re
import sys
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


def load_builder():
    path = ROOT / "scripts" / "build_packages.py"
    scripts_path = str(ROOT / "scripts")
    sys.path.insert(0, scripts_path)
    try:
        spec = importlib.util.spec_from_file_location("suite_builder", path)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(scripts_path)


def load_catalog_builder():
    path = ROOT / "scripts" / "build_catalog.py"
    spec = importlib.util.spec_from_file_location("catalog_builder", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load_release_validator():
    path = ROOT / "scripts" / "validate_release.py"
    scripts_path = str(ROOT / "scripts")
    sys.path.insert(0, scripts_path)
    try:
        spec = importlib.util.spec_from_file_location("release_validator", path)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(scripts_path)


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
        self.assertEqual((ROOT / "VERSION").read_text().strip(), manifest["version"])
        for archive in dist.glob("*.zip"):
            with tempfile.TemporaryDirectory() as temp:
                with zipfile.ZipFile(archive) as handle:
                    handle.extractall(temp)
                roots = [p for p in Path(temp).iterdir() if p.is_dir()]
                self.assertEqual(1, len(roots), archive.name)
                self.assertTrue((roots[0] / "SKILL.md").is_file())
                self.assertTrue((roots[0] / "references" / "schemas").is_dir())
                self.assertFalse(any(path.suffix == ".pyc" for path in roots[0].rglob("*")))
                self.assertFalse(any(path.name == "__pycache__" for path in roots[0].rglob("*")))

    def test_package_archives_are_byte_reproducible(self):
        builder = load_builder()
        package_id = "requirement-clarifier"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = builder.build_one(package_id, root / "first")
            second = builder.build_one(package_id, root / "second")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with zipfile.ZipFile(first) as handle:
                self.assertTrue(handle.infolist())
                for info in handle.infolist():
                    self.assertEqual((1980, 1, 1, 0, 0, 0), info.date_time)
            fixture = root / "fixture"
            fixture.mkdir()
            executable = fixture / "run.sh"
            executable.write_text("#!/bin/sh\n", encoding="utf-8")
            executable.chmod(0o755)
            fixture_archive = root / "fixture.zip"
            builder.write_reproducible_zip(fixture, "fixture", fixture_archive)
            with zipfile.ZipFile(fixture_archive) as handle:
                mode = (handle.getinfo("fixture/run.sh").external_attr >> 16) & 0o777
                self.assertEqual(0o755, mode)

    def test_catalog_builder_escapes_script_data_and_replacement_tokens(self):
        builder = load_catalog_builder()
        payload = {"value": "</script><img src=x onerror=alert(1)>\\g<0>&\u2028\u2029"}
        rendered = builder.script_safe_json(payload, indent=2)
        self.assertNotIn("</script>", rendered)
        self.assertIn("\\u003c/script\\u003e", rendered)
        self.assertIn("\\u0026", rendered)
        source = f"before {builder.CATALOG_START} old {builder.CATALOG_END} after"
        replaced = builder.replace_generated(
            source, builder.CATALOG_START, builder.CATALOG_END, "literal \\g<0> \\q"
        )
        self.assertIn("literal \\g<0> \\q", replaced)

    def test_catalog_builder_renders_scalable_counts_and_order(self):
        builder = load_catalog_builder()
        synthetic = {"packages": [{} for _ in range(12)]}
        self.assertIn("12 个公开能力", builder.render_hero_meta(synthetic))
        self.assertIn("共收录 12 个公开能力", builder.render_catalog_count(synthetic))
        catalog = json.loads((ROOT / "agent-catalog.json").read_text())
        rendered = builder.render_card(catalog["packages"][0], 17)
        self.assertIn('<span class="catalog-index">17</span>', rendered)
        self.assertIn('class="validation-badge">已校验', rendered)
        self.assertIn('data-category="task-workflow"', rendered)
        self.assertIn("任务入口 · 跨平台", rendered)
        category_filters = builder.render_category_filters(catalog)
        self.assertIn('data-category="all"', category_filters)
        self.assertIn("关系与记忆", category_filters)
        workflows = builder.render_workflows(catalog)
        self.assertIn("从模糊问题到可信结论", workflows)
        versioned = builder.version_static_assets(
            '<link href="./styles.css"><script src="./app.js"></script>', catalog
        )
        catalog_version = catalog["catalog_version"]
        self.assertIn(f'./styles.css?v={catalog_version}', versioned)
        self.assertIn(f'./app.js?v={catalog_version}', versioned)

    def test_catalog_builder_rejects_unsafe_package_ids(self):
        builder = load_catalog_builder()
        with self.assertRaisesRegex(ValueError, "unsafe package id"):
            builder.validate_build_input(
                {
                    "categories": [{"id": "task-workflow"}],
                    "workflows": [],
                    "packages": [{"id": "../escape"}],
                }
            )
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, "escapes generated root"):
                builder.safe_package_directory(Path(temp), "../escape")

    def test_release_gate_matches_tag_and_built_archive_digests(self):
        if not (ROOT / "dist" / "release-manifest.json").is_file():
            self.skipTest("build packages before release gate test")
        validator = load_release_validator()
        catalog = copy.deepcopy(json.loads((ROOT / "agent-catalog.json").read_text()))
        for entry in catalog["packages"]:
            archive = ROOT / "dist" / f"{entry['id']}-v{entry['version']}.zip"
            entry["integrity"]["archive_sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as temp:
            temporary_catalog = Path(temp) / "agent-catalog.json"
            temporary_catalog.write_text(json.dumps(catalog), encoding="utf-8")
            validator.CATALOG = temporary_catalog
            suite_tag = f"v{(ROOT / 'VERSION').read_text().strip()}"
            self.assertEqual([], validator.validate_release(suite_tag))
            tag_errors = validator.validate_release("v9.9.9")
            self.assertTrue(any("must equal suite version tag" in error for error in tag_errors))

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
        self.assertEqual("1.2", catalog["schema_version"])
        self.assertEqual(catalog["schema_url"], catalog["$schema"])
        self.assertFalse(catalog["security"]["download_grants_permissions"])
        self.assertEqual(f"v{(ROOT / 'VERSION').read_text().strip()}", catalog["release_tag"])
        for package_id, entry in entries.items():
            self.assertIn(entry["category"], {category["id"] for category in catalog["categories"]})
            self.assertEqual(
                f"https://yangfanai.github.io/public/packages/{package_id}/",
                entry["links"]["page"],
            )
            self.assertTrue(entry["links"]["download_latest"].endswith(f"{package_id}-v{entry['version']}.zip"))
            self.assertIn(f"/releases/download/{catalog['release_tag']}/", entry["links"]["download_pinned"])
            self.assertIn(f"/{catalog['release_tag']}/", entry["links"]["entrypoint_raw_pinned"])
            self.assertRegex(entry["integrity"]["archive_sha256"], r"^[a-f0-9]{64}$")

    def test_pages_catalog_matches_canonical_catalog(self):
        canonical = json.loads((ROOT / "agent-catalog.json").read_text())
        for filename in ("catalog.json", "agent-catalog.json"):
            pages = json.loads((ROOT / "docs" / filename).read_text())
            self.assertEqual(canonical, pages)
        self.assertEqual(
            (ROOT / "agent-catalog.schema.json").read_text(),
            (ROOT / "docs" / "agent-catalog.schema.json").read_text(),
        )
        html = (ROOT / "docs" / "index.html").read_text()
        app = (ROOT / "docs" / "app.js").read_text()
        self.assertNotIn("fetch(", app)
        self.assertIn("const PAGE_SIZE = 24", app)
        self.assertIn("matchesCategory", app)
        self.assertIn("resetCatalogFilters", app)
        self.assertIn('#load-more', app)
        self.assertIn('./favicon.svg', html)
        self.assertIn("./agent-catalog.json", html)
        self.assertIn("./agent-catalog.schema.json", html)
        self.assertIn("./llms.txt", html)
        catalog_version = canonical["catalog_version"]
        self.assertIn(f'./styles.css?v={catalog_version}', html)
        self.assertIn(f'./app.js?v={catalog_version}', html)
        self.assertIn("https://yangfanai.github.io/public/", html)
        for entry in canonical["packages"]:
            self.assertIn(f'id="{entry["id"]}"', html)
            self.assertIn(f'data-category="{entry["category"]}"', html)
            self.assertIn(entry["summary"], html)
            self.assertIn(entry["links"]["entrypoint_raw_pinned"], html)
        for category in canonical["categories"]:
            self.assertIn(category["name_zh"], html)
        for workflow in canonical["workflows"]:
            self.assertIn(workflow["name_zh"], html)

    def test_agent_discovery_artifacts_cover_every_package(self):
        catalog = json.loads((ROOT / "agent-catalog.json").read_text())
        llms = (ROOT / "docs" / "llms.txt").read_text()
        llms_full = (ROOT / "docs" / "llms-full.txt").read_text()
        sitemap = (ROOT / "docs" / "sitemap.xml").read_text()
        for entry in catalog["packages"]:
            self.assertIn(entry["id"], llms)
            self.assertIn(entry["links"]["entrypoint_raw_pinned"], llms_full)
            self.assertIn(entry["links"]["page"], sitemap)
            detail = ROOT / "docs" / "packages" / entry["id"] / "index.html"
            self.assertTrue(detail.is_file())
            detail_text = detail.read_text()
            self.assertIn(entry["summary"], detail_text)
            self.assertIn(entry["links"]["download_pinned"], detail_text)
            self.assertIn(entry["integrity"]["archive_sha256"], detail_text)
            self.assertIn('../../favicon.svg', detail_text)
            self.assertIn(f'../../styles.css?v={catalog["catalog_version"]}', detail_text)

    def test_reflective_companion_privacy_and_memory_contract(self):
        package = ROOT / "packages" / "reflective-companion"
        identity = json.loads((package / "templates" / "identity.json").read_text())
        settings = json.loads((package / "templates" / "settings.json").read_text())
        self.assertIsNone(identity["assistant_name"])
        self.assertTrue(settings["memory_enabled"])
        self.assertFalse(settings["save_transcripts"])
        skill = (package / "SKILL.md").read_text()
        self.assertIn("第一条消息", skill)
        self.assertIn("我还没有名字", skill)
        self.assertIn("tentative", (package / "MEMORY-POLICY.md").read_text())


if __name__ == "__main__":
    unittest.main()
