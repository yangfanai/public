#!/usr/bin/env python3
"""Static and behavioral validation for independently distributed packages."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "packages"
PACKAGE_IDS = (
    "requirement-clarifier",
    "deliverable-reviewer",
    "personal-work-assistant",
    "decision-advisor",
    "template-report-generator",
    "workbuddy-deep-research",
    "workbuddy-fixed-report",
    "workbuddy-result-review",
    "customer-follow-up",
    "credit-investigation-team",
    "reflective-companion",
)
COMMON_FILES = (
    "README.md",
    "SKILL.md",
    "package.yaml",
    "INSTALL_PROMPT.md",
    "agents/openai.yaml",
    "adapters/codex.md",
    "adapters/openclaw.md",
    "adapters/workbuddy.md",
    "LICENSE",
)
COMMON_DIRS = ("templates", "references", "examples", "tests", "adapters", "agents")
TEXT_SUFFIXES = {".md", ".yaml", ".yml", ".json", ".txt", ".csv", ".py"}
PRIVATE_PATTERNS = (
    re.compile(r"/Users/[^/\s]+/"),
    re.compile(r"[A-Za-z]:\\Users\\[^\\\s]+\\"),
)
FORBIDDEN_REFERENCES = ("../shared-core", "../../shared-core", "../packages/", "../../packages/")


def package_ids() -> tuple[str, ...]:
    return PACKAGE_IDS


def read_version(package_dir: Path) -> str:
    text = (package_dir / "package.yaml").read_text(encoding="utf-8")
    match = re.search(r"(?m)^version:\s*['\"]?([^'\"\s]+)", text)
    return match.group(1) if match else "0.0.0"


def validate_package(package_dir: Path, run_tests: bool = True) -> list[str]:
    errors: list[str] = []
    package_id = package_dir.name
    for relative in COMMON_FILES:
        path = package_dir / relative
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"{package_id}: missing or empty {relative}")
    for relative in COMMON_DIRS:
        path = package_dir / relative
        if not path.is_dir() or not any(p.is_file() for p in path.rglob("*")):
            errors.append(f"{package_id}: missing or empty directory {relative}")

    if package_id in {
        "personal-work-assistant",
        "decision-advisor",
        "customer-follow-up",
        "credit-investigation-team",
        "reflective-companion",
    }:
        for relative in ("SOUL.md", "AGENTS.md"):
            if not (package_dir / relative).is_file():
                errors.append(f"{package_id}: missing {relative}")
    if package_id == "credit-investigation-team" and not (package_dir / "TEAM.md").is_file():
        errors.append(f"{package_id}: missing TEAM.md")

    for path in package_dir.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        relative = path.relative_to(package_dir)
        for pattern in PRIVATE_PATTERNS:
            if pattern.search(text):
                errors.append(f"{package_id}: private absolute path in {relative}")
        for forbidden in FORBIDDEN_REFERENCES:
            if forbidden in text:
                errors.append(f"{package_id}: cross-package reference {forbidden} in {relative}")

    manifest = package_dir / "package.yaml"
    if manifest.is_file():
        manifest_text = manifest.read_text(encoding="utf-8")
        if not re.search(rf"(?m)^id:\s*{re.escape(package_id)}\s*$", manifest_text):
            errors.append(f"{package_id}: package.yaml id mismatch")
        for field in ("version", "name", "type", "language", "entrypoint", "inputs", "outputs"):
            if not re.search(rf"(?m)^{field}:\s*", manifest_text):
                errors.append(f"{package_id}: package.yaml missing {field}")

    if run_tests and not errors:
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
            cwd=package_dir,
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode:
            details = (result.stdout + result.stderr).strip()
            errors.append(f"{package_id}: tests failed: {details}")
        smoke_test = package_dir / "tests" / "package-smoke-test.sh"
        if smoke_test.is_file():
            smoke = subprocess.run(
                ["bash", str(smoke_test)],
                cwd=package_dir,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if smoke.returncode:
                details = (smoke.stdout + smoke.stderr).strip()
                errors.append(f"{package_id}: smoke test failed: {details}")
    return errors


def main() -> int:
    errors: list[str] = []
    for package_id in package_ids():
        package_dir = PACKAGES / package_id
        if not package_dir.is_dir():
            errors.append(f"missing package directory: {package_id}")
            continue
        errors.extend(validate_package(package_dir))
    if errors:
        print("VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"VALIDATION PASSED: {len(PACKAGE_IDS)} independent packages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
