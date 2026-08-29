#!/usr/bin/env python3
"""Validate the machine catalog, local package entries, and Pages artifact."""

from __future__ import annotations

import json
import re
from pathlib import Path

from validate_packages import package_ids, read_version


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "agent-catalog.json"
PAGES_CATALOG = ROOT / "docs" / "catalog.json"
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

    for field in ("schema_version", "catalog_id", "name", "repository", "human_url", "catalog_url", "release_url", "packages"):
        if field not in catalog:
            errors.append(f"catalog missing {field}")
    if catalog.get("repository") != REPOSITORY:
        errors.append("repository mismatch")
    if catalog.get("human_url") != PAGES_BASE:
        errors.append("human_url mismatch")

    entries = catalog.get("packages", [])
    if not isinstance(entries, list):
        return errors + ["packages must be an array"]
    expected_ids = set(package_ids())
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
        for field in ("name_zh", "kind", "version", "summary", "use_when", "capabilities", "outputs", "runtimes", "links"):
            if not entry.get(field):
                errors.append(f"{package_id}: missing {field}")
        if entry.get("version") != read_version(package_dir):
            errors.append(f"{package_id}: version mismatch")
        for relative in ("SKILL.md", "README.md", "package.yaml"):
            if not (package_dir / relative).is_file():
                errors.append(f"{package_id}: missing local {relative}")
        links = entry.get("links", {})
        expected_links = {
            "page": f"{PAGES_BASE}#{package_id}",
            "source": f"{REPO_BASE}/tree/main/packages/{package_id}",
            "skill_raw": f"{RAW_BASE}/main/packages/{package_id}/SKILL.md",
            "skill_raw_pinned": f"{RAW_BASE}/v{entry.get('version')}/packages/{package_id}/SKILL.md",
            "manifest_raw": f"{RAW_BASE}/main/packages/{package_id}/package.yaml",
            "download_latest": f"{REPO_BASE}/releases/latest/download/{package_id}-v{entry.get('version')}.zip",
        }
        for name, expected in expected_links.items():
            if links.get(name) != expected:
                errors.append(f"{package_id}: invalid {name}")

    missing = expected_ids - seen
    extra = seen - expected_ids
    if missing:
        errors.append(f"catalog missing packages: {sorted(missing)}")
    if extra:
        errors.append(f"catalog has extra packages: {sorted(extra)}")

    if PAGES_CATALOG.is_file():
        try:
            pages_catalog = json.loads(PAGES_CATALOG.read_text(encoding="utf-8"))
            if pages_catalog != catalog:
                errors.append("docs/catalog.json is stale; run scripts/build_catalog.py")
        except json.JSONDecodeError as exc:
            errors.append(f"invalid docs/catalog.json: {exc}")
    else:
        errors.append("missing docs/catalog.json")

    public_files = list(ROOT.glob("*"))
    public_files.extend((ROOT / "docs").glob("*"))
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
