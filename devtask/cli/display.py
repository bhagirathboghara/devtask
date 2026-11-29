"""DisplayManager: formats domain objects for the terminal."""
import os
import sys
from datetime import datetime
from typing import Iterable, Optional, TextIO

from devtask.core.models import ContextSnapshot, Priority, Status, Task

RESET = "\033[0m"
BOLD = "\033[1m"
PRIORITY_COLOR = {
    Priority.LOW: "\033[36m", Priority.MEDIUM: "\033[33m",
    Priority.HIGH: "\033[35m", Priority.CRITICAL: "\033[31m",
}
STATUS_COLOR = {
    Status.TODO: "\033[90m", Status.IN_PROGRESS: "\033[34m",
    Status.REVIEW: "\033[33m", Status.DONE: "\033[32m",
}


def format_duration(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}s"
    minutes, secs = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h {minutes:02d}m"
    return f"{minutes}m {secs:02d}s"


class DisplayManager:
    """All terminal output goes through this class.

    Colour is used only on an interactive terminal and is disabled when the
    NO_COLOR environment variable is set or output is redirected.
    """

    def __init__(self, stream: Optional[TextIO] = None,
                 use_color: Optional[bool] = None):
        self.stream = stream or sys.stdout
        if use_color is None:
            use_color = (hasattr(self.stream, "isatty") and self.stream.isatty()
                         and "NO_COLOR" not in os.environ)
        self.use_color = use_color

    # -- primitives -----------------------------------------------------
    def _paint(self, text: str, code: str) -> str:
        return f"{code}{text}{RESET}" if self.use_color and code else text

    def line(self, text: str = "") -> None:
        print(text, file=self.stream)

    def success(self, text: str) -> None:
        self.line(f"  [ok] {text}")

    def error(self, text: str) -> None:
        self.line(f"  [error] {text}")

    # -- tasks ----------------------------------------------------------
    def task_row(self, task: Task, now: datetime, verbose: bool = False) -> None:
        number = self._paint(f"#{task.id:>3}", BOLD)
        status = self._paint(f"[{task.status.value:>11}]",
                             STATUS_COLOR[task.status])
        priority = self._paint(f"{task.priority.value.upper():<8}",
                               PRIORITY_COLOR[task.priority])
        extras = ""
        if task.tags:
            extras += "  [" + ", ".join(task.tags) + "]"
        seconds = task.total_seconds(now)
        if seconds or task.is_running:
            extras += f"  time {format_duration(seconds)}"
        if task.is_running:
            extras += " (running)"
        if task.context:
            extras += "  +ctx"
        self.line(f"  {number}  {status}  {priority}  {task.title}{extras}")
        if verbose:
            if task.description:
                self.line(f"        Description : {task.description}")
            self.line(f"        Created     : {task.created_at.date().isoformat()}")
            if task.context:
                self.context(task.context, indent="        ")

    def task_list(self, tasks: Iterable[Task], now: datetime, title: str,
                  verbose: bool = False) -> None:
        tasks = list(tasks)
        self.line()
        self.line("  " + self._paint(f"DevTask - {title}", BOLD))
        self.line()
        if not tasks:
            self.line("  (no tasks)")
        for task in tasks:
            self.task_row(task, now, verbose)
        self.line()

    def context(self, snapshot: ContextSnapshot, indent: str = "    ") -> None:
        self.line(f"{indent}Context saved {snapshot.saved_at.date().isoformat()}")
        if snapshot.files:
            self.line(f"{indent}  Files : {', '.join(snapshot.files)}")
        if snapshot.notes:
            self.line(f"{indent}  Notes : {snapshot.notes}")
        if snapshot.url:
            self.line(f"{indent}  URL   : {snapshot.url}")

    def markdown(self, tasks: Iterable[Task], now: datetime) -> None:
        self.line("# DevTask Export")
        self.line()
        for task in tasks:
            self.line(f"## [{task.id}] {task.title}")
            self.line(f"- **Status:** {task.status.value}")
            self.line(f"- **Priority:** {task.priority.value}")
            self.line(f"- **Tags:** {', '.join(task.tags) or 'none'}")
            self.line(f"- **Time:** {format_duration(task.total_seconds(now))}")
            if task.description:
                self.line(f"- **Description:** {task.description}")
            if task.context:
                ctx = task.context
                if ctx.files:
                    self.line(f"- **Context files:** {', '.join(ctx.files)}")
                if ctx.notes:
                    self.line(f"- **Context notes:** {ctx.notes}")
                if ctx.url:
                    self.line(f"- **Context URL:** {ctx.url}")
            self.line()
