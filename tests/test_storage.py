"""Unit tests for the storage package (JSON repository)."""
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path

from devtask.core import StorageError, TaskManager
from devtask.storage import SCHEMA_VERSION, JsonTaskRepository
from tests.helpers import FakeClock


class JsonRepositoryTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "data" / "tasks.json"
        self.repo = JsonTaskRepository(self.path)

    def test_missing_file_yields_empty_collection(self):
        collection = self.repo.load()
        self.assertEqual((collection.tasks, collection.next_id), ([], 1))

    def test_round_trip_preserves_all_fields(self):
        clock = FakeClock()
        mgr = TaskManager(self.repo, clock)
        mgr.add("A", "desc", "high", ["api"])
        mgr.start_timer(1)
        clock.advance(minutes=7)
        mgr.stop_timer(1)
        mgr.save_context(1, ["a.py"], "note", "https://example.org")
        mgr.start_timer(1)
        before = mgr.get(1).to_dict()
        after = TaskManager(JsonTaskRepository(self.path), clock).get(1).to_dict()
        self.assertEqual(before, after)

    def test_file_is_readable_json_with_schema_version(self):
        TaskManager(self.repo).add("A")
        document = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(document["schema_version"], SCHEMA_VERSION)
        self.assertEqual(document["tasks"][0]["title"], "A")

    def test_corrupt_file_raises_storage_error_and_is_left_untouched(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{broken", encoding="utf-8")
        with self.assertRaises(StorageError):
            self.repo.load()
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{broken")

    def test_no_temporary_files_remain_after_save(self):
        TaskManager(self.repo).add("A")
        self.assertEqual(os.listdir(self.path.parent), ["tasks.json"])

    def test_reads_version_1_files_of_the_first_prototype(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps({"next_id": 2, "tasks": [{
            "id": 1, "title": "Legacy", "description": "", "status": "todo",
            "priority": "medium", "tags": [], "total_seconds": 0,
            "created_at": "2026-06-30T10:00:00+00:00",
            "updated_at": "2026-06-30T10:00:00+00:00",
            "time_log": [], "active_timer": None, "context_snapshot": None}]}),
            encoding="utf-8")
        self.assertEqual(self.repo.load().tasks[0].title, "Legacy")

    def test_duplicate_identifiers_are_rejected(self):
        TaskManager(self.repo).add("A")
        document = json.loads(self.path.read_text(encoding="utf-8"))
        document["tasks"].append(dict(document["tasks"][0]))
        self.path.write_text(json.dumps(document), encoding="utf-8")
        with self.assertRaises(StorageError):
            self.repo.load()

    @unittest.skipUnless(os.name == "posix", "POSIX permissions only")
    def test_data_is_private_to_the_user(self):
        TaskManager(self.repo).add("A")
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.path.parent.stat().st_mode), 0o700)


if __name__ == "__main__":
    unittest.main()
