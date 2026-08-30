#!/usr/bin/env python3
"""Validate the canonical catalog with its published JSON Schema."""

from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "agent-catalog.json"
SCHEMA = ROOT / "agent-catalog.schema.json"


def make_validator(schema: dict) -> Draft202012Validator:
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())


def validation_errors(instance: dict, schema: dict) -> list[str]:
    validator = make_validator(schema)
    return [
        f"{'/'.join(str(part) for part in error.absolute_path) or '<root>'}: {error.message}"
        for error in sorted(validator.iter_errors(instance), key=lambda item: list(item.absolute_path))
    ]


def main() -> int:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    errors = validation_errors(catalog, schema)
    if errors:
        print("JSON SCHEMA VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    print("JSON SCHEMA VALID: draft 2020-12 with URI and date format checks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
