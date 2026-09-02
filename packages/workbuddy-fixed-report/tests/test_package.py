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
            "references/template-analysis.md",
            "templates/material-mapping.md",
            "examples/example-request.md",
        ]
        for relative in required:
            path = ROOT / relative
            self.assertTrue(path.is_file() and path.read_text(encoding="utf-8").strip(), relative)

    def test_skill_preserves_originals_and_missing_information(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        for phrase in ("不覆盖模板和原始资料", "待补充", "待确认", "可编辑的替代格式"):
            self.assertIn(phrase, skill)

    def test_mapping_tracks_source_and_status(self):
        template = (ROOT / "templates/material-mapping.md").read_text(encoding="utf-8")
        for phrase in ("材料来源", "待补充", "待确认", "未复现的版式"):
            self.assertIn(phrase, template)
