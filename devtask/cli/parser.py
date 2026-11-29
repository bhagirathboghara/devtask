"""CommandParser: defines the command-line grammar of DevTask."""
import argparse
from typing import List, Optional

from devtask import __version__
from devtask.core.models import Priority, Status


class CommandParser:
    """Wraps argparse and declares every sub-command and its options."""

    def __init__(self) -> None:
        self._parser = self._build()

    def parse(self, argv: Optional[List[str]] = None) -> argparse.Namespace:
        return self._parser.parse_args(argv)

    def print_help(self) -> None:
        self._parser.print_help()

    @staticmethod
    def _build() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            prog="devtask",
            description="DevTask - CLI task management for software developers")
        parser.add_argument("--version", action="version",
                            version=f"devtask {__version__}")
        sub = parser.add_subparsers(dest="command", metavar="COMMAND")

        p = sub.add_parser("add", help="Add a new task")
        p.add_argument("title")
        p.add_argument("-d", "--description", default="")
        p.add_argument("-p", "--priority", default="medium",
                       choices=Priority.values())
        p.add_argument("-t", "--tags", nargs="*", default=[])

        p = sub.add_parser("list", help="List tasks")
        p.add_argument("-s", "--status", choices=Status.values())
        p.add_argument("-p", "--priority", choices=Priority.values())
        p.add_argument("-t", "--tag")
        p.add_argument("-v", "--verbose", action="store_true")
        p.add_argument("--focus", action="store_true",
                       help="Only active tasks and open tasks touched today")

        p = sub.add_parser("update", help="Update a task")
        p.add_argument("id", type=int)
        p.add_argument("--title")
        p.add_argument("--description")
        p.add_argument("--status", choices=Status.values())
        p.add_argument("--priority", choices=Priority.values())
        p.add_argument("--tags", nargs="*")

        p = sub.add_parser("delete", help="Delete a task")
        p.add_argument("id", type=int)

        p = sub.add_parser("start", help="Start time tracking on a task")
        p.add_argument("id", type=int)

        p = sub.add_parser("stop", help="Stop time tracking")
        p.add_argument("id", type=int, nargs="?",
                       help="Task ID (default: the active task)")

        p = sub.add_parser(
            "switch", help="Pause the active task, save its context and "
                           "resume another task")
        p.add_argument("id", type=int, help="Task to resume")
        CommandParser._context_options(p)

        p = sub.add_parser("ctx-save", help="Save a context snapshot")
        p.add_argument("id", type=int)
        CommandParser._context_options(p)

        p = sub.add_parser("ctx-get", help="Show the saved context snapshot")
        p.add_argument("id", type=int)

        sub.add_parser("export", help="Export all tasks as Markdown (stdout)")
        return parser

    @staticmethod
    def _context_options(p: argparse.ArgumentParser) -> None:
        p.add_argument("-f", "--files", nargs="*", default=[],
                       help="Relevant file paths")
        p.add_argument("-n", "--notes", default="",
                       help="Note about the current state of work")
        p.add_argument("-u", "--url", default="",
                       help="Relevant URL (documentation, pull request, issue)")
