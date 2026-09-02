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
            "references/source-quality.md",
            "templates/research-brief.md",
            "examples/example-request.md",
        ]
        for relative in required:
            path = ROOT / relative
            self.assertTrue(path.is_file() and path.read_text(encoding="utf-8").strip(), relative)

    def test_research_contract_is_honest_and_traceable(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        for phrase in ("已核实事实", "分析判断", "待核实信息", "无联网能力时"):
            self.assertIn(phrase, skill)
        self.assertIn("不要假装已经检索", skill)

    def test_template_captures_source_dates_and_limits(self):
        template = (ROOT / "templates/research-brief.md").read_text(encoding="utf-8")
        for phrase in ("检索日期", "当前限制", "发布主体", "发布日期", "支持的结论"):
            self.assertIn(phrase, template)
