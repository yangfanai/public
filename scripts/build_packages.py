#!/usr/bin/env python3
"""Build self-contained ZIP archives for every public package."""

from __future__ import annotations

import shutil
import sys
import tempfile
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from validate_packages import ROOT, PACKAGES, package_ids, read_version, validate_package


DIST = ROOT / "dist"
SCHEMAS = ROOT / "shared-core" / "schemas"
SUITE_NAME = "public"


def build_one(package_id: str) -> Path:
    source = PACKAGES / package_id
    version = read_version(source)
    with tempfile.TemporaryDirectory(prefix=f"{package_id}-") as temp_name:
        temp = Path(temp_name)
        bundled = temp / package_id
        shutil.copytree(source, bundled)
        schema_target = bundled / "references" / "schemas"
        schema_target.mkdir(parents=True, exist_ok=True)
        for schema in SCHEMAS.glob("*.json"):
            shutil.copy2(schema, schema_target / schema.name)
        errors = validate_package(bundled, run_tests=True)
        if errors:
            raise RuntimeError("; ".join(errors))
        DIST.mkdir(parents=True, exist_ok=True)
        archive_base = DIST / f"{package_id}-v{version}"
        archive = Path(shutil.make_archive(str(archive_base), "zip", temp, package_id))
    return archive


def main() -> int:
    built: list[Path] = []
    ids = package_ids()
    versions = {read_version(PACKAGES / package_id) for package_id in ids}
    if len(versions) != 1:
        raise RuntimeError(f"package versions must match for a suite release: {sorted(versions)}")
    suite_version = versions.pop()
    for package_id in ids:
        built.append(build_one(package_id))
    records = []
    checksum_lines = []
    for archive in built:
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        records.append({"file": archive.name, "bytes": archive.stat().st_size, "sha256": digest})
        checksum_lines.append(f"{digest}  {archive.name}")
    (DIST / "SHA256SUMS.txt").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    manifest = {
        "suite": SUITE_NAME,
        "version": suite_version,
        "built_at": datetime.now(timezone.utc).isoformat(),
        "archives": records,
    }
    (DIST / "release-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("BUILT PACKAGES")
    for archive in built:
        print(f"- {archive.name}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"BUILD FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)
