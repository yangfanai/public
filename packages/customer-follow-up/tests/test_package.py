from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def test_required_public_files_exist(self):
        required = [
            "README.md",
            "SKILL.md",
            "SOUL.md",
            "AGENTS.md",
            "package.yaml",
            "INSTALL_PROMPT.md",
            "LICENSE",
            "agents/openai.yaml",
            "agents/customer-follow-up.md",
            "adapters/codex.md",
            "adapters/openclaw.md",
            "adapters/workbuddy.md",
            "references/memory-and-safety.md",
            "templates/customer-memory.md",
            "templates/follow-up-brief.md",
            "examples/example-request.md",
            "skills/workbuddy-deep-research/SKILL.md",
            "skills/workbuddy-result-review/SKILL.md",
        ]
        for relative in required:
            path = ROOT / relative
            self.assertTrue(path.is_file() and path.read_text(encoding="utf-8").strip(), relative)

    def test_workbuddy_agent_has_project_memory_and_embedded_skills(self):
        agent = (ROOT / "agents/customer-follow-up.md").read_text(encoding="utf-8")
        self.assertIn("memory: project", agent)
        self.assertIn("workbuddy-deep-research", agent)
        self.assertIn("workbuddy-result-review", agent)

    def test_memory_and_external_actions_have_gates(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        for phrase in ("记忆变更预览", "只有用户确认", "不发送外部消息", "不修改客户系统"):
            self.assertIn(phrase, skill)
        self.assertIn("身份证号", skill)
        self.assertIn("访问令牌", skill)

    def test_fallback_does_not_claim_unsaved_memory(self):
        codex = (ROOT / "adapters/codex.md").read_text(encoding="utf-8")
        self.assertIn("未保存", codex)
