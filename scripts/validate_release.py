#!/usr/bin/env python3
"""Validate a tagged release against package versions and built archives."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from validate_packages import PACKAGES, ROOT, package_ids, read_version


DIST = ROOT / "dist"
CATALOG = ROOT / "agent-catalog.json"
PACKAGE_INDEX = ROOT / "package-index.yaml"
SUITE_VERSION = ROOT / "VERSION"


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def index_metadata() -> dict:
    text = PACKAGE_INDEX.read_text(encoding="utf-8")

    def field(name: str) -> str:
        match = re.search(rf"^{re.escape(name)}:\s*([^\s#]+)", text, re.MULTILINE)
        if not match:
            raise ValueError(f"package-index.yaml is missing {name}")
        return match.group(1)

    packages = {
        match.group("id"): {"type": match.group("type"), "path": match.group("path")}
        for match in re.finditer(
            r"^\s+- id:\s*(?P<id>[^\s#]+)\s*$\n"
            r"^\s+type:\s*(?P<type>[^\s#]+)\s*$\n"
            r"^\s+path:\s*(?P<path>[^\s#]+)\s*$",
            text,
            re.MULTILINE,
        )
    }
    return {
        "suite_name": field("suite_name"),
        "version": field("version"),
        "repository": field("repository"),
        "packages": packages,
    }


def validate_release(tag: str) -> list[str]:
    errors: list[str] = []
    ids = package_ids()
    suite_version = SUITE_VERSION.read_text(encoding="utf-8").strip()
    expected_tag = f"v{suite_version}"
    if tag != expected_tag:
        errors.append(f"release tag {tag!r} must equal suite version tag {expected_tag!r}")
    index = index_metadata()
    if index["version"] != suite_version:
        errors.append("package-index.yaml version does not match suite VERSION")
    if index["suite_name"] != "public" or index["repository"] != "yangfanai/public":
        errors.append("package-index.yaml suite or repository mismatch")

    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    if catalog.get("release_tag") != tag:
        errors.append("catalog release_tag does not match release tag")
    entries = {entry["id"]: entry for entry in catalog.get("packages", [])}
    if set(index["packages"]) != set(ids):
        errors.append("package-index.yaml package IDs do not match package directories")
    for package_id in set(index["packages"]) & set(entries):
        indexed = index["packages"][package_id]
        if indexed["type"] != entries[package_id].get("kind"):
            errors.append(f"{package_id}: package-index type mismatch")
        if indexed["path"] != f"packages/{package_id}":
            errors.append(f"{package_id}: package-index path mismatch")
    manifest_path = DIST / "release-manifest.json"
    checksum_path = DIST / "SHA256SUMS.txt"
    if not manifest_path.is_file() or not checksum_path.is_file():
        return errors + ["build release artifacts before validation"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_records = {record["file"]: record for record in manifest.get("archives", [])}
    checksums = {}
    for line in checksum_path.read_text(encoding="utf-8").splitlines():
        digest, filename = line.split(maxsplit=1)
        checksums[filename.strip()] = digest
    if manifest.get("version") != suite_version:
        errors.append("release-manifest version mismatch")

    for package_id in ids:
        package_version = read_version(PACKAGES / package_id)
        filename = f"{package_id}-v{package_version}.zip"
        archive = DIST / filename
        entry = entries.get(package_id)
        if not entry:
            errors.append(f"catalog missing package: {package_id}")
            continue
        if not archive.is_file():
            errors.append(f"missing release archive: {filename}")
            continue
        digest = file_sha256(archive)
        expected_download = f"https://github.com/yangfanai/public/releases/download/{tag}/{filename}"
        comparisons = {
            "catalog digest": entry.get("integrity", {}).get("archive_sha256"),
            "release manifest digest": manifest_records.get(filename, {}).get("sha256"),
            "SHA256SUMS digest": checksums.get(filename),
        }
        for label, recorded in comparisons.items():
            if recorded != digest:
                errors.append(f"{filename}: {label} does not match built archive")
        if entry.get("version") != package_version:
            errors.append(f"{package_id}: catalog version mismatch")
        if entry.get("links", {}).get("download_pinned") != expected_download:
            errors.append(f"{package_id}: versioned download URL does not match release tag")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True, help="Git tag, for example v1.1.0")
    args = parser.parse_args()
    errors = validate_release(args.tag)
    if errors:
        print("RELEASE VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"RELEASE VALID: {args.tag} ({len(package_ids())} archives)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
