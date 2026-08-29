from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PACKAGE = Path(__file__).resolve().parents[1]
SCRIPTS = PACKAGE / "scripts"
sys.path.insert(0, str(SCRIPTS))

from common import validate_profile  # noqa: E402


class ReportEngineTests(unittest.TestCase):
    def run_script(self, script: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *args],
            cwd=PACKAGE,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_included_profiles_are_valid_and_isolated(self) -> None:
        for profile_id in ("weekly-project-report", "credit-investigation"):
            errors, warnings, data = validate_profile(PACKAGE / "profiles" / profile_id)
            self.assertEqual(errors, [], msg=f"{profile_id}: {errors}")
            self.assertIsNotNone(data)
            self.assertNotIn("../", json.dumps(data, ensure_ascii=False))

    def test_weekly_example_generates_ready_report_and_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "weekly-output"
            result = self.run_script(
                "generate_report.py",
                "--profile", str(PACKAGE / "profiles" / "weekly-project-report"),
                "--input", str(PACKAGE / "examples" / "input" / "weekly-materials.json"),
                "--output", str(output),
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            manifest = json.loads((output / "generation-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["state"], "ready")
            self.assertIn("42.5%", (output / "report.md").read_text(encoding="utf-8"))
            self.assertIn("M001:project_name", (output / "source-index.md").read_text(encoding="utf-8"))
            review = self.run_script("validate_report.py", "--profile", str(PACKAGE / "profiles" / "weekly-project-report"), "--output", str(output))
            self.assertEqual(review.returncode, 0, msg=review.stdout + review.stderr)

    def test_conflicting_materials_become_conditional(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = Path(temporary)
            payload = json.loads((PACKAGE / "examples" / "input" / "weekly-materials.json").read_text(encoding="utf-8"))
            payload["materials"].append({
                "material_id": "M004",
                "name": "冲突邮件",
                "type": "text",
                "date": "2026-08-29",
                "facts": {"project_name": "另一项目名称"},
            })
            input_path = temporary_path / "conflict.json"
            input_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            output = temporary_path / "conflict-output"
            result = self.run_script("generate_report.py", "--profile", str(PACKAGE / "profiles" / "weekly-project-report"), "--input", str(input_path), "--output", str(output))
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            manifest = json.loads((output / "generation-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["state"], "conditional")
            self.assertIn("project_name", manifest["conflict_fields"])
            self.assertIn("另一项目名称", (output / "conflicts.md").read_text(encoding="utf-8"))

    def test_report_values_override_material_candidates(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = Path(temporary)
            payload = json.loads((PACKAGE / "examples" / "input" / "weekly-materials.json").read_text(encoding="utf-8"))
            payload["report_values"] = {"project_name": "用户确认项目名"}
            input_path = temporary_path / "override.json"
            input_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            output = temporary_path / "override-output"
            result = self.run_script("generate_report.py", "--profile", str(PACKAGE / "profiles" / "weekly-project-report"), "--input", str(input_path), "--output", str(output))
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            manifest = json.loads((output / "generation-manifest.json").read_text(encoding="utf-8"))
            self.assertNotIn("project_name", manifest["conflict_fields"])
            self.assertIn("用户确认项目名", (output / "report.md").read_text(encoding="utf-8"))
            self.assertIn("USER_INPUT:project_name", (output / "source-index.md").read_text(encoding="utf-8"))

    def test_validator_rejects_tampered_report_body(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "weekly-output"
            generated = self.run_script(
                "generate_report.py",
                "--profile", str(PACKAGE / "profiles" / "weekly-project-report"),
                "--input", str(PACKAGE / "examples" / "input" / "weekly-materials.json"),
                "--output", str(output),
            )
            self.assertEqual(generated.returncode, 0, msg=generated.stderr)
            (output / "report.md").write_text("BROKEN REPORT\n", encoding="utf-8")
            review = self.run_script("validate_report.py", "--profile", str(PACKAGE / "profiles" / "weekly-project-report"), "--output", str(output))
            self.assertNotEqual(review.returncode, 0)
            self.assertIn("hash", (review.stdout + review.stderr).lower())

    def test_create_profile_mode_is_independently_valid(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            profile = Path(temporary) / "new-profile"
            result = self.run_script(
                "create_profile.py",
                "--source", str(PACKAGE / "examples" / "input" / "project-weekly-template.md"),
                "--profile-dir", str(profile),
                "--profile-id", "new-weekly-profile",
                "--profile-name", "新项目周报",
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            errors, _, data = validate_profile(profile)
            self.assertEqual(errors, [])
            self.assertEqual(data["profile"]["status"], "needs_confirmation")

    def test_sample_without_placeholders_becomes_a_usable_draft_profile(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = Path(temporary)
            source = temporary_path / "sample.md"
            source.write_text("# 某项目报告\n\n## 进展\n\n样例文字\n\n## 风险\n\n样例风险\n", encoding="utf-8")
            profile = temporary_path / "sample-profile"
            result = self.run_script(
                "create_profile.py",
                "--source", str(source),
                "--profile-dir", str(profile),
                "--profile-id", "sample-profile",
                "--profile-name", "样例报告",
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            template = (profile / "report-template.md").read_text(encoding="utf-8")
            self.assertIn("{{section_1_content}}", template)
            self.assertIn("{{section_2_content}}", template)


if __name__ == "__main__":
    unittest.main()
