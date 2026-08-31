#!/usr/bin/env python3
"""Build self-contained ZIP archives for every public package."""

from __future__ import annotations

import shutil
import sys
import tempfile
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from validate_packages import ROOT, PACKAGES, package_ids, read_version, validate_package


DIST = ROOT / "dist"
SCHEMAS = ROOT / "shared-core" / "schemas"
SUITE_NAME = "public"
ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
SUITE_VERSION_FILE = ROOT / "VERSION"


def clean_transient_files(root: Path) -> None:
    for cache_dir in root.rglob("__pycache__"):
        shutil.rmtree(cache_dir)
    for pattern in ("*.pyc", ".DS_Store"):
        for path in root.rglob(pattern):
            path.unlink()


def write_reproducible_zip(source_root: Path, package_id: str, archive: Path) -> None:
    """Write a byte-reproducible, platform-neutral package archive."""
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as handle:
        for path in sorted(source_root.rglob("*"), key=lambda item: item.as_posix()):
            if not path.is_file():
                continue
            relative = path.relative_to(source_root).as_posix()
            info = zipfile.ZipInfo(f"{package_id}/{relative}", date_time=ZIP_TIMESTAMP)
            info.create_system = 3
            info.compress_type = zipfile.ZIP_STORED
            file_mode = 0o100755 if path.stat().st_mode & 0o111 else 0o100644
            info.external_attr = (file_mode & 0xFFFF) << 16
            handle.writestr(info, path.read_bytes())


def build_one(package_id: str, output_dir: Path = DIST) -> Path:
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
        clean_transient_files(bundled)
        archive = output_dir / f"{package_id}-v{version}.zip"
        write_reproducible_zip(bundled, package_id, archive)
    return archive


def main() -> int:
    built: list[Path] = []
    ids = package_ids()
    suite_version = SUITE_VERSION_FILE.read_text(encoding="utf-8").strip()
    if not suite_version:
        raise RuntimeError("VERSION must not be empty")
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
