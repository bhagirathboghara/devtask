"""Interfaces the core requires from the outside world (dependency inversion)."""
from abc import ABC, abstractmethod

from devtask.core.models import TaskCollection


class TaskRepository(ABC):
    """Persistence interface; implemented by the storage package."""

    @abstractmethod
    def load(self) -> TaskCollection:
        """Return the stored collection (empty on first use)."""

    @abstractmethod
    def save(self, collection: TaskCollection) -> None:
        """Persist the complete collection."""
