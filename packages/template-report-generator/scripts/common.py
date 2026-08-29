#!/usr/bin/env python3
"""Standard-library helpers for isolated report profile validation and generation."""

from __future__ import annotations

import ast
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


REQUIRED_PROFILE_FILES = (
    "report-profile.yaml",
    "field-map.yaml",
    "calculation-rules.yaml",
    "writing-style.md",
    "validation-rules.yaml",
    "report-template.md",
)
PLACEHOLDER = re.compile(r"{{\s*([A-Za-z][A-Za-z0-9_-]*)\s*}}")


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ValueError(f"Cannot read {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise ValueError(
            f"{path} must use JSON syntax (valid YAML subset): {error.msg} at line {error.lineno}"
        ) from error


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def field_ids(field_map: Dict[str, Any]) -> List[str]:
    return [field["id"] for field in field_map.get("fields", []) if isinstance(field, dict) and "id" in field]


def validate_expression(expression: Any, known_names: Set[str]) -> Optional[str]:
    if not nonempty_string(expression):
        return "expression must be a nonempty string"
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as error:
        return f"invalid expression: {error.msg}"

    allowed_nodes = (
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Name,
        ast.Load,
        ast.Constant,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.USub,
        ast.UAdd,
    )
    for node in ast.walk(tree):
        if not isinstance(node, allowed_nodes):
            return f"unsupported expression node: {type(node).__name__}"
        if isinstance(node, ast.Name) and node.id not in known_names:
            return f"undeclared field in expression: {node.id}"
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float)):
            return "only numeric constants are allowed"
    return None


