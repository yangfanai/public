#!/usr/bin/env python3
"""Validate an isolated report profile using Python standard library only."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from common import validate_profile


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path, help="Profile directory to validate")
    parser.add_argument("--json", action="store_true", help="Print machine-readable result")
    args = parser.parse_args()

    errors, warnings, data = validate_profile(args.profile)
    result = {
        "profile": str(args.profile),
        "valid": not errors,
        "profile_id": data["profile"].get("profile_id") if data else None,
        "errors": errors,
        "warnings": warnings,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif errors:
        print("PROFILE INVALID")
        for error in errors:
            print(f"ERROR: {error}")
        for warning in warnings:
            print(f"WARNING: {warning}")
    else:
        print(f"PROFILE VALID: {result['profile_id']}")
        for warning in warnings:
            print(f"WARNING: {warning}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
