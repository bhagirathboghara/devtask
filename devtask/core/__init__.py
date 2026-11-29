"""Core package: domain model and business logic. Contains no I/O."""
from devtask.core.errors import (DevTaskError, StorageError, TaskNotFoundError,
                                 TimerError, ValidationError)
from devtask.core.manager import SwitchResult, TaskManager
from devtask.core.models import (ContextSnapshot, Priority, Status, Task,
                                 TaskCollection, TimeEntry)
from devtask.core.ports import TaskRepository

__all__ = [
    "ContextSnapshot", "DevTaskError", "Priority", "Status", "StorageError",
    "SwitchResult", "Task", "TaskCollection", "TaskManager",
    "TaskNotFoundError", "TaskRepository", "TimeEntry", "TimerError",
    "ValidationError",
]
