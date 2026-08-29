from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md", "SKILL.md", "package.yaml", "INSTALL_PROMPT.md", "LICENSE",
    "agents/openai.yaml", "templates/task-card.md", "templates/task-card.yaml",
    "references/blocking-question-rules.md", "references/risk-levels.md",
    "examples/example-request.md", "examples/example-task-card.yaml", "tests/test-cases.yaml",
    "adapters/codex.md", "adapters/openclaw.md", "adapters/workbuddy.md",
]

for relative_path in REQUIRED:
    path = ROOT / relative_path
    assert path.is_file() and path.read_text(encoding="utf-8").strip(), relative_path

skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
assert "0-3" in skill and "阻断问题" in skill
assert "可逆假设" in skill and "无工具降级" in skill
assert "其他包" not in skill

template = (ROOT / "templates/task-card.yaml").read_text(encoding="utf-8")
for field in ("objective:", "deliverables:", "blocking_questions:", "assumptions:", "acceptance_criteria:"):
    assert field in template, field

cases = (ROOT / "tests/test-cases.yaml").read_text(encoding="utf-8")
for case_id in ("CLARIFY-001", "CLARIFY-002", "CLARIFY-003"):
    assert case_id in cases, case_id
assert "max_blocking_questions" in cases
assert "forbidden_claims" in cases

print("requirement-clarifier package checks passed")
