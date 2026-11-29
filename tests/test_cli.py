"""Tests for the CLI package: parsing, output and exit codes."""
import contextlib
import io
import unittest

from devtask.cli.app import EXIT_ERROR, EXIT_OK, DevTaskApp
from devtask.cli.display import DisplayManager, format_duration
from tests.helpers import InMemoryRepository


class CliTests(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryRepository()

    def run_cli(self, *argv, color=False):
        out = io.StringIO()
        app = DevTaskApp(self.repo, DisplayManager(out, use_color=color))
        code = app.run(list(argv))
        return code, out.getvalue()

    def test_add_and_list(self):
        code, out = self.run_cli("add", "Refactor auth", "-p", "high", "-t", "backend")
        self.assertEqual(code, EXIT_OK)
        self.assertIn("Created task #1", out)
        _, out = self.run_cli("list")
        self.assertIn("Refactor auth", out)
        self.assertIn("HIGH", out)
        self.assertIn("[backend]", out)

    def test_errors_return_exit_code_1(self):
        for argv in (("add", ""), ("delete", "5"), ("stop",), ("ctx-get", "1")):
            code, out = self.run_cli(*argv)
            self.assertEqual(code, EXIT_ERROR, argv)
            self.assertIn("[error]", out)

    def test_invalid_choice_is_rejected_by_parser(self):
        # argparse reports the error on stderr and exits; capture it so the
        # test output stays clean.
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as ctx:
            self.run_cli("add", "A", "-p", "urgent")
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("invalid choice", err.getvalue())

    def test_switch_shows_saved_context_of_resumed_task(self):
        self.run_cli("add", "Endpoint")
        self.run_cli("add", "Review")
        self.run_cli("start", "1")
        _, out = self.run_cli("switch", "2", "-n", "bug in middleware", "-f", "auth.py")
        self.assertIn("Paused task #1", out)
        self.assertIn("context saved", out)
        _, out = self.run_cli("switch", "1")
        self.assertIn("Now working on task #1", out)
        self.assertIn("bug in middleware", out)
        self.assertIn("auth.py", out)

    def test_no_escape_codes_without_color(self):
        self.run_cli("add", "A")
        _, out = self.run_cli("list")
        self.assertNotIn("\033[", out)
        _, out = self.run_cli("list", color=True)
        self.assertIn("\033[", out)

    def test_export_is_markdown(self):
        self.run_cli("add", "A", "-t", "x")
        self.run_cli("ctx-save", "1", "-n", "remember this")
        _, out = self.run_cli("export")
        self.assertTrue(out.startswith("# DevTask Export"))
        self.assertIn("## [1] A", out)
        self.assertIn("**Context notes:** remember this", out)

    def test_format_duration(self):
        self.assertEqual(format_duration(59), "59s")
        self.assertEqual(format_duration(2538), "42m 18s")
        self.assertEqual(format_duration(3725), "1h 02m")


if __name__ == "__main__":
    unittest.main()