def validate_profile(profile_dir: Path) -> Tuple[List[str], List[str], Dict[str, Any] | None]:
    """Return errors, warnings, and loaded profile data without modifying files."""
    errors: List[str] = []
    warnings: List[str] = []
    profile_dir = profile_dir.resolve()
    if not profile_dir.is_dir():
        return [f"Profile directory does not exist: {profile_dir}"], warnings, None

    for filename in REQUIRED_PROFILE_FILES:
        file_path = profile_dir / filename
        if not file_path.is_file() or not file_path.read_text(encoding="utf-8").strip():
            errors.append(f"Missing or empty required profile file: {filename}")
    if errors:
        return errors, warnings, None

    try:
        profile = load_json(profile_dir / "report-profile.yaml")
        field_map = load_json(profile_dir / "field-map.yaml")
        calculations = load_json(profile_dir / "calculation-rules.yaml")
        validations = load_json(profile_dir / "validation-rules.yaml")
        template = (profile_dir / "report-template.md").read_text(encoding="utf-8")
    except ValueError as error:
        return [str(error)], warnings, None

    if not isinstance(profile, dict):
        errors.append("report-profile.yaml must contain an object")
        return errors, warnings, None
    for key in ("profile_id", "profile_name", "version", "template_file", "sections", "required_fields", "optional_fields", "output"):
        if key not in profile:
            errors.append(f"report-profile.yaml missing required key: {key}")
    if not nonempty_string(profile.get("profile_id")):
        errors.append("profile_id must be a nonempty string")
    if not isinstance(profile.get("sections"), list) or not profile.get("sections"):
        errors.append("sections must be a nonempty list")
    elif any(not isinstance(section, dict) or not nonempty_string(section.get("id")) or not nonempty_string(section.get("title")) for section in profile["sections"]):
        errors.append("each section needs nonempty id and title")
    if not isinstance(profile.get("required_fields"), list) or not isinstance(profile.get("optional_fields"), list):
        errors.append("required_fields and optional_fields must be lists")
    if not isinstance(profile.get("output"), dict) or not nonempty_string(profile.get("output", {}).get("format")):
        errors.append("output must declare a nonempty format")
    if profile.get("template_file") != "report-template.md":
        errors.append("template_file must be report-template.md for a self-contained profile")

    if not isinstance(field_map, dict) or not isinstance(field_map.get("fields"), list) or not field_map["fields"]:
        errors.append("field-map.yaml must contain a nonempty fields list")
        return errors, warnings, None
    ids: List[str] = []
    for index, field in enumerate(field_map["fields"]):
        prefix = f"field-map.fields[{index}]"
        if not isinstance(field, dict):
            errors.append(f"{prefix} must be an object")
            continue
        for key in ("id", "label", "required", "source_keys"):
            if key not in field:
                errors.append(f"{prefix} missing {key}")
        if nonempty_string(field.get("id")):
            ids.append(field["id"])
        if not isinstance(field.get("required"), bool):
            errors.append(f"{prefix}.required must be boolean")
        if not isinstance(field.get("source_keys"), list):
            errors.append(f"{prefix}.source_keys must be a list")
    if len(ids) != len(set(ids)):
        errors.append("field-map.yaml contains duplicate field ids")
    known_fields = set(ids)
    listed_fields = set(profile.get("required_fields", [])) | set(profile.get("optional_fields", []))
    unknown_listed = sorted(listed_fields - known_fields)
    if unknown_listed:
        errors.append(f"profile lists fields absent from field-map.yaml: {', '.join(unknown_listed)}")
    for field in field_map.get("fields", []):
        if isinstance(field, dict) and field.get("required") and field.get("id") not in profile.get("required_fields", []):
            warnings.append(f"field-map marks {field.get('id')} required but profile does not")

    if not isinstance(calculations, dict) or not isinstance(calculations.get("rules"), list):
        errors.append("calculation-rules.yaml must contain a rules list")
    else:
        calculation_ids = set()
        for index, rule in enumerate(calculations["rules"]):
            prefix = f"calculation-rules.rules[{index}]"
            if not isinstance(rule, dict):
                errors.append(f"{prefix} must be an object")
                continue
            for key in ("id", "output_field", "required_inputs", "expression", "format", "on_missing", "on_error"):
                if key not in rule:
                    errors.append(f"{prefix} missing {key}")
            if rule.get("id") in calculation_ids:
                errors.append(f"duplicate calculation rule id: {rule.get('id')}")
            calculation_ids.add(rule.get("id"))
            if rule.get("output_field") not in known_fields:
                errors.append(f"{prefix}.output_field is not a declared field")
            inputs = rule.get("required_inputs")
            if not isinstance(inputs, list) or any(name not in known_fields for name in inputs):
                errors.append(f"{prefix}.required_inputs must list declared fields")
            expression_error = validate_expression(rule.get("expression"), known_fields)
            if expression_error:
                errors.append(f"{prefix}: {expression_error}")

    placeholders = set(PLACEHOLDER.findall(template))
    unknown_placeholders = sorted(placeholders - known_fields)
    if unknown_placeholders:
        errors.append(f"template has undeclared placeholders: {', '.join(unknown_placeholders)}")
    unrendered_required = sorted(set(profile.get("required_fields", [])) - placeholders)
    if unrendered_required:
        warnings.append(f"required fields not rendered in template: {', '.join(unrendered_required)}")

    if not isinstance(validations, dict) or not isinstance(validations.get("rules"), list) or not isinstance(validations.get("ready_when"), list):
        errors.append("validation-rules.yaml must contain rules and ready_when lists")
    else:
        for index, rule in enumerate(validations["rules"]):
            if not isinstance(rule, dict) or not all(nonempty_string(rule.get(key)) for key in ("id", "type", "severity")):
                errors.append(f"validation-rules.rules[{index}] must declare id, type, and severity")

    return errors, warnings, {
        "profile": profile,
        "field_map": field_map,
        "calculations": calculations,
        "validations": validations,
        "template": template,
    }


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def display_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return "\n".join(f"- {display_value(item)}" for item in value)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def numeric_value(value: Any) -> float:
    if isinstance(value, bool):
        raise ValueError("boolean is not numeric")
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"not numeric: {value!r}") from error
    if not math.isfinite(number):
        raise ValueError("number must be finite")
    return number


def evaluate_expression(expression: str, values: Dict[str, Any]) -> float:
    tree = ast.parse(expression, mode="eval")

    def visit(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant):
            return numeric_value(node.value)
        if isinstance(node, ast.Name):
            if node.id not in values or values[node.id] is None:
                raise ValueError(f"missing input: {node.id}")
            return numeric_value(values[node.id])
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -visit(node.operand)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.UAdd):
            return visit(node.operand)
        if isinstance(node, ast.BinOp):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                if right == 0:
                    raise ValueError("division by zero")
                return left / right
        raise ValueError("unsupported expression")

    return visit(tree)


def format_calculation(value: float, format_name: str) -> str:
    if format_name.startswith("percent:"):
        digits = int(format_name.split(":", 1)[1])
        return f"{value * 100:.{digits}f}%"
    if format_name.startswith("decimal:"):
        digits = int(format_name.split(":", 1)[1])
        return f"{value:.{digits}f}"
    if format_name == "number":
        return str(value)
    raise ValueError(f"unsupported calculation format: {format_name}")
