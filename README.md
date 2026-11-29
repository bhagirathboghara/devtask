# DevTask

A developer-centric command-line task manager with time tracking and context
snapshots. Prototype for the IU course DLBCSPSE01 - Project: Software Engineering.

## Requirements

Python 3.8 or later. No third-party packages.

## Usage

Run from this folder:

```
python3 -m devtask add "Implement REST endpoint /orders" -p high -t backend api
python3 -m devtask start 1
python3 -m devtask switch 2 -f auth.py router.py -n "Bug likely in token validation"
python3 -m devtask switch 1        # pauses task 2, resumes task 1, shows its context
python3 -m devtask stop
python3 -m devtask list --focus
python3 -m devtask export > tasks.md
python3 -m devtask --help
```

| Command | Purpose |
|---|---|
| `add <title> [-d text] [-p priority] [-t tag ...]` | Create a task |
| `list [-s status] [-p priority] [-t tag] [-v] [--focus]` | List and filter tasks |
| `update <id> [--title] [--description] [--status] [--priority] [--tags]` | Change a task |
| `delete <id>` | Remove a task |
| `start <id>` / `stop [id]` | Time tracking (one running timer at a time) |
| `switch <id> [-f file ...] [-n note] [-u url]` | Pause the active task, save its context, resume another |
| `ctx-save <id> [-f file ...] [-n note] [-u url]` / `ctx-get <id>` | Save / show a context snapshot |
| `export` | Print all tasks as Markdown |

Data is stored in `~/.devtask/tasks.json` (override the folder with the
`DEVTASK_HOME` environment variable). Files written by the first prototype
(`devtask.py`) are read without conversion.

## Structure

```
devtask/core      domain model (Task, TimeEntry, ContextSnapshot), TaskManager, TaskRepository interface
devtask/storage   JsonTaskRepository (atomic, user-only JSON file)
devtask/cli       CommandParser, DisplayManager, DevTaskApp (dispatcher)
tests/            unit tests (unittest)
docs/diagrams/    UML diagram sources and images, gen_diagrams.py
benchmark.py      measures command run time (NFR-01)
```

## Tests and benchmark

```
python3 -m unittest discover -s tests -t .
python3 benchmark.py 1000 20
```
