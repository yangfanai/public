#!/usr/bin/env python3
"""Generate a traceable Markdown report from an isolated profile and normalized materials."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from common import (
    PLACEHOLDER,
    canonical,
    display_value,
    evaluate_expression,
    format_calculation,
    load_json,
    validate_profile,
    write_json,
)


def material_errors(payload: Any) -> List[str]:
    errors: List[str] = []
    if not isinstance(payload, dict):
        return ["Input must be a JSON object"]
    if not isinstance(payload.get("materials"), list):
        errors.append("Input must contain a materials list")
        return errors
    material_ids = set()
    for index, material in enumerate(payload["materials"]):
        prefix = f"materials[{index}]"
        if not isinstance(material, dict):
            errors.append(f"{prefix} must be an object")
            continue
        for key in ("material_id", "name", "type", "date", "facts"):
            if key not in material:
                errors.append(f"{prefix} missing {key}")
        material_id = material.get("material_id")
        if not isinstance(material_id, str) or not material_id.strip():
            errors.append(f"{prefix}.material_id must be a nonempty string")
        elif material_id in material_ids:
            errors.append(f"duplicate material_id: {material_id}")
        else:
            material_ids.add(material_id)
        if not isinstance(material.get("facts"), dict):
            errors.append(f"{prefix}.facts must be an object")
    if "report_values" in payload and not isinstance(payload["report_values"], dict):
        errors.append("report_values must be an object when present")
    return errors


def resolve_fields(data: Dict[str, Any], payload: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, List[Dict[str, Any]]], List[Dict[str, Any]], set[str]]:
    """Return values, provenance, conflicts, and used material facts."""
    values: Dict[str, Any] = {}
    provenance: Dict[str, List[Dict[str, Any]]] = {}
    conflicts: List[Dict[str, Any]] = []
    used: set[str] = set()
    manual = payload.get("report_values", {})

    for field in data["field_map"]["fields"]:
        field_id = field["id"]
        candidates: List[Dict[str, Any]] = []
        if field_id in manual and manual[field_id] not in (None, ""):
            values[field_id] = manual[field_id]
            provenance[field_id] = [{"value": manual[field_id], "material_id": "USER_INPUT", "name": "report_values", "date": None, "key": field_id}]
            continue
        for material in payload["materials"]:
            for key in field.get("source_keys", []):
                value = material["facts"].get(key)
                if value not in (None, ""):
                    candidates.append({
                        "value": value,
                        "material_id": material["material_id"],
                        "name": material["name"],
                        "date": material["date"],
                        "key": key,
                    })
                    used.add(f"{material['material_id']}:{key}")
        unique_values: Dict[str, Any] = {}
        for candidate in candidates:
            unique_values[canonical(candidate["value"])] = candidate["value"]
        if len(unique_values) == 1:
            values[field_id] = next(iter(unique_values.values()))
            provenance[field_id] = candidates
        elif len(unique_values) > 1:
            values[field_id] = None
            provenance[field_id] = candidates
            conflicts.append({"field_id": field_id, "candidates": candidates})
        elif field.get("default") not in (None, ""):
            values[field_id] = field["default"]
            provenance[field_id] = [{"value": field["default"], "material_id": "PROFILE_DEFAULT", "name": "field-map.yaml", "date": None, "key": "default"}]
        else:
            values[field_id] = None
            provenance[field_id] = []
    return values, provenance, conflicts, used


def apply_calculations(data: Dict[str, Any], values: Dict[str, Any], provenance: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    issues: List[Dict[str, Any]] = []
    for rule in data["calculations"]["rules"]:
        output_field = rule["output_field"]
        missing_inputs = [name for name in rule["required_inputs"] if values.get(name) in (None, "")]
        if missing_inputs:
            values[output_field] = None
            provenance[output_field] = []
            issues.append({"rule_id": rule["id"], "output_field": output_field, "reason": "missing inputs", "inputs": missing_inputs})
            continue
        try:
            result = evaluate_expression(rule["expression"], values)
            values[output_field] = format_calculation(result, rule["format"])
            provenance[output_field] = [{
                "value": values[output_field],
                "material_id": "CALCULATION",
                "name": rule["id"],
                "date": None,
                "key": rule["expression"],
            }]
        except (ValueError, TypeError) as error:
            values[output_field] = None
            provenance[output_field] = []
            issues.append({"rule_id": rule["id"], "output_field": output_field, "reason": str(error), "inputs": rule["required_inputs"]})
    return issues


def markdown_escape(value: Any) -> str:
    return display_value(value).replace("|", "\\|").replace("\n", "<br>")


def render_template(template: str, values: Dict[str, Any]) -> str:
    def replacement(match: Any) -> str:
        field_id = match.group(1)
        value = values.get(field_id)
        return display_value(value) if value not in (None, "") else f"[MISSING: {field_id}]"
    return PLACEHOLDER.sub(replacement, template).rstrip() + "\n"


def write_markdown_artifacts(
    output_dir: Path,
    data: Dict[str, Any],
    values: Dict[str, Any],
    provenance: Dict[str, List[Dict[str, Any]]],
    missing: List[str],
    conflicts: List[Dict[str, Any]],
    calculation_issues: List[Dict[str, Any]],
    payload: Dict[str, Any],
    used: set[str],
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "report.md").write_text(render_template(data["template"], values), encoding="utf-8")

    missing_lines = ["# 缺失材料清单", ""]
    if missing:
        missing_lines += [f"- `{field_id}`：未获得可用且无冲突的值。" for field_id in missing]
    else:
        missing_lines.append("未发现必填字段缺失。")
    if calculation_issues:
        missing_lines += ["", "## 计算异常"]
        for issue in calculation_issues:
            missing_lines.append(f"- `{issue['output_field']}`：{issue['reason']}（规则 `{issue['rule_id']}`）。")
    (output_dir / "missing-materials.md").write_text("\n".join(missing_lines) + "\n", encoding="utf-8")

    conflict_lines = ["# 异常或矛盾信息清单", ""]
    if conflicts:
        for conflict in conflicts:
            conflict_lines.append(f"## {conflict['field_id']}")
            for candidate in conflict["candidates"]:
                conflict_lines.append(f"- `{candidate['material_id']}` / {candidate['name']} / `{candidate['key']}`：{display_value(candidate['value'])}")
            conflict_lines.append("")
    else:
        conflict_lines.append("未发现同一字段的冲突值。")
    (output_dir / "conflicts.md").write_text("\n".join(conflict_lines) + "\n", encoding="utf-8")

    index_lines = ["# 关键内容来源索引", "", "| 字段 | 解析值 | 来源 |", "| --- | --- | --- |"]
    for field in data["field_map"]["fields"]:
        field_id = field["id"]
        sources = provenance.get(field_id, [])
        if not sources:
            source_text = "MISSING"
        else:
            source_text = "; ".join(f"{item['material_id']}:{item['key']}" for item in sources)
        index_lines.append(f"| {field_id} | {markdown_escape(values.get(field_id))} | {source_text} |")
    (output_dir / "source-index.md").write_text("\n".join(index_lines) + "\n", encoding="utf-8")

    unused_lines = ["# 本次未采用材料及原因", ""]
    unused_count = 0
    for material in payload["materials"]:
        for key in material["facts"]:
            ref = f"{material['material_id']}:{key}"
            if ref not in used:
                unused_count += 1
                unused_lines.append(f"- `{ref}`：该字段未被当前 Profile 的 field-map 引用。")
    if not unused_count:
        unused_lines.append("所有已提供事实均被当前 Profile 采用或没有额外字段。")
    (output_dir / "unused-materials.md").write_text("\n".join(unused_lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, type=Path, help="Validated isolated profile directory")
    parser.add_argument("--input", required=True, type=Path, help="Normalized materials JSON")
    parser.add_argument("--output", required=True, type=Path, help="Output directory; must not be a profile directory")
    parser.add_argument("--force", action="store_true", help="Allow a nonempty output directory")
    args = parser.parse_args()

    profile_errors, profile_warnings, data = validate_profile(args.profile)
    if profile_errors:
        print(json.dumps({"state": "blocked", "errors": profile_errors, "warnings": profile_warnings}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    try:
        payload = load_json(args.input)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    input_errors = material_errors(payload)
    if input_errors:
        print(json.dumps({"state": "blocked", "errors": input_errors}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    if args.output.resolve() == args.profile.resolve():
        parser.error("--output must be different from --profile")
    if args.output.exists() and any(args.output.iterdir()):
        if not args.force:
            parser.error("Output directory is nonempty. Use a new directory or --force.")
        for child in args.output.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()

    values, provenance, conflicts, used = resolve_fields(data, payload)
    calculation_issues = apply_calculations(data, values, provenance)
    missing = [field_id for field_id in data["profile"]["required_fields"] if values.get(field_id) in (None, "")]
    has_human_review = any(rule.get("type") == "human_review_required" for rule in data["validations"]["rules"])
    if missing or conflicts or calculation_issues:
        state = "conditional"
    elif has_human_review:
        state = "ready_for_human_review"
    else:
        state = "ready"

    write_markdown_artifacts(args.output, data, values, provenance, missing, conflicts, calculation_issues, payload, used)
    manifest = {
        "run_id": payload.get("run_id", "unspecified"),
        "profile_id": data["profile"]["profile_id"],
        "profile_version": data["profile"]["version"],
        "state": state,
        "document_format": "markdown",
        "word_output": "not_available",
        "required_field_count": len(data["profile"]["required_fields"]),
        "missing_required_fields": missing,
        "conflict_fields": [item["field_id"] for item in conflicts],
        "calculation_issues": calculation_issues,
        "profile_warnings": profile_warnings,
        "artifacts": ["report.md", "missing-materials.md", "conflicts.md", "source-index.md", "unused-materials.md", "generation-manifest.json"],
    }
    manifest["artifact_sha256"] = {
        name: hashlib.sha256((args.output / name).read_bytes()).hexdigest()
        for name in manifest["artifacts"]
        if name != "generation-manifest.json"
    }
    write_json(args.output / "generation-manifest.json", manifest)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
