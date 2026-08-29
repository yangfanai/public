#!/usr/bin/env python3
"""Validate the minimum evidence index contract using only the standard library."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


REQUIRED_COLUMNS = (
    "evidence_id",
    "source_name",
    "source_date",
    "locator",
    "fact_or_field",
    "original_value",
    "normalized_value",
    "unit",
    "reporting_period",
    "used_by",
    "confidence",
    "status",
    "notes",
)
ALLOWED_STATUS = {"verified", "unverified", "conflicting", "expired", "not_applicable"}
ALLOWED_CONFIDENCE = {"high", "medium", "low", "unknown"}


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        columns = tuple(reader.fieldnames or ())
        missing = [column for column in REQUIRED_COLUMNS if column not in columns]
        if missing:
            return [f"missing columns: {', '.join(missing)}"]
        seen: set[str] = set()
        row_count = 0
        for row_number, row in enumerate(reader, start=2):
            row_count += 1
            evidence_id = row["evidence_id"].strip()
            if not evidence_id:
                errors.append(f"row {row_number}: empty evidence_id")
            elif evidence_id in seen:
                errors.append(f"row {row_number}: duplicate evidence_id {evidence_id}")
            seen.add(evidence_id)
            for field in ("source_name", "source_date", "locator", "fact_or_field"):
                if not row[field].strip():
                    errors.append(f"row {row_number}: empty {field}")
            if row["status"].strip() not in ALLOWED_STATUS:
                errors.append(f"row {row_number}: invalid status {row['status']}")
            if row["confidence"].strip() not in ALLOWED_CONFIDENCE:
                errors.append(f"row {row_number}: invalid confidence {row['confidence']}")
            if row["status"].strip() == "verified":
                for field in ("original_value", "normalized_value", "unit", "reporting_period", "used_by"):
                    if not row[field].strip():
                        errors.append(f"row {row_number}: verified evidence requires {field}")
        if row_count == 0:
            errors.append("evidence index must contain at least one record")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence_index", type=Path)
    args = parser.parse_args()
    errors = validate(args.evidence_index)
    if errors:
        print("EVIDENCE VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    print("EVIDENCE VALIDATION PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
