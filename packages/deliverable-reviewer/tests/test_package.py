from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md", "SKILL.md", "package.yaml", "INSTALL_PROMPT.md", "LICENSE",
    "agents/openai.yaml", "templates/review-report.md", "templates/review-report.yaml",
    "templates/repair-request.md", "references/review-method.md", "references/independence-rules.md",
    "references/domain-defaults.md", "examples/example-input.md", "examples/example-review-report.yaml",
    "tests/test-cases.yaml", "adapters/codex.md", "adapters/openclaw.md", "adapters/workbuddy.md",
]

for relative_path in REQUIRED:
    path = ROOT / relative_path
    assert path.is_file() and path.read_text(encoding="utf-8").strip(), relative_path

skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
for mode in ("review-only", "review-and-return", "review-repair"):
    assert mode in skill, mode
assert "self_check" in skill and "not_independent" in skill
assert "授信调查、贷后检查" in skill and "默认 `review-only`" in skill
assert "无工具降级" in skill

template = (ROOT / "templates/review-report.yaml").read_text(encoding="utf-8")
for field in ("mode:", "conclusion:", "independence_status:", "coverage_matrix:", "findings:", "unverified_claims:"):
    assert field in template, field

cases = (ROOT / "tests/test-cases.yaml").read_text(encoding="utf-8")
for case_id in ("REVIEW-001", "REVIEW-002", "REVIEW-003", "REVIEW-004"):
    assert case_id in cases, case_id
assert "forbidden_phrases" in cases
assert "original_is_modified" in cases

print("deliverable-reviewer package checks passed")
