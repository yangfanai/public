from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_module():
    path = ROOT / "scripts" / "memory_manager.py"
    spec = importlib.util.spec_from_file_location("memory_manager", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def memory_args(**overrides):
    values = {
        "type": "profile",
        "content": "使用者偏好先获得结论，再查看分析。",
        "status": "confirmed",
        "sensitivity": "normal",
        "confirm_sensitive": False,
        "confidence": 1.0,
        "source_date": "2030-01-01",
        "tag": ["沟通偏好"],
    }
    values.update(overrides)
    return Namespace(**values)


class MemoryManagerTests(unittest.TestCase):
    def setUp(self):
        self.module = load_module()
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "state"

    def tearDown(self):
        self.temp.cleanup()

    def test_initial_state_is_unnamed_and_memory_enabled(self):
        result = self.module.initialize(self.root)
        identity = json.loads((self.root / "identity.json").read_text())
        settings = json.loads((self.root / "settings.json").read_text())
        self.assertIsNone(identity["assistant_name"])
        self.assertTrue(settings["memory_enabled"])
        self.assertFalse(settings["save_transcripts"])
        self.assertEqual(str(self.root), result["root"])

    def test_name_is_chosen_at_runtime(self):
        identity = self.module.set_name(self.root, "微光", "小林")
        self.assertEqual("微光", identity["assistant_name"])
        self.assertEqual("小林", identity["user_preferred_name"])

    def test_sensitive_memory_requires_confirmation(self):
        args = memory_args(sensitivity="sensitive", content="一条需要明确确认的敏感摘要。")
        with self.assertRaisesRegex(ValueError, "confirm-sensitive"):
            self.module.remember(self.root, args)
        args.confirm_sensitive = True
        record = self.module.remember(self.root, args)
        self.assertEqual("sensitive", record["sensitivity"])

    def test_tentative_memory_can_be_corrected_and_deleted(self):
        original = self.module.remember(
            self.root,
            memory_args(type="pattern", status="tentative", confidence=0.4),
        )
        correction = Namespace(
            memory_id=original["memory_id"],
            content="使用者确认，明确第一步后更容易开始行动。",
            status="confirmed",
            sensitivity=None,
            confirm_sensitive=False,
            confidence=0.9,
            source_date="2030-01-02",
            tag=["启动"],
        )
        result = self.module.correct(self.root, correction)
        replacement = result["replacement"]
        active = self.module.list_memories(self.root, None, False)
        self.assertEqual([replacement["memory_id"]], [item["memory_id"] for item in active])
        all_records = self.module.list_memories(self.root, None, True)
        old = next(item for item in all_records if item["memory_id"] == original["memory_id"])
        self.assertEqual("superseded", old["status"])
        self.assertEqual(replacement["memory_id"], old["superseded_by"])
        deleted_content = replacement["content"]
        self.module.delete_memory(self.root, replacement["memory_id"])
        self.assertEqual([], self.module.list_memories(self.root, None, False))
        stored_text = (self.root / "memories.jsonl").read_text()
        self.assertNotIn(deleted_content, stored_text)
        tombstone = next(
            item
            for item in self.module.list_memories(self.root, None, True)
            if item["memory_id"] == replacement["memory_id"]
        )
        self.assertEqual("deleted", tombstone["status"])
        self.assertEqual("[deleted]", tombstone["content"])
        self.assertEqual([], tombstone["tags"])

    def test_disabled_memory_rejects_new_long_term_items(self):
        self.module.set_memory_enabled(self.root, False)
        with self.assertRaisesRegex(ValueError, "disabled"):
            self.module.remember(self.root, memory_args())

    def test_clear_all_requires_exact_confirmation(self):
        self.module.set_name(self.root, "微光", None)
        with self.assertRaisesRegex(ValueError, "CLEAR_ALL"):
            self.module.clear_all(self.root, "yes")
        self.module.clear_all(self.root, "CLEAR_ALL")
        identity = json.loads((self.root / "identity.json").read_text())
        self.assertIsNone(identity["assistant_name"])


if __name__ == "__main__":
    unittest.main()
