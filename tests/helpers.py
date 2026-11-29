"""Test doubles shared by the test modules."""
from datetime import datetime, timedelta, timezone

from devtask.core.models import TaskCollection
from devtask.core.ports import TaskRepository


class InMemoryRepository(TaskRepository):
    """Repository stub: keeps the collection in memory and counts saves."""

    def __init__(self):
        self.collection = TaskCollection()
        self.saves = 0

    def load(self):
        return self.collection

    def save(self, collection):
        self.collection = collection
        self.saves += 1


class FakeClock:
    """Deterministic clock that tests advance explicitly."""

    def __init__(self):
        self.current = datetime(2026, 11, 2, 9, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.current

    def advance(self, **kwargs):
        self.current += timedelta(**kwargs)
