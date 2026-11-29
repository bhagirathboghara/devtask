"""TaskManager: the application service that implements all use cases."""
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Iterable, List, Optional

from devtask.core.errors import TaskNotFoundError, TimerError, ValidationError
from devtask.core.models import (ContextSnapshot, Priority, Status, Task,
                                 utc_now)
from devtask.core.ports import TaskRepository

Clock = Callable[[], datetime]


@dataclass(frozen=True)
class SwitchResult:
    """Outcome of a task switch."""
    paused: Optional[Task]
    paused_seconds: int
    resumed: Task


class TaskManager:
    """Facade of the core package used by the presentation layer."""

    def __init__(self, repository: TaskRepository, clock: Clock = utc_now):
        self._repository = repository
        self._clock = clock
        self._collection = repository.load()

    # -- helpers --------------------------------------------------------
    def _save(self) -> None:
        self._repository.save(self._collection)

    def now(self) -> datetime:
        return self._clock()

    def get(self, task_id: int) -> Task:
        for task in self._collection.tasks:
            if task.id == task_id:
                return task
        raise TaskNotFoundError(task_id)

    def active_task(self) -> Optional[Task]:
        """The task whose timer is running (at most one)."""
        for task in self._collection.tasks:
            if task.is_running:
                return task
        return None

    @staticmethod
    def _parse_status(value: str) -> Status:
        try:
            return Status(value)
        except ValueError:
            raise ValidationError(
                "Invalid status. Choose from: " + ", ".join(Status.values()))

    @staticmethod
    def _parse_priority(value: str) -> Priority:
        try:
            return Priority(value)
        except ValueError:
            raise ValidationError(
                "Invalid priority. Choose from: " + ", ".join(Priority.values()))

    @staticmethod
    def _clean_tags(tags: Optional[Iterable[str]]) -> List[str]:
        cleaned: List[str] = []
        for tag in tags or []:
            tag = tag.strip().lower()
            if tag and tag not in cleaned:
                cleaned.append(tag)
        return cleaned

    # -- task lifecycle (UC-01) -----------------------------------------
    def add(self, title: str, description: str = "", priority: str = "medium",
            tags: Optional[Iterable[str]] = None) -> Task:
        now = self.now()
        task = Task(id=self._collection.next_id, title=title,
                    description=description.strip(),
                    priority=self._parse_priority(priority),
                    tags=self._clean_tags(tags), created_at=now, updated_at=now)
        self._collection.next_id += 1
        self._collection.tasks.append(task)
        self._save()
        return task

    def list_tasks(self, status: Optional[str] = None,
                   priority: Optional[str] = None, tag: Optional[str] = None,
                   focus: bool = False) -> List[Task]:
        """Return tasks filtered and sorted (open first, then by priority)."""
        tasks = list(self._collection.tasks)
        if focus:
            tasks = [t for t in tasks if self._in_focus(t)]
        if status:
            wanted = self._parse_status(status)
            tasks = [t for t in tasks if t.status is wanted]
        if priority:
            wanted_priority = self._parse_priority(priority)
            tasks = [t for t in tasks if t.priority is wanted_priority]
        if tag:
            tasks = [t for t in tasks if tag.strip().lower() in t.tags]
        return sorted(tasks, key=lambda t: (t.status is Status.DONE,
                                            t.priority.rank, t.id))

    def _in_focus(self, task: Task) -> bool:
        """Focus Mode (UC-05): active work, or open tasks touched today."""
        if task.is_running or task.status in (Status.IN_PROGRESS, Status.REVIEW):
            return True
        if task.status is Status.DONE:
            return False
        today = self.now().astimezone().date()
        return task.updated_at.astimezone().date() == today

    def update(self, task_id: int, title: Optional[str] = None,
               description: Optional[str] = None, status: Optional[str] = None,
               priority: Optional[str] = None,
               tags: Optional[Iterable[str]] = None) -> Task:
        task = self.get(task_id)
        now = self.now()
        if title is not None:
            task.title = Task.validate_title(title)
        if description is not None:
            task.description = description.strip()
        if priority is not None:
            task.priority = self._parse_priority(priority)
        if tags is not None:
            task.tags = self._clean_tags(tags)
        if status is not None:
            task.change_status(self._parse_status(status), now)
        task.updated_at = now
        self._save()
        return task

    def delete(self, task_id: int) -> Task:
        task = self.get(task_id)
        self._collection.tasks.remove(task)
        self._save()
        return task

    # -- time tracking (UC-02) ------------------------------------------
    def start_timer(self, task_id: int) -> Task:
        task = self.get(task_id)
        running = self.active_task()
        if running is not None and running is not task:
            raise TimerError(
                f"Timer is running on task #{running.id}. Stop it first or use "
                f"'switch {task_id}' to pause it and save its context.")
        task.start_timer(self.now())
        self._save()
        return task

    def stop_timer(self, task_id: Optional[int] = None) -> "tuple[Task, int]":
        """Stop the timer of the given task, or of the active task."""
        task = self.get(task_id) if task_id is not None else self.active_task()
        if task is None:
            raise TimerError("No timer is running.")
        seconds = task.stop_timer(self.now())
        self._save()
        return task, seconds

    # -- context snapshot (UC-03, UC-04) --------------------------------
    def save_context(self, task_id: int, files: Optional[Iterable[str]] = None,
                     notes: str = "", url: str = "") -> Task:
        task = self.get(task_id)
        snapshot = ContextSnapshot(self.now(), list(files or []), notes.strip(),
                                   url.strip())
        if snapshot.is_empty():
            raise ValidationError(
                "A context snapshot needs at least one file, a note or a URL.")
        task.save_context(snapshot)
        self._save()
        return task

    def get_context(self, task_id: int) -> ContextSnapshot:
        task = self.get(task_id)
        if task.context is None:
            raise ValidationError(
                f"No context snapshot saved for task #{task_id}.")
        return task.context

    # -- task switch (UC-07) --------------------------------------------
    def switch_to(self, task_id: int, files: Optional[Iterable[str]] = None,
                  notes: str = "", url: str = "") -> SwitchResult:
        """Pause the active task, keep its context, and resume another task.

        The whole switch is persisted with a single save, so the stored
        state never contains two running timers.
        """
        target = self.get(task_id)
        if target.status is Status.DONE:
            raise TimerError(f"Task #{task_id} is done; reopen it first.")
        now = self.now()
        paused = self.active_task()
        paused_seconds = 0
        if paused is target:
            raise TimerError(f"Task #{task_id} is already the active task.")
        if paused is not None:
            paused_seconds = paused.stop_timer(now)
            snapshot = ContextSnapshot(now, list(files or []), notes.strip(),
                                       url.strip())
            if not snapshot.is_empty():
                paused.save_context(snapshot)
        target.start_timer(now)
        self._save()
        return SwitchResult(paused, paused_seconds, target)
