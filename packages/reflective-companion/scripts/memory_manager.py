#!/usr/bin/env python3
"""Local, dependency-free memory store for reflective-companion."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


MEMORY_TYPES = ("identity", "profile", "context", "pattern", "pending", "correction")
MEMORY_STATUSES = ("confirmed", "tentative", "superseded", "deleted")
SENSITIVITY_LEVELS = ("normal", "sensitive")
SECRET_PATTERNS = (
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"(?i)\b(?:api[_-]?key|access[_-]?token|password)\s*[:=]\s*\S+"),
)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def identity_default() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "assistant_name": None,
        "user_preferred_name": None,
        "created_at": None,
        "updated_at": None,
    }


def settings_default() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "memory_enabled": True,
        "save_transcripts": False,
        "external_sync": False,
        "sensitive_memory_requires_confirmation": True,
    }


def store_paths(root: Path) -> dict[str, Path]:
    return {
        "identity": root / "identity.json",
        "settings": root / "settings.json",
        "memories": root / "memories.jsonl",
        "sessions": root / "session-summaries",
    }


def write_json_atomic(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def initialize(root: Path) -> dict[str, Any]:
    paths = store_paths(root)
    root.mkdir(parents=True, exist_ok=True)
    created: list[str] = []
    if not paths["identity"].exists():
        write_json_atomic(paths["identity"], identity_default())
        created.append("identity.json")
    if not paths["settings"].exists():
        write_json_atomic(paths["settings"], settings_default())
        created.append("settings.json")
    if not paths["memories"].exists():
        paths["memories"].write_text("", encoding="utf-8")
        created.append("memories.jsonl")
    paths["sessions"].mkdir(parents=True, exist_ok=True)
    settings = read_json(paths["settings"])
    return {"root": str(root), "created": created, "memory_enabled": settings["memory_enabled"]}


def ensure_store(root: Path) -> dict[str, Path]:
    initialize(root)
    return store_paths(root)


def load_memories(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSONL at line {line_number}: {exc}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"memory line {line_number} must be an object")
        records.append(value)
    return records


def save_memories(path: Path, records: list[dict[str, Any]]) -> None:
    text = "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def contains_secret(content: str) -> bool:
    return any(pattern.search(content) for pattern in SECRET_PATTERNS)


def validate_content(content: str) -> str:
    normalized = " ".join(content.split())
    if not normalized:
        raise ValueError("memory content cannot be empty")
    if len(normalized) > 1000:
        raise ValueError("memory content must be 1000 characters or fewer")
    if contains_secret(normalized):
        raise ValueError("memory content appears to contain a credential or secret")
    return normalized


def set_name(root: Path, assistant_name: str, user_name: str | None) -> dict[str, Any]:
    paths = ensure_store(root)
    assistant_name = " ".join(assistant_name.split())
    if not assistant_name or len(assistant_name) > 80:
        raise ValueError("assistant name must contain 1 to 80 characters")
    identity = read_json(paths["identity"])
    now = utc_now()
    identity["assistant_name"] = assistant_name
    if user_name is not None:
        normalized_user_name = " ".join(user_name.split())
        if not normalized_user_name or len(normalized_user_name) > 80:
            raise ValueError("user preferred name must contain 1 to 80 characters")
        identity["user_preferred_name"] = normalized_user_name
    identity["created_at"] = identity.get("created_at") or now
    identity["updated_at"] = now
    write_json_atomic(paths["identity"], identity)
    return identity


def make_memory(
    *,
    memory_type: str,
    content: str,
    status: str,
    sensitivity: str,
    confidence: float,
    source_date: str,
    tags: list[str],
    supersedes: str | None = None,
) -> dict[str, Any]:
    now = utc_now()
    return {
        "memory_id": f"mem-{uuid.uuid4().hex[:12]}",
        "type": memory_type,
        "content": validate_content(content),
        "status": status,
        "sensitivity": sensitivity,
        "confidence": confidence,
        "source_date": source_date,
        "created_at": now,
        "updated_at": now,
        "supersedes": supersedes,
        "superseded_by": None,
        "tags": sorted({" ".join(tag.split()) for tag in tags if tag.strip()}),
    }


def require_sensitive_confirmation(sensitivity: str, confirmed: bool) -> None:
    if sensitivity == "sensitive" and not confirmed:
        raise ValueError("sensitive memories require --confirm-sensitive")


def remember(root: Path, args: argparse.Namespace) -> dict[str, Any]:
    paths = ensure_store(root)
    settings = read_json(paths["settings"])
    if not settings.get("memory_enabled", True):
        raise ValueError("long-term memory is disabled")
    require_sensitive_confirmation(args.sensitivity, args.confirm_sensitive)
    record = make_memory(
        memory_type=args.type,
        content=args.content,
        status=args.status,
        sensitivity=args.sensitivity,
        confidence=args.confidence,
        source_date=args.source_date,
        tags=args.tag,
    )
    records = load_memories(paths["memories"])
    records.append(record)
    save_memories(paths["memories"], records)
    return record


def list_memories(root: Path, memory_type: str | None, include_inactive: bool) -> list[dict[str, Any]]:
    paths = ensure_store(root)
    records = load_memories(paths["memories"])
    if memory_type:
        records = [record for record in records if record.get("type") == memory_type]
    if not include_inactive:
        records = [record for record in records if record.get("status") not in {"deleted", "superseded"}]
    return records


def find_memory(records: list[dict[str, Any]], memory_id: str) -> dict[str, Any]:
    for record in records:
        if record.get("memory_id") == memory_id:
            return record
    raise ValueError(f"memory not found: {memory_id}")


def correct(root: Path, args: argparse.Namespace) -> dict[str, Any]:
    paths = ensure_store(root)
    records = load_memories(paths["memories"])
    old = find_memory(records, args.memory_id)
    if old.get("status") in {"deleted", "superseded"}:
        raise ValueError("only an active memory can be corrected")
    sensitivity = args.sensitivity or old.get("sensitivity", "normal")
    require_sensitive_confirmation(sensitivity, args.confirm_sensitive)
    replacement = make_memory(
        memory_type=old.get("type", "correction"),
        content=args.content,
        status=args.status,
        sensitivity=sensitivity,
        confidence=args.confidence,
        source_date=args.source_date,
        tags=args.tag or old.get("tags", []),
        supersedes=args.memory_id,
    )
    old["status"] = "superseded"
    old["superseded_by"] = replacement["memory_id"]
    old["updated_at"] = utc_now()
    records.append(replacement)
    save_memories(paths["memories"], records)
    return {"superseded": args.memory_id, "replacement": replacement}


def delete_memory(root: Path, memory_id: str) -> dict[str, Any]:
    paths = ensure_store(root)
    records = load_memories(paths["memories"])
    record = find_memory(records, memory_id)
    record["content"] = "[deleted]"
    record["status"] = "deleted"
    record["sensitivity"] = "normal"
    record["confidence"] = 0.0
    record["tags"] = []
    record["updated_at"] = utc_now()
    save_memories(paths["memories"], records)
    return {"deleted": memory_id}


def set_memory_enabled(root: Path, enabled: bool) -> dict[str, Any]:
    paths = ensure_store(root)
    settings = read_json(paths["settings"])
    settings["memory_enabled"] = enabled
    write_json_atomic(paths["settings"], settings)
    return settings


def clear_all(root: Path, confirmation: str) -> dict[str, Any]:
    if confirmation != "CLEAR_ALL":
        raise ValueError("clear-all requires --confirm CLEAR_ALL")
    paths = ensure_store(root)
    write_json_atomic(paths["identity"], identity_default())
    write_json_atomic(paths["settings"], settings_default())
    paths["memories"].write_text("", encoding="utf-8")
    if paths["sessions"].exists():
        shutil.rmtree(paths["sessions"])
    paths["sessions"].mkdir(parents=True, exist_ok=True)
    return {"cleared": True, "root": str(root)}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Dedicated user memory directory")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init", help="Initialize an unnamed, memory-enabled store")

    name_parser = subparsers.add_parser("set-name", help="Set the user-chosen assistant name")
    name_parser.add_argument("--assistant-name", required=True)
    name_parser.add_argument("--user-name")

    remember_parser = subparsers.add_parser("remember", help="Append one memory item")
    remember_parser.add_argument("--type", choices=MEMORY_TYPES, required=True)
    remember_parser.add_argument("--content", required=True)
    remember_parser.add_argument("--status", choices=MEMORY_STATUSES, default="confirmed")
    remember_parser.add_argument("--sensitivity", choices=SENSITIVITY_LEVELS, default="normal")
    remember_parser.add_argument("--confirm-sensitive", action="store_true")
    remember_parser.add_argument("--confidence", type=float, default=1.0)
    remember_parser.add_argument("--source-date", default=date.today().isoformat())
    remember_parser.add_argument("--tag", action="append", default=[])

    list_parser = subparsers.add_parser("list", help="List active memories")
    list_parser.add_argument("--type", choices=MEMORY_TYPES)
    list_parser.add_argument("--include-inactive", action="store_true")

    correct_parser = subparsers.add_parser("correct", help="Supersede one active memory")
    correct_parser.add_argument("--memory-id", required=True)
    correct_parser.add_argument("--content", required=True)
    correct_parser.add_argument("--status", choices=("confirmed", "tentative"), default="confirmed")
    correct_parser.add_argument("--sensitivity", choices=SENSITIVITY_LEVELS)
    correct_parser.add_argument("--confirm-sensitive", action="store_true")
    correct_parser.add_argument("--confidence", type=float, default=1.0)
    correct_parser.add_argument("--source-date", default=date.today().isoformat())
    correct_parser.add_argument("--tag", action="append", default=[])

    delete_parser = subparsers.add_parser("delete", help="Erase one memory's content and retain a tombstone")
    delete_parser.add_argument("--memory-id", required=True)

    toggle_parser = subparsers.add_parser("set-memory", help="Enable or disable new long-term memories")
    toggle_parser.add_argument("state", choices=("on", "off"))

    clear_parser = subparsers.add_parser("clear-all", help="Clear the dedicated memory store")
    clear_parser.add_argument("--confirm", required=True)
    return parser


def validate_common_args(args: argparse.Namespace) -> None:
    if hasattr(args, "confidence") and not 0 <= args.confidence <= 1:
        raise ValueError("confidence must be between 0 and 1")
    if hasattr(args, "source_date"):
        date.fromisoformat(args.source_date)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        validate_common_args(args)
        root = args.root.expanduser().resolve()
        if args.command == "init":
            result = initialize(root)
        elif args.command == "set-name":
            result = set_name(root, args.assistant_name, args.user_name)
        elif args.command == "remember":
            result = remember(root, args)
        elif args.command == "list":
            result = list_memories(root, args.type, args.include_inactive)
        elif args.command == "correct":
            result = correct(root, args)
        elif args.command == "delete":
            result = delete_memory(root, args.memory_id)
        elif args.command == "set-memory":
            result = set_memory_enabled(root, args.state == "on")
        elif args.command == "clear-all":
            result = clear_all(root, args.confirm)
        else:
            parser.error(f"unsupported command: {args.command}")
            return 2
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
