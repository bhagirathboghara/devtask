"""Unit tests for the core package (domain model and TaskManager)."""
import unittest

from devtask.core import (Status, TaskManager, TaskNotFoundError, TimerError,
                          ValidationError)
from tests.helpers import FakeClock, InMemoryRepository


class CoreTestCase(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryRepository()
        self.clock = FakeClock()
        self.mgr = TaskManager(self.repo, self.clock)


class TaskLifecycleTests(CoreTestCase):
    def test_add_assigns_increasing_ids_and_defaults(self):
        first = self.mgr.add("Write parser")
        second = self.mgr.add("Write tests", priority="high", tags=["QA", "qa", " "])
        self.assertEqual((first.id, second.id), (1, 2))
        self.assertIs(first.status, Status.TODO)
        self.assertEqual(second.tags, ["qa"])

    def test_empty_title_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.mgr.add("   ")
        self.assertEqual(self.repo.saves, 0)

    def test_overlong_title_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.mgr.add("x" * 121)

    def test_invalid_priority_and_status_are_rejected(self):
        self.mgr.add("A")
        with self.assertRaises(ValidationError):
            self.mgr.add("B", priority="urgent")
        with self.assertRaises(ValidationError):
            self.mgr.update(1, status="blocked")

    def test_update_changes_only_given_fields(self):
        self.mgr.add("A", description="old", priority="low")
        task = self.mgr.update(1, title="B", status="review")
        self.assertEqual((task.title, task.description), ("B", "old"))
        self.assertIs(task.status, Status.REVIEW)

    def test_delete_removes_task_and_ids_are_not_reused(self):
        self.mgr.add("A")
        self.mgr.delete(1)
        self.assertEqual(self.mgr.add("B").id, 2)
        with self.assertRaises(TaskNotFoundError):
            self.mgr.get(1)

    def test_unknown_task_raises(self):
        for call in (lambda: self.mgr.update(9, title="x"),
                     lambda: self.mgr.delete(9),
                     lambda: self.mgr.start_timer(9),
                     lambda: self.mgr.get_context(9)):
            with self.assertRaises(TaskNotFoundError):
                call()


class ListingTests(CoreTestCase):
    def test_sorted_by_priority_with_done_last(self):
        self.mgr.add("low", priority="low")
        self.mgr.add("critical-but-done", priority="critical")
        self.mgr.add("high", priority="high")
        self.mgr.update(2, status="done")
        titles = [t.title for t in self.mgr.list_tasks()]
        self.assertEqual(titles, ["high", "low", "critical-but-done"])

    def test_filters(self):
        self.mgr.add("A", priority="high", tags=["api"])
        self.mgr.add("B", tags=["ui"])
        self.mgr.update(2, status="review")
        self.assertEqual([t.id for t in self.mgr.list_tasks(priority="high")], [1])
        self.assertEqual([t.id for t in self.mgr.list_tasks(status="review")], [2])
        self.assertEqual([t.id for t in self.mgr.list_tasks(tag="API")], [1])

    def test_focus_mode(self):
        self.mgr.add("old todo")
        self.mgr.add("old in progress")
        self.mgr.update(2, status="in-progress")
        self.mgr.add("old done")
        self.mgr.update(3, status="done")
        self.clock.advance(days=3)
        self.mgr.add("new todo")
        focus = [t.title for t in self.mgr.list_tasks(focus=True)]
        self.assertEqual(sorted(focus), ["new todo", "old in progress"])


class TimerTests(CoreTestCase):
    def test_start_sets_in_progress_and_stop_logs_time(self):
        self.mgr.add("A")
        task = self.mgr.start_timer(1)
        self.assertIs(task.status, Status.IN_PROGRESS)
        self.clock.advance(minutes=42, seconds=18)
        task, seconds = self.mgr.stop_timer(1)
        self.assertEqual(seconds, 2538)
        self.assertEqual(task.total_seconds(), 2538)
        self.assertFalse(task.is_running)

    def test_time_accumulates_over_sessions_and_includes_running_session(self):
        self.mgr.add("A")
        self.mgr.start_timer(1)
        self.clock.advance(minutes=10)
        self.mgr.stop_timer(1)
        self.mgr.start_timer(1)
        self.clock.advance(minutes=5)
        self.assertEqual(self.mgr.get(1).total_seconds(self.clock()), 900)

    def test_double_start_and_stop_without_start_fail(self):
        self.mgr.add("A")
        with self.assertRaises(TimerError):
            self.mgr.stop_timer(1)
        self.mgr.start_timer(1)
        with self.assertRaises(TimerError):
            self.mgr.start_timer(1)

    def test_only_one_timer_may_run(self):
        self.mgr.add("A")
        self.mgr.add("B")
        self.mgr.start_timer(1)
        with self.assertRaises(TimerError):
            self.mgr.start_timer(2)

    def test_stop_without_id_stops_active_task(self):
        self.mgr.add("A")
        self.mgr.start_timer(1)
        task, _ = self.mgr.stop_timer()
        self.assertEqual(task.id, 1)
        with self.assertRaises(TimerError):
            self.mgr.stop_timer()

    def test_reopening_a_task_as_todo_stops_the_timer(self):
        self.mgr.add("A")
        self.mgr.start_timer(1)
        self.clock.advance(minutes=2)
        task = self.mgr.update(1, status="todo")
        self.assertFalse(task.is_running)
        self.assertEqual(task.total_seconds(), 120)

    def test_review_may_keep_a_running_timer(self):
        self.mgr.add("A")
        self.mgr.start_timer(1)
        self.assertTrue(self.mgr.update(1, status="review").is_running)

    def test_marking_done_stops_timer_and_done_task_cannot_start(self):
        self.mgr.add("A")
        self.mgr.start_timer(1)
        self.clock.advance(minutes=1)
        task = self.mgr.update(1, status="done")
        self.assertFalse(task.is_running)
        self.assertEqual(task.total_seconds(), 60)
        with self.assertRaises(TimerError):
            self.mgr.start_timer(1)


class ContextTests(CoreTestCase):
    def test_save_and_get_context(self):
        self.mgr.add("A")
        self.mgr.save_context(1, ["auth.py"], "check token expiry", "https://example.org")
        ctx = self.mgr.get_context(1)
        self.assertEqual((ctx.files, ctx.notes, ctx.url),
                         (["auth.py"], "check token expiry", "https://example.org"))

    def test_empty_snapshot_and_missing_snapshot_are_errors(self):
        self.mgr.add("A")
        with self.assertRaises(ValidationError):
            self.mgr.save_context(1)
        with self.assertRaises(ValidationError):
            self.mgr.get_context(1)


class SwitchTests(CoreTestCase):
    def test_switch_pauses_active_task_saves_context_and_resumes_target(self):
        self.mgr.add("Endpoint")
        self.mgr.add("Review PR")
        self.mgr.start_timer(1)
        self.clock.advance(minutes=30)
        saves_before = self.repo.saves
        result = self.mgr.switch_to(2, ["router.py"], "bug in token validation")
        self.assertEqual(result.paused.id, 1)
        self.assertEqual(result.paused_seconds, 1800)
        self.assertEqual(result.paused.context.notes, "bug in token validation")
        self.assertTrue(result.resumed.is_running)
        self.assertEqual(self.mgr.active_task().id, 2)
        self.assertEqual(self.repo.saves, saves_before + 1)  # one atomic save

    def test_switch_without_active_task_just_starts_target(self):
        self.mgr.add("A")
        result = self.mgr.switch_to(1)
        self.assertIsNone(result.paused)
        self.assertTrue(result.resumed.is_running)

    def test_switch_without_note_keeps_older_context(self):
        self.mgr.add("A")
        self.mgr.add("B")
        self.mgr.save_context(1, notes="earlier note")
        self.mgr.start_timer(1)
        self.mgr.switch_to(2)
        self.assertEqual(self.mgr.get_context(1).notes, "earlier note")

    def test_switch_to_active_or_done_task_fails(self):
        self.mgr.add("A")
        self.mgr.add("B")
        self.mgr.update(2, status="done")
        self.mgr.start_timer(1)
        with self.assertRaises(TimerError):
            self.mgr.switch_to(1)
        with self.assertRaises(TimerError):
            self.mgr.switch_to(2)
        self.assertEqual(self.mgr.active_task().id, 1)


if __name__ == "__main__":
    unittest.main()
