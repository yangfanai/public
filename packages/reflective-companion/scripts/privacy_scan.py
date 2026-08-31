#!/usr/bin/env python3
"""Scan a public package for common personal-data and secret indicators."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


TEXT_SUFFIXES = {".md", ".txt", ".json", ".jsonl", ".yaml", ".yml", ".py", ".sh", ".csv"}
SKIP_PARTS = {".git", "__pycache__", ".pytest_cache", "dist", "build"}
PATTERNS = {
    "mac_home_path": re.compile("".join((r"/", "Users", r"/[^/\s]+/"))),
    "windows_home_path": re.compile("".join((r"[A-Za-z]:\\", "Users", r"\\[^\\\s]+\\"))),
    "email_address": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    "cn_mobile_number": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    "cn_identity_number": re.compile(r"(?<!\d)\d{17}[0-9Xx](?!\d)"),
    "codex_thread_link": re.compile(r"codex://threads/[0-9a-f-]{20,}", re.IGNORECASE),
    "github_token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    "api_secret": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "assigned_secret": re.compile(
        r"(?i)\b(?:api[_-]?key|app[_-]?secret|access[_-]?token|refresh[_-]?token|password)\s*[:=]\s*['\"]?[^\s'\"]+"
    ),
}


def iter_text_files(root: Path):
    scanner_path = Path(__file__).resolve()
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if path.resolve() == scanner_path:
            continue
        if any(part in SKIP_PARTS for part in path.parts):
            continue
        yield path


def scan(root: Path) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    for path in iter_text_files(root):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for line_number, line in enumerate(lines, start=1):
            for name, pattern in PATTERNS.items():
                if pattern.search(line):
                    findings.append(
                        {
                            "rule": name,
                            "file": str(path.relative_to(root)),
                            "line": line_number,
                        }
                    )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    root = args.path.expanduser().resolve()
    if not root.is_dir():
        print(f"ERROR: not a directory: {root}", file=sys.stderr)
        return 2
    findings = scan(root)
    if args.json:
        print(json.dumps({"findings": findings}, ensure_ascii=False, indent=2))
    elif findings:
        print("PRIVACY SCAN FAILED")
        for finding in findings:
            print(f"- {finding['rule']}: {finding['file']}:{finding['line']}")
    else:
        print("PRIVACY SCAN PASSED")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
