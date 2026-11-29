"""JSON file implementation of the TaskRepository interface."""
import json
import os
import tempfile
from pathlib import Path
from typing import Optional

from devtask.core.errors import StorageError
from devtask.core.models import Task, TaskCollection
from devtask.core.ports import TaskRepository

SCHEMA_VERSION = 2
ENV_HOME = "DEVTASK_HOME"


def default_data_file() -> Path:
    """``$DEVTASK_HOME/tasks.json`` or ``~/.devtask/tasks.json``."""
    base = os.environ.get(ENV_HOME)
    directory = Path(base) if base else Path.home() / ".devtask"
    return directory / "tasks.json"


class JsonTaskRepository(TaskRepository):
    """Stores the whole collection in one human-readable JSON document.

    Writes are atomic (temporary file + rename), so an interrupted write
    cannot leave a half-written task file behind. On POSIX systems the
    directory and the file are restricted to the owning user.
    """

    def __init__(self, path: Optional[Path] = None):
        self.path = Path(path) if path else default_data_file()

    def load(self) -> TaskCollection:
        if not self.path.exists():
            return TaskCollection()
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                raw = json.load(handle)
            tasks = [Task.from_dict(item) for item in raw.get("tasks", [])]
            next_id = int(raw.get("next_id", 1))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise StorageError(
                f"The task file {self.path} cannot be read ({exc}). "
                "Repair or remove the file and try again.") from exc
        identifiers = [task.id for task in tasks]
        if len(set(identifiers)) != len(identifiers):
            raise StorageError(
                f"The task file {self.path} contains more than one task with "
                "the same identifier. Repair the file and try again.")
        highest = max(identifiers, default=0)
        return TaskCollection(tasks, max(highest + 1, next_id))

    def save(self, collection: TaskCollection) -> None:
        document = {
            "schema_version": SCHEMA_VERSION,
            "next_id": collection.next_id,
            "tasks": [task.to_dict() for task in collection.tasks],
        }
        directory = self.path.parent
        try:
            directory.mkdir(parents=True, exist_ok=True)
            self._restrict(directory, 0o700)
            fd, tmp_name = tempfile.mkstemp(dir=str(directory), suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump(document, handle, indent=2, ensure_ascii=False)
                self._restrict(Path(tmp_name), 0o600)
                os.replace(tmp_name, self.path)
            except BaseException:
                if os.path.exists(tmp_name):
                    os.unlink(tmp_name)
                raise
        except OSError as exc:
            raise StorageError(
                f"The task file {self.path} cannot be written ({exc}).") from exc

    @staticmethod
    def _restrict(path: Path, mode: int) -> None:
        if os.name == "posix":
            os.chmod(path, mode)
