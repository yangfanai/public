from __future__ import annotations

import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validate_evidence", ROOT / "scripts" / "validate_evidence.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class EvidenceValidationTests(unittest.TestCase):
    def write_rows(self, rows):
        temp = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
        with temp:
            writer = csv.DictWriter(temp, fieldnames=MODULE.REQUIRED_COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        return Path(temp.name)

    def valid_row(self):
        return {
            "evidence_id": "E-001", "source_name": "审计报告", "source_date": "2026-01-01",
            "locator": "第1页", "fact_or_field": "营业收入", "original_value": "100",
            "normalized_value": "100", "unit": "万元", "reporting_period": "2025",
            "used_by": "financial-analysis.md", "confidence": "high", "status": "verified", "notes": "",
        }

    def test_valid_index(self):
        path = self.write_rows([self.valid_row()])
        self.assertEqual([], MODULE.validate(path))

    def test_duplicate_and_missing_locator_fail(self):
        first = self.valid_row()
        second = dict(first)
        second["locator"] = ""
        path = self.write_rows([first, second])
        errors = MODULE.validate(path)
        self.assertTrue(any("duplicate" in error for error in errors))
        self.assertTrue(any("empty locator" in error for error in errors))

    def test_empty_index_fails(self):
        path = self.write_rows([])
        errors = MODULE.validate(path)
        self.assertTrue(any("at least one" in error for error in errors))

    def test_verified_record_requires_complete_traceability(self):
        row = self.valid_row()
        for field in ("original_value", "normalized_value", "unit", "reporting_period", "used_by"):
            row[field] = ""
        path = self.write_rows([row])
        errors = MODULE.validate(path)
        for field in ("original_value", "normalized_value", "unit", "reporting_period", "used_by"):
            self.assertTrue(any(field in error for error in errors), field)


if __name__ == "__main__":
    unittest.main()
