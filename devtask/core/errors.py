"""Exception hierarchy of DevTask.

All expected failures derive from DevTaskError so that the CLI layer can
translate them into a readable message and a non-zero exit code.
"""


class DevTaskError(Exception):
    """Base class for all expected DevTask failures."""


class ValidationError(DevTaskError):
    """User input violates a domain rule (e.g. empty title)."""


class TaskNotFoundError(DevTaskError):
    """No task exists with the requested identifier."""

    def __init__(self, task_id: int):
        super().__init__(f"Task #{task_id} not found.")
        self.task_id = task_id


class TimerError(DevTaskError):
    """A timer operation is not allowed in the current state."""


class StorageError(DevTaskError):
    """The task file cannot be read or written."""
