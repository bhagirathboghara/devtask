"""Measures NFR-01: every command shall complete within 200 ms.

Usage:  python3 benchmark.py [number_of_tasks] [runs]

Each command is started as a separate process (as a user would do), against
a temporary data directory that holds the given number of tasks.
"""
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from devtask.core import TaskManager
from devtask.storage import JsonTaskRepository

COMMANDS = [
    ["list"], ["list", "--focus"], ["add", "Benchmark task"],
    ["switch", "1", "-n", "note"], ["switch", "2", "-n", "note"],
    ["ctx-get", "1"], ["export"],
]


def main() -> None:
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    runs = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    with tempfile.TemporaryDirectory() as home:
        mgr = TaskManager(JsonTaskRepository(Path(home) / "tasks.json"))
        for i in range(count):
            mgr.add(f"Task {i + 1}", "generated", "medium", ["bench"])
        mgr.save_context(1, ["a.py"], "seed", "")
        env = dict(os.environ, DEVTASK_HOME=home)
        print(f"{count} tasks, {runs} runs per command, Python "
              f"{sys.version.split()[0]}")
        print(f"{'command':<22}{'median ms':>10}{'max ms':>10}")
        for command in COMMANDS:
            times = []
            for _ in range(runs):
                start = time.perf_counter()
                subprocess.run([sys.executable, "-m", "devtask", *command],
                               env=env, stdout=subprocess.DEVNULL, check=False)
                times.append((time.perf_counter() - start) * 1000)
            print(f"{' '.join(command[:2]):<22}{statistics.median(times):>10.1f}"
                  f"{max(times):>10.1f}")


if __name__ == "__main__":
    main()
