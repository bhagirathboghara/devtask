"""Domain model: Task and its value objects."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from devtask.core.errors import TimerError, ValidationError

MAX_TITLE_LENGTH = 120


class Status(Enum):
    """Workflow states of a task."""
    TODO = "todo"
    IN_PROGRESS = "in-progress"
    REVIEW = "review"
    DONE = "done"

    @classmethod
    def values(cls) -> List[str]:
        return [s.value for s in cls]


class Priority(Enum):
    """Priority levels; ``rank`` defines the sort order (0 = most urgent)."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

    @property
    def rank(self) -> int:
        return list(Priority).index(self)

    @classmethod
    def values(cls) -> List[str]:
        return [p.value for p in cls]


def utc_now() -> datetime:
    """Default clock: timezone-aware current time in UTC."""
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class TimeEntry:
    """One closed working session on a task."""
    start: datetime
    end: datetime

    @property
    def seconds(self) -> int:
        return max(0, int((self.end - self.start).total_seconds()))

    def to_dict(self) -> Dict[str, str]:
        return {"start": self.start.isoformat(), "end": self.end.isoformat()}

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "TimeEntry":
        return cls(datetime.fromisoformat(data["start"]),
                   datetime.fromisoformat(data["end"]))


@dataclass(frozen=True)
class ContextSnapshot:
    """The working context a developer saves before leaving a task."""
    saved_at: datetime
    files: List[str] = field(default_factory=list)
    notes: str = ""
    url: str = ""

    def is_empty(self) -> bool:
        return not (self.files or self.notes or self.url)

    def to_dict(self) -> Dict[str, Any]:
        return {"saved_at": self.saved_at.isoformat(), "files": list(self.files),
                "notes": self.notes, "url": self.url}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ContextSnapshot":
        return cls(datetime.fromisoformat(data["saved_at"]),
                   list(data.get("files", [])), data.get("notes", ""),
                   data.get("url", ""))


@dataclass
class Task:
    """A unit of developer work with status, time log and context."""
    id: int
    title: str
    description: str = ""
    status: Status = Status.TODO
    priority: Priority = Priority.MEDIUM
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    time_log: List[TimeEntry] = field(default_factory=list)
    active_timer: Optional[datetime] = None
    context: Optional[ContextSnapshot] = None

    def __post_init__(self) -> None:
        self.title = self.validate_title(self.title)

    # -- validation -----------------------------------------------------
    @staticmethod
    def validate_title(title: str) -> str:
        title = (title or "").strip()
        if not title:
            raise ValidationError("The task title must not be empty.")
        if len(title) > MAX_TITLE_LENGTH:
            raise ValidationError(
                f"The task title must not exceed {MAX_TITLE_LENGTH} characters.")
        return title

    # -- behaviour ------------------------------------------------------
    @property
    def is_running(self) -> bool:
        return self.active_timer is not None

    def start_timer(self, now: datetime) -> None:
        if self.is_running:
            raise TimerError(f"Timer already running on task #{self.id}.")
        if self.status is Status.DONE:
            raise TimerError(f"Task #{self.id} is done; reopen it first.")
        self.active_timer = now
        if self.status is Status.TODO:
            self.status = Status.IN_PROGRESS
        self.updated_at = now

    def stop_timer(self, now: datetime) -> int:
        """Close the running session and return its length in seconds."""
        if not self.is_running:
            raise TimerError(f"No active timer on task #{self.id}.")
        entry = TimeEntry(self.active_timer, now)
        self.time_log.append(entry)
        self.active_timer = None
        self.updated_at = now
        return entry.seconds

    def total_seconds(self, now: Optional[datetime] = None) -> int:
        """Logged time plus the running session, if any."""
        total = sum(entry.seconds for entry in self.time_log)
        if self.is_running and now is not None:
            total += max(0, int((now - self.active_timer).total_seconds()))
        return total

    def change_status(self, status: Status, now: datetime) -> None:
        """Change the status, closing the running session where the state
        machine forbids one. Only in-progress and review may carry a timer."""
        if status in (Status.DONE, Status.TODO) and self.is_running:
            self.stop_timer(now)
        self.status = status
        self.updated_at = now

    def save_context(self, snapshot: ContextSnapshot) -> None:
        self.context = snapshot
        self.updated_at = snapshot.saved_at

    # -- serialisation --------------------------------------------------
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status.value,
            "priority": self.priority.value,
            "tags": list(self.tags),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "time_log": [entry.to_dict() for entry in self.time_log],
            "active_timer": self.active_timer.isoformat() if self.active_timer else None,
            "context_snapshot": self.context.to_dict() if self.context else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Task":
        timer = data.get("active_timer")
        snapshot = data.get("context_snapshot")
        return cls(
            id=int(data["id"]),
            title=data["title"],
            description=data.get("description", ""),
            status=Status(data.get("status", "todo")),
            priority=Priority(data.get("priority", "medium")),
            tags=list(data.get("tags", [])),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            time_log=[TimeEntry.from_dict(e) for e in data.get("time_log", [])],
            active_timer=datetime.fromisoformat(timer) if timer else None,
            context=ContextSnapshot.from_dict(snapshot) if snapshot else None,
        )


@dataclass
class TaskCollection:
    """Aggregate that is loaded and saved as one unit."""
    tasks: List[Task] = field(default_factory=list)
    next_id: int = 1
