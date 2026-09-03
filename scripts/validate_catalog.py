#!/usr/bin/env python3
"""Validate the machine catalog, local package entries, and Pages artifact."""

from __future__ import annotations

import json
import re
from pathlib import Path

from validate_packages import package_ids, read_version


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "agent-catalog.json"
SCHEMA_PATH = ROOT / "agent-catalog.schema.json"
PAGES_CATALOGS = (ROOT / "docs" / "catalog.json", ROOT / "docs" / "agent-catalog.json")
PAGES_SCHEMA = ROOT / "docs" / "agent-catalog.schema.json"
PAGES_INDEX = ROOT / "docs" / "index.html"
PAGES_FAVICON = ROOT / "docs" / "favicon.svg"
PAGES_PACKAGES = ROOT / "docs" / "packages"
VERSION_PATH = ROOT / "VERSION"
REPOSITORY = "yangfanai/public"
PAGES_BASE = "https://yangfanai.github.io/public/"
REPO_BASE = f"https://github.com/{REPOSITORY}"
RAW_BASE = f"https://raw.githubusercontent.com/{REPOSITORY}"
STALE_NAMES = ("kay2332git", "public-agent-suite")


def validate() -> list[str]:
    errors: list[str] = []
    try:
        catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot read catalog: {exc}"]

    for field in (
        "$schema",
        "schema_version",
        "catalog_version",
        "updated_at",
        "catalog_id",
        "name",
        "repository",
        "human_url",
        "catalog_url",
        "public_catalog_url",
        "schema_url",
        "llms_txt_url",
        "release_url",
        "release_tag",
        "selection_protocol",
        "categories",
        "workflows",
        "security",
        "packages",
    ):
        if field not in catalog:
            errors.append(f"catalog missing {field}")
    if catalog.get("repository") != REPOSITORY:
        errors.append("repository mismatch")
    if catalog.get("human_url") != PAGES_BASE:
        errors.append("human_url mismatch")
    if catalog.get("public_catalog_url") != f"{PAGES_BASE}agent-catalog.json":
        errors.append("public_catalog_url mismatch")
    if catalog.get("schema_url") != f"{PAGES_BASE}agent-catalog.schema.json":
        errors.append("schema_url mismatch")
    if catalog.get("$schema") != catalog.get("schema_url"):
        errors.append("$schema must match schema_url")
    if catalog.get("schema_version") != "1.2":
        errors.append("unsupported schema_version")
    expected_release_tag = f"v{VERSION_PATH.read_text(encoding='utf-8').strip()}"
    if catalog.get("release_tag") != expected_release_tag:
        errors.append("release_tag does not match VERSION")
    security = catalog.get("security", {})
    if security.get("download_grants_permissions") is not False:
        errors.append("catalog must state that downloads do not grant permissions")

    entries = catalog.get("packages", [])
    if not isinstance(entries, list):
        return errors + ["packages must be an array"]
    expected_ids = set(package_ids())
    categories = catalog.get("categories", [])
    category_ids = {
        category.get("id") for category in categories if isinstance(category, dict) and category.get("id")
    }
    if len(category_ids) != len(categories):
        errors.append("category ids must be present and unique")
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            errors.append("package entry must be an object")
            continue
        package_id = entry.get("id", "")
        if package_id in seen:
            errors.append(f"duplicate package id: {package_id}")
        seen.add(package_id)
        package_dir = ROOT / "packages" / package_id
        if package_id not in expected_ids:
            errors.append(f"unknown package id: {package_id}")
            continue
        for field in (
            "name_zh",
            "kind",
            "category",
            "positioning",
            "version",
            "license",
            "summary",
            "use_when",
            "capabilities",
            "outputs",
            "runtimes",
            "entrypoint",
            "install",
            "integrity",
            "links",
        ):
            if not entry.get(field):
                errors.append(f"{package_id}: missing {field}")
        if entry.get("category") not in category_ids:
            errors.append(f"{package_id}: unknown category")
        if entry.get("version") != read_version(package_dir):
            errors.append(f"{package_id}: version mismatch")
        for relative in ("SKILL.md", "README.md", "package.yaml"):
            if not (package_dir / relative).is_file():
                errors.append(f"{package_id}: missing local {relative}")
        links = entry.get("links", {})
        release_tag = catalog.get("release_tag", "")
        expected_links = {
            "page": f"{PAGES_BASE}packages/{package_id}/",
            "collection_anchor": f"{PAGES_BASE}#{package_id}",
            "source": f"{REPO_BASE}/tree/main/packages/{package_id}",
            "entrypoint_raw": f"{RAW_BASE}/main/packages/{package_id}/SKILL.md",
            "entrypoint_raw_pinned": f"{RAW_BASE}/{release_tag}/packages/{package_id}/SKILL.md",
            "skill_raw": f"{RAW_BASE}/main/packages/{package_id}/SKILL.md",
            "skill_raw_pinned": f"{RAW_BASE}/{release_tag}/packages/{package_id}/SKILL.md",
            "manifest_raw": f"{RAW_BASE}/main/packages/{package_id}/package.yaml",
            "manifest_raw_pinned": f"{RAW_BASE}/{release_tag}/packages/{package_id}/package.yaml",
            "download_latest": f"{REPO_BASE}/releases/latest/download/{package_id}-v{entry.get('version')}.zip",
            "download_pinned": f"{REPO_BASE}/releases/download/{release_tag}/{package_id}-v{entry.get('version')}.zip",
            "checksums": f"{REPO_BASE}/releases/download/{release_tag}/SHA256SUMS.txt",
        }
        for name, expected in expected_links.items():
            if links.get(name) != expected:
                errors.append(f"{package_id}: invalid {name}")
        if entry.get("entrypoint") != {"path": "SKILL.md", "media_type": "text/markdown"}:
            errors.append(f"{package_id}: invalid entrypoint contract")
        install = entry.get("install", {})
        if install.get("archive_root") != package_id or install.get("verification") != "sha256":
            errors.append(f"{package_id}: invalid install contract")
        integrity = entry.get("integrity", {})
        if integrity.get("algorithm") != "sha256" or not re.fullmatch(
            r"[a-f0-9]{64}", integrity.get("archive_sha256", "")
        ):
            errors.append(f"{package_id}: invalid archive SHA-256")

    missing = expected_ids - seen
    extra = seen - expected_ids
    if missing:
        errors.append(f"catalog missing packages: {sorted(missing)}")
    if extra:
        errors.append(f"catalog has extra packages: {sorted(extra)}")

    workflow_ids: set[str] = set()
    for workflow in catalog.get("workflows", []):
        if not isinstance(workflow, dict) or not workflow.get("id"):
            errors.append("workflow must be an object with an id")
            continue
        if workflow["id"] in workflow_ids:
            errors.append(f"duplicate workflow id: {workflow['id']}")
        workflow_ids.add(workflow["id"])
        workflow_packages = workflow.get("package_ids", [])
        if len(workflow_packages) < 2 or not set(workflow_packages) <= seen:
            errors.append(f"{workflow['id']}: invalid workflow packages")

    for pages_catalog_path in PAGES_CATALOGS:
        if not pages_catalog_path.is_file():
            errors.append(f"missing {pages_catalog_path.relative_to(ROOT)}")
            continue
        try:
            pages_catalog = json.loads(pages_catalog_path.read_text(encoding="utf-8"))
            if pages_catalog != catalog:
                errors.append(f"{pages_catalog_path.relative_to(ROOT)} is stale; run scripts/build_catalog.py")
        except json.JSONDecodeError as exc:
            errors.append(f"invalid {pages_catalog_path.relative_to(ROOT)}: {exc}")

    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        if schema.get("$id") != catalog.get("schema_url"):
            errors.append("schema $id mismatch")
        if not PAGES_SCHEMA.is_file() or PAGES_SCHEMA.read_text(encoding="utf-8") != SCHEMA_PATH.read_text(encoding="utf-8"):
            errors.append("docs/agent-catalog.schema.json is stale; run scripts/build_catalog.py")
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"cannot read catalog schema: {exc}")

    if PAGES_INDEX.is_file():
        html_text = PAGES_INDEX.read_text(encoding="utf-8")
        static_ids = set(re.findall(r'<article class="package-card" id="([a-z0-9-]+)"', html_text))
        if static_ids != seen:
            errors.append("docs/index.html static catalog is stale; run scripts/build_catalog.py")
        for required in (
            "./agent-catalog.json",
            "./agent-catalog.schema.json",
            "./llms.txt",
            "./favicon.svg",
            'id="load-more"',
            f"共收录 {len(entries)} 个公开能力",
        ):
            if required not in html_text:
                errors.append(f"docs/index.html missing machine entry: {required}")
    else:
        errors.append("missing docs/index.html")
    if not PAGES_FAVICON.is_file():
        errors.append("missing docs/favicon.svg")

    for filename in ("llms.txt", "llms-full.txt"):
        path = ROOT / "docs" / filename
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        if not text:
            errors.append(f"missing docs/{filename}")
        for package_id in seen:
            if package_id not in text:
                errors.append(f"docs/{filename} missing package: {package_id}")

    sitemap = ROOT / "docs" / "sitemap.xml"
    sitemap_text = sitemap.read_text(encoding="utf-8") if sitemap.is_file() else ""
    for entry in entries:
        package_id = entry.get("id", "")
        detail_page = PAGES_PACKAGES / package_id / "index.html"
        detail_text = detail_page.read_text(encoding="utf-8") if detail_page.is_file() else ""
        if not detail_text:
            errors.append(f"missing generated detail page: {package_id}")
            continue
        for value in (
            entry["links"]["entrypoint_raw_pinned"],
            entry["links"]["download_pinned"],
            entry["integrity"]["archive_sha256"],
        ):
            if value not in detail_text:
                errors.append(f"{package_id}: generated detail page missing {value}")
        if entry["links"]["page"] not in sitemap_text:
            errors.append(f"sitemap missing package page: {package_id}")

    public_files = list(ROOT.glob("*"))
    public_files.extend((ROOT / "docs").rglob("*"))
    public_files.extend((ROOT / ".github" / "workflows").glob("*"))
    for path in public_files:
        if not path.is_file() or path.suffix.lower() not in {
            ".md",
            ".json",
            ".html",
            ".css",
            ".js",
            ".xml",
            ".txt",
            ".yaml",
            ".yml",
        }:
            continue
        text = path.read_text(encoding="utf-8")
        for stale in STALE_NAMES:
            if stale in text:
                errors.append(f"stale account or repository name in {path.relative_to(ROOT)}: {stale}")
        if re.search(r"/Users/[^/\s]+/", text):
            errors.append(f"private absolute path in {path.relative_to(ROOT)}")
    return errors


def main() -> int:
    errors = validate()
    if errors:
        print("CATALOG VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"CATALOG VALID: {len(package_ids())} packages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
