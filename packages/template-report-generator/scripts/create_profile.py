#!/usr/bin/env python3
"""Create an isolated, reviewable report profile from a text, Markdown, or simple DOCX template."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from common import PLACEHOLDER, validate_profile, write_json


def read_source(source: Path) -> str:
    suffix = source.suffix.lower()
    if suffix in {".md", ".markdown", ".txt"}:
        return source.read_text(encoding="utf-8")
    if suffix == ".docx":
        try:
            with zipfile.ZipFile(source) as archive:
                xml_data = archive.read("word/document.xml")
            root = ElementTree.fromstring(xml_data)
            paragraphs = []
            for paragraph in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
                text = "".join(node.text or "" for node in paragraph.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))
                if text.strip():
                    paragraphs.append(text.strip())
            return "\n\n".join(paragraphs)
        except (OSError, KeyError, zipfile.BadZipFile, ElementTree.ParseError) as error:
            raise ValueError(f"Could not read simple DOCX text: {error}") from error
    raise ValueError("Supported source formats are .md, .markdown, .txt, and simple .docx")


def make_sections(text: str) -> list[dict]:
    sections = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            title = stripped.lstrip("#").strip()
        elif re.match(r"^(\d+[.、]|[一二三四五六七八九十]+[、.])\s*.+", stripped):
            title = re.sub(r"^(\d+[.、]|[一二三四五六七八九十]+[、.])\s*", "", stripped)
        else:
            continue
        if title:
            section_id = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or f"section-{len(sections)+1}"
            sections.append({"id": section_id, "title": title, "required": False})
    return sections or [{"id": "body", "title": "正文", "required": False}]


def template_from_source(source_text: str, profile_name: str) -> tuple[str, list[str]]:
    """Preserve placeholder templates, or turn a sample's sections into explicit content fields."""
    existing = sorted(set(PLACEHOLDER.findall(source_text)))
    if existing:
        template = source_text
        if "report_title" not in existing:
            template = "# {{report_title}}\n\n" + template
            existing.insert(0, "report_title")
        return template.rstrip() + "\n", existing

    lines = source_text.splitlines()
    heading_positions = [index for index, line in enumerate(lines) if line.strip().startswith("#")]
    if not heading_positions:
        return f"# {{report_title}}\n\n{{body_content}}\n", ["report_title", "body_content"]

    output: list[str] = []
    fields = ["report_title"]
    field_number = 0
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            if level == 1:
                output.append("# {{report_title}}")
                index += 1
                continue
            field_number += 1
            field_id = f"section_{field_number}_content"
            fields.append(field_id)
            output.append(line)
            output.append("")
            output.append(f"{{{{{field_id}}}}}")
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("#"):
                index += 1
            continue
        index += 1
    if not output:
        output = ["# {{report_title}}", "", "{{body_content}}"]
        fields.append("body_content")
    return "\n".join(output).rstrip() + "\n", fields


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="Source template/example (.md, .txt, or simple .docx)")
    parser.add_argument("--profile-dir", required=True, type=Path, help="New profile directory")
    parser.add_argument("--profile-id", required=True, help="Stable kebab-case profile id")
    parser.add_argument("--profile-name", required=True, help="Human-readable profile name")
    parser.add_argument("--force", action="store_true", help="Allow writing into an empty or existing profile directory")
    args = parser.parse_args()

    if not re.fullmatch(r"[a-z][a-z0-9-]*", args.profile_id):
        parser.error("--profile-id must be kebab-case ASCII, beginning with a letter")
    if not args.source.is_file():
        parser.error(f"Source file does not exist: {args.source}")
    if args.profile_dir.exists() and any(args.profile_dir.iterdir()) and not args.force:
        parser.error("Profile directory is nonempty. Use a new directory or --force.")

    try:
        source_text = read_source(args.source)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    args.profile_dir.mkdir(parents=True, exist_ok=True)
    report_template, placeholder_ids = template_from_source(source_text, args.profile_name)
    fields = []
    for field_id in placeholder_ids:
        fields.append({
            "id": field_id,
            "label": field_id.replace("_", " "),
            "required": field_id != "report_title",
            "source_keys": [field_id],
            "default": args.profile_name if field_id == "report_title" else None,
        })
    profile = {
        "profile_id": args.profile_id,
        "profile_name": args.profile_name,
        "version": "0.1.0",
        "status": "needs_confirmation",
        "template_file": "report-template.md",
        "document_title_field": "report_title",
        "sections": make_sections(report_template),
        "required_fields": [item["id"] for item in fields if item["required"]],
        "optional_fields": ["report_title"],
        "output": {"format": "markdown", "word_output": "not_available_without_renderer"},
        "profile_notes": "Auto-created from a supplied template/example. Confirm field requirements, calculations, and language rules before production use.",
    }
    write_json(args.profile_dir / "report-profile.yaml", profile)
    write_json(args.profile_dir / "field-map.yaml", {"fields": fields})
    write_json(args.profile_dir / "calculation-rules.yaml", {"rules": []})
    write_json(args.profile_dir / "validation-rules.yaml", {
        "rules": [
            {"id": "required-fields", "type": "required_fields", "severity": "blocker"},
            {"id": "conflicts", "type": "no_unresolved_conflicts", "severity": "blocker"},
            {"id": "provenance", "type": "source_index_for_required_fields", "severity": "blocker"},
        ],
        "ready_when": ["no_missing_required_fields", "no_conflicts"],
    })
    (args.profile_dir / "writing-style.md").write_text(
        "# 待确认语言规范\n\n- 本文件由模板或优秀样例初始化。\n- 在正式使用前，补充语气、术语、禁用表达和事实边界。\n",
        encoding="utf-8",
    )
    (args.profile_dir / "report-template.md").write_text(report_template, encoding="utf-8")
    (args.profile_dir / "source-template.txt").write_text(source_text.rstrip() + "\n", encoding="utf-8")
    errors, warnings, _ = validate_profile(args.profile_dir)
    result = {"created": str(args.profile_dir), "valid": not errors, "errors": errors, "warnings": warnings, "inferred_fields": placeholder_ids}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
