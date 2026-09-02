from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def test_required_public_files_exist(self):
        required = [
            "README.md",
            "SKILL.md",
            "package.yaml",
            "INSTALL_PROMPT.md",
            "LICENSE",
            "agents/openai.yaml",
            "adapters/codex.md",
            "adapters/openclaw.md",
            "adapters/workbuddy.md",
            "references/review-severity.md",
            "templates/review-report.md",
            "examples/example-request.md",
        ]
        for relative in required:
            path = ROOT / relative
            self.assertTrue(path.is_file() and path.read_text(encoding="utf-8").strip(), relative)

    def test_review_contract_preserves_scope_and_independence(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        for phrase in ("必须修改", "需要确认", "可以优化", "未验证", "自检"):
            self.assertIn(phrase, skill)
        self.assertIn("用户只要求检查时，不要擅自改写文件", skill)

    def test_template_records_review_type_and_unverified_checks(self):
        template = (ROOT / "templates/review-report.md").read_text(encoding="utf-8")
        for phrase in ("独立复核 / 自检", "未验证项", "任务覆盖", "证据或位置"):
            self.assertIn(phrase, template)
