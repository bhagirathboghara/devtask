"""DevTaskApp: composition root and command dispatcher."""
import argparse
import sys
from typing import Callable, Dict, List, Optional

from devtask.cli.display import DisplayManager, format_duration
from devtask.cli.parser import CommandParser
from devtask.core.errors import DevTaskError
from devtask.core.manager import TaskManager
from devtask.core.ports import TaskRepository
from devtask.storage import JsonTaskRepository

EXIT_OK = 0
EXIT_ERROR = 1

Handler = Callable[[argparse.Namespace], None]


class DevTaskApp:
    """Wires the three subsystems together and dispatches one command.

    New commands are added by registering one more handler in ``_handlers``
    (dispatch table); the dispatcher itself does not change.
    """

    def __init__(self, repository: Optional[TaskRepository] = None,
                 display: Optional[DisplayManager] = None):
        self._repository = repository or JsonTaskRepository()
        self.display = display or DisplayManager()
        self.parser = CommandParser()
        self.manager: Optional[TaskManager] = None
        self._handlers: Dict[str, Handler] = {
            "add": self._add, "list": self._list, "update": self._update,
            "delete": self._delete, "start": self._start, "stop": self._stop,
            "switch": self._switch, "ctx-save": self._ctx_save,
            "ctx-get": self._ctx_get, "export": self._export,
        }

    def run(self, argv: Optional[List[str]] = None) -> int:
        args = self.parser.parse(argv)
        if not args.command:
            self.parser.print_help()
            return EXIT_OK
        try:
            self.manager = TaskManager(self._repository)
            self._handlers[args.command](args)
        except DevTaskError as exc:
            self.display.error(str(exc))
            return EXIT_ERROR
        return EXIT_OK

    # -- handlers -------------------------------------------------------
    def _add(self, args: argparse.Namespace) -> None:
        task = self.manager.add(args.title, args.description, args.priority,
                                args.tags)
        self.display.success(f"Created task #{task.id}: {task.title}")

    def _list(self, args: argparse.Namespace) -> None:
        tasks = self.manager.list_tasks(args.status, args.priority, args.tag,
                                        args.focus)
        title = "Focus Mode" if args.focus else "All Tasks"
        self.display.task_list(tasks, self.manager.now(), title, args.verbose)

    def _update(self, args: argparse.Namespace) -> None:
        task = self.manager.update(args.id, args.title, args.description,
                                   args.status, args.priority, args.tags)
        self.display.success(f"Updated task #{task.id}")

    def _delete(self, args: argparse.Namespace) -> None:
        task = self.manager.delete(args.id)
        self.display.success(f"Deleted task #{task.id}: {task.title}")

    def _start(self, args: argparse.Namespace) -> None:
        task = self.manager.start_timer(args.id)
        self.display.success(f"Timer started on task #{task.id}: {task.title}")
        if task.context:
            self.display.context(task.context)

    def _stop(self, args: argparse.Namespace) -> None:
        task, seconds = self.manager.stop_timer(args.id)
        self.display.success(
            f"Timer stopped on task #{task.id}. Session: "
            f"{format_duration(seconds)}  Total: "
            f"{format_duration(task.total_seconds())}")

    def _switch(self, args: argparse.Namespace) -> None:
        result = self.manager.switch_to(args.id, args.files, args.notes,
                                        args.url)
        if result.paused:
            saved = " (context saved)" if (args.files or args.notes
                                           or args.url) else ""
            self.display.success(
                f"Paused task #{result.paused.id} after "
                f"{format_duration(result.paused_seconds)}{saved}")
        task = result.resumed
        self.display.success(f"Now working on task #{task.id}: {task.title}")
        if task.context:
            self.display.context(task.context)

    def _ctx_save(self, args: argparse.Namespace) -> None:
        task = self.manager.save_context(args.id, args.files, args.notes,
                                         args.url)
        self.display.success(f"Context snapshot saved to task #{task.id}")

    def _ctx_get(self, args: argparse.Namespace) -> None:
        self.display.line()
        self.display.context(self.manager.get_context(args.id))
        self.display.line()

    def _export(self, args: argparse.Namespace) -> None:
        self.display.markdown(self.manager.list_tasks(), self.manager.now())


def main(argv: Optional[List[str]] = None) -> int:
    return DevTaskApp().run(argv)


if __name__ == "__main__":
    sys.exit(main())
