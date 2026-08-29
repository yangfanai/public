#!/usr/bin/env python3
"""Validate that generated report artifacts agree with their isolated profile."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from common import load_json, validate_profile


EXPECTED_ARTIFACTS = {
    "report.md",
    "missing-materials.md",
    "conflicts.md",
    "source-index.md",
    "unused-materials.md",
    "generation-manifest.json",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    errors, warnings, data = validate_profile(args.profile)
    if not errors:
        missing_files = sorted(name for name in EXPECTED_ARTIFACTS if not (args.output / name).is_file())
        if missing_files:
            errors.append(f"Missing report artifacts: {', '.join(missing_files)}")
        else:
            try:
                manifest = load_json(args.output / "generation-manifest.json")
            except ValueError as error:
                errors.append(str(error))
                manifest = {}
            if manifest.get("profile_id") != data["profile"]["profile_id"]:
                errors.append("Manifest profile_id does not match selected profile")
            if manifest.get("profile_version") != data["profile"]["version"]:
                errors.append("Manifest profile_version does not match selected profile")
            if manifest.get("document_format") != "markdown":
                errors.append("Manifest must declare markdown as canonical document format")
            if set(manifest.get("artifacts", [])) != EXPECTED_ARTIFACTS:
                errors.append("Manifest artifact list is incomplete or unexpected")
            expected_hashes = manifest.get("artifact_sha256")
            hash_targets = EXPECTED_ARTIFACTS - {"generation-manifest.json"}
            if not isinstance(expected_hashes, dict) or set(expected_hashes) != hash_targets:
                errors.append("Manifest artifact hash list is incomplete or unexpected")
            else:
                for name in sorted(hash_targets):
                    actual_hash = hashlib.sha256((args.output / name).read_bytes()).hexdigest()
                    if expected_hashes.get(name) != actual_hash:
                        errors.append(f"Artifact hash mismatch: {name}")
            index = (args.output / "source-index.md").read_text(encoding="utf-8") if (args.output / "source-index.md").is_file() else ""
            for field_id in data["profile"]["required_fields"]:
                if f"| {field_id} |" not in index:
                    errors.append(f"Source index does not contain required field: {field_id}")
    result = {"valid": not errors, "errors": errors, "warnings": warnings, "profile": str(args.profile), "output": str(args.output)}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("REPORT VALID" if not errors else "REPORT INVALID")
        for item in errors:
            print(f"ERROR: {item}")
        for item in warnings:
            print(f"WARNING: {item}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
