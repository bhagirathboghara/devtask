"""Generates all UML diagrams of the DevTask report.

Requires Graphviz (dot), Mermaid CLI (mmdc) and matplotlib.
Usage: python3 gen_diagrams.py
"""
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch, Rectangle

HERE = Path(__file__).parent
FONT = "Liberation Sans"
HEAD = (f'graph [fontname="{FONT}", fontsize=11, dpi=220, bgcolor="white", pad=0.15];\n'
        f'node [fontname="{FONT}", fontsize=10];\n'
        f'edge [fontname="{FONT}", fontsize=9];\n')
FILL = "#EEF3F8"
EXT = "#F2F2F2"


def dot(name, body, engine="dot"):
    src = HERE / f"{name}.dot"
    src.write_text("digraph G {\n" + HEAD + body + "\n}\n", encoding="utf-8")
    subprocess.run([engine, "-Tpng", str(src), "-o", str(HERE / f"{name}.png")], check=True)


def mermaid(name, body):
    src = HERE / f"{name}.mmd"
    src.write_text(body, encoding="utf-8")
    cfg = HERE / "_mermaid.json"
    cfg.write_text('{"theme":"base","themeVariables":{"fontFamily":"Liberation Sans, Arial","fontSize":"17px","primaryColor":"#EEF3F8","primaryBorderColor":"#000000","primaryTextColor":"#000000","lineColor":"#000000","textColor":"#000000","actorBorder":"#000000","actorBkg":"#EEF3F8","actorTextColor":"#000000","actorLineColor":"#555555","signalColor":"#000000","signalTextColor":"#000000","labelBoxBkgColor":"#FFFFFF","labelBoxBorderColor":"#000000","labelTextColor":"#000000","loopTextColor":"#000000","noteBkgColor":"#FFFFFF"},'
                   '"sequence":{"mirrorActors":false,"messageMargin":30,"actorMargin":18,"width":128,"height":44,"useMaxWidth":false}}')
    pp = HERE / "_puppeteer.json"
    pp.write_text('{"args":["--no-sandbox"]}')
    subprocess.run(["mmdc", "-p", str(pp), "-c", str(cfg), "-i", str(src), "-o",
                    str(HERE / f"{name}.png"), "-s", "3", "-b", "white"], check=True,
                   stdout=subprocess.DEVNULL)
    cfg.unlink(); pp.unlink()


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cls(name, attrs=(), ops=(), stereo=None, fill=FILL, italic=False):
    """Graphviz node with the three UML class compartments."""
    title = f"<b>{esc(name)}</b>"
    if italic:
        title = f"<i>{title}</i>"
    if stereo:
        title = f"&laquo;{stereo}&raquo;<br/>{title}"
    def rows(items):
        if not items:
            return '<tr><td align="left"> </td></tr>'
        return "".join(f'<tr><td align="left">{esc(i)}</td></tr>' for i in items)
    parts = [f'<tr><td bgcolor="{fill}">{title}</td></tr>']
    if attrs is not None:
        parts.append(f'<tr><td><table border="0" cellborder="0" cellspacing="0" cellpadding="1">{rows(attrs)}</table></td></tr>')
    if ops is not None:
        parts.append(f'<tr><td><table border="0" cellborder="0" cellspacing="0" cellpadding="1">{rows(ops)}</table></td></tr>')
    ident = name.replace(".", "_")
    return (f'{ident} [shape=plain, label=<<table border="0" cellborder="1" cellspacing="0" '
            f'cellpadding="4">{"".join(parts)}</table>>];\n')

COMP = 'dir=back, arrowtail=diamond'
GEN = 'arrowhead=empty'
REAL = 'arrowhead=empty, style=dashed'
DEP = 'arrowhead=vee, style=dashed'
ASSOC = 'arrowhead=vee'


# ---------------------------------------------------------------- Figure 1
def use_case():
    fig, ax = plt.subplots(figsize=(8.2, 5.6), dpi=220)
    ax.set_xlim(0, 100); ax.set_ylim(0, 70); ax.axis("off")
    plt.rcParams["font.family"] = FONT
    ax.add_patch(Rectangle((24, 3), 73, 64, fill=False, lw=1.2))
    ax.text(60.5, 64, "DevTask", ha="center", va="center", fontsize=11, weight="bold")
    # actor
    x, y = 9, 36
    ax.add_patch(plt.Circle((x, y + 7), 2, fill=False, lw=1.2))
    ax.plot([x, x], [y + 5, y - 1], "k", lw=1.2)
    ax.plot([x - 3.5, x + 3.5], [y + 3, y + 3], "k", lw=1.2)
    ax.plot([x, x - 3], [y - 1, y - 6], "k", lw=1.2)
    ax.plot([x, x + 3], [y - 1, y - 6], "k", lw=1.2)
    ax.text(x, y - 9, "Developer", ha="center", fontsize=10)
    ucs = {
        "UC-01": ("UC-01\nManage tasks", 40, 57),
        "UC-07": ("UC-07\nSwitch task", 40, 44),
        "UC-02": ("UC-02\nTrack time", 40, 31),
        "UC-05": ("UC-05\nFocus on active work", 40, 18),
        "UC-06": ("UC-06\nExport tasks", 40, 7.5),
        "UC-03": ("UC-03\nSave context", 80, 54),
        "UC-04": ("UC-04\nRestore context", 80, 34),
    }
    w, h = 25, 8.4
    for key, (label, cx, cy) in ucs.items():
        ax.add_patch(Ellipse((cx, cy), w, h, fc=FILL, ec="black", lw=1))
        ax.text(cx, cy, label, ha="center", va="center", fontsize=8.5)
    for key in ("UC-01", "UC-07", "UC-02", "UC-05", "UC-06"):
        _, cx, cy = ucs[key]
        ax.plot([x + 4, cx - w / 2], [y + 2, cy], "k", lw=0.9)
    # actor also uses UC-03 / UC-04 directly: drawn via note to keep the figure readable
    def dashed(a, b, text, dy=1.6):
        (x1, y1), (x2, y2) = a, b
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="->", mutation_scale=12,
                                     linestyle="--", lw=0.9, color="black"))
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, text, ha="center", fontsize=8)
    dashed((52.5, 44.6), (69.5, 36.3), "«include»", 1.8)        # switch -> restore
    dashed((40, 39.8), (40, 35.2), "«include»", -0.6)             # switch -> track time
    ax.texts[-1].set_ha("left"); ax.texts[-1].set_x(41.5)
    dashed((68.5, 52.0), (52.2, 45.8), "«extend»", 2.0)          # save context extends switch
    ax.text(80, 44.2, "UC-03 and UC-04 can also be\nstarted directly by the Developer",
            ha="center", va="center", fontsize=7.5, style="italic")
    fig.savefig(HERE / "fig01_use_case.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- Figure 2
def analysis_model():
    body = "rankdir=LR; nodesep=0.45; ranksep=0.9;\n"
    body += cls("TaskCollection", ["nextId: Integer"], None)
    body += cls("Task", ["id: Integer", "title: String", "description: String", "tags: String [*]",
                         "createdAt: DateTime", "updatedAt: DateTime", "activeTimer: DateTime [0..1]"], None)
    body += cls("TimeEntry", ["start: DateTime", "end: DateTime", "/seconds: Integer"], None)
    body += cls("ContextSnapshot", ["savedAt: DateTime", "files: String [*]", "notes: String", "url: String"], None)
    body += cls("Status", ["TODO", "IN_PROGRESS", "REVIEW", "DONE"], None, stereo="enumeration")
    body += cls("Priority", ["CRITICAL", "HIGH", "MEDIUM", "LOW"], None, stereo="enumeration")
    body += f'TaskCollection -> Task [{COMP}, headlabel="  0..*", taillabel="1  ", label="contains"];\n'
    body += f'Task -> TimeEntry [{COMP}, headlabel="  0..*", taillabel="1  ", label="timeLog"];\n'
    body += f'Task -> ContextSnapshot [{COMP}, headlabel="  0..1", taillabel="1  ", label="context"];\n'
    body += f'Task -> Status [{ASSOC}, label="status", headlabel="1  "];\n'
    body += f'Task -> Priority [{ASSOC}, label="priority", headlabel="1  "];\n'
    dot("fig02_analysis_object_model", body)


# ---------------------------------------------------------------- Figure 3
def sequence():
    mermaid("fig03_sequence_switch", """sequenceDiagram
    participant Dev as Developer
    participant App as :DevTaskApp
    participant Mgr as :TaskManager
    participant T1 as paused:Task
    participant T2 as target:Task
    participant Repo as :JsonTaskRepository
    participant Out as :DisplayManager
    Dev->>App: switch 2 -n "note"
    App->>Mgr: create(repository)
    Mgr->>Repo: load()
    Repo-->>Mgr: TaskCollection
    App->>Mgr: switch_to(2, files, notes, url)
    Mgr->>Mgr: active_task()
    opt a timer is running
        Mgr->>T1: stop_timer(now)
        T1-->>Mgr: seconds
        opt context data given
            Mgr->>T1: save_context(snapshot)
        end
    end
    Mgr->>T2: start_timer(now)
    Mgr->>Repo: save(collection)
    Mgr-->>App: SwitchResult
    App->>Out: success(...), context(target.context)
    Out-->>Dev: paused task, resumed task, saved context
""")


# ---------------------------------------------------------------- Figure 4
def statechart():
    body = 'rankdir=TB; nodesep=0.9; ranksep=0.55; node [fontsize=13]; edge [fontsize=11.5];\n'
    body += 'start [shape=circle, style=filled, fillcolor=black, label="", width=0.18];\n'
    body += 'gone [shape=doublecircle, style=filled, fillcolor=black, label="", width=0.14];\n'
    for n, l in (("todo", "todo"), ("prog", "in-progress"), ("rev", "review"), ("done", "done")):
        body += f'{n} [shape=box, style="rounded,filled", fillcolor="{FILL}", label="{l}", margin="0.18,0.1"];\n'
    body += 'start -> todo [label="add"];\n'
    body += 'todo -> prog [label="start / switch\\n/ activeTimer := now"];\n'
    body += 'prog -> prog [label="stop / log TimeEntry\\nstart / activeTimer := now"];\n'
    body += 'prog -> rev [label="update(review)"];\n'
    body += 'rev -> prog [label="update(in-progress)"];\n'
    body += 'rev -> done [label="update(done)\\n/ stop running timer"];\n'
    body += 'prog -> done [label="update(done)\\n/ stop running timer"];\n'
    body += 'done -> todo [label="update(todo)\\n[reopen]", constraint=false];\n'
    body += 'done -> gone [label="delete"];\n'
    dot("fig04_statechart_task", body)


# ---------------------------------------------------------------- Figure 5
def packages():
    body = 'rankdir=TB; compound=true; nodesep=0.5; ranksep=0.8;\n'
    def pkg(ident, label, nodes, just='l', loc='t'):
        s = f'subgraph cluster_{ident} {{ label=<<b>{label}</b>>; labeljust={just}; labelloc={loc}; style=filled; fillcolor="{FILL}";\n'
        for n in nodes:
            s += f'  {n} [shape=component, style=filled, fillcolor=white, label="{n}"];\n'
        return s + "}\n"
    body += pkg("cli", "cli  (presentation)", ["DevTaskApp", "CommandParser", "DisplayManager"])
    body += pkg("core", "core  (domain logic)", ["TaskManager", "Task"], just="r")
    body += 'subgraph cluster_core { TaskRepository [shape=box, style=filled, fillcolor=white, label=<&laquo;interface&raquo;<br/>TaskRepository>]; }\n'
    body += pkg("storage", "storage  (persistence)", ["JsonTaskRepository"], loc="b")
    body += 'stdlib [shape=tab, style=filled, fillcolor="%s", label="Python standard library\\n(argparse, json, datetime, os, tempfile)"];\n' % EXT
    body += f'DevTaskApp -> CommandParser [{DEP}];\nDevTaskApp -> DisplayManager [{DEP}];\n'
    body += f'DevTaskApp -> TaskManager [{DEP}, label=" uses"];\n'
    body += f'DisplayManager -> Task [{DEP}, label="   reads"];\n'
    body += f'TaskManager -> Task [{DEP}];\nTaskManager -> TaskRepository [{DEP}, label=" requires"];\n'
    body += f'JsonTaskRepository -> TaskRepository [{REAL}, label=" realizes", constraint=false];\n'
    body += f'DevTaskApp -> JsonTaskRepository [{DEP}, label=" creates"];\n'
    body += f'JsonTaskRepository -> stdlib [{DEP}];\n'
    body += 'TaskRepository -> JsonTaskRepository [style=invis];\n'
    dot("fig05_subsystems", body)


# ---------------------------------------------------------------- Figure 6
def deployment():
    body = 'rankdir=TB; compound=true; nodesep=0.5; ranksep=0.75; graph [fontsize=12]; node [fontsize=13]; edge [fontsize=11.5];\n'
    body += ('subgraph cluster_pc { label=<&laquo;device&raquo;<br/><b>Developer workstation</b> (Linux, macOS or Windows)>;'
             f' style=filled; fillcolor="{EXT}";\n'
             '  term [shape=box3d, style=filled, fillcolor=white, label=<&laquo;executionEnvironment&raquo;<br/><b>Terminal / shell</b>>];\n'
             '  subgraph cluster_py { label=<&laquo;executionEnvironment&raquo;<br/><b>Python 3.8+ interpreter</b>>; style=filled; fillcolor=white;\n'
             f'    art [shape=note, style=filled, fillcolor="{FILL}", label=<&laquo;artifact&raquo;<br/><b>devtask</b> package<br/>(cli, core, storage)>];\n'
             '  }\n'
             '  subgraph cluster_fs { label=<&laquo;executionEnvironment&raquo;<br/><b>Local file system</b>>; style=filled; fillcolor=white;\n'
             f'    data [shape=note, style=filled, fillcolor="{FILL}", label=<&laquo;artifact&raquo;<br/><b>~/.devtask/tasks.json</b><br/>(mode 600, directory 700)>];\n'
             '  }\n}\n')
    body += 'term -> art [arrowhead=none, lhead=cluster_py, label="  starts process\\n  (argv, stdout, exit code)"];\n'
    body += 'art -> data [arrowhead=none, ltail=cluster_py, lhead=cluster_fs, label="  file I/O\\n  (read, atomic replace)"];\n'
    dot("fig06_deployment", body)


# ---------------------------------------------------------------- Figure 7
def activity():
    body = 'rankdir=TB; nodesep=0.45; ranksep=0.32; node [fontsize=13]; edge [fontsize=11.5];\n'
    body += 'i [shape=circle, style=filled, fillcolor=black, label="", width=0.18];\n'
    body += 'f [shape=doublecircle, style=filled, fillcolor=black, label="", width=0.14];\n'
    def act(n, l):
        return f'{n} [shape=box, style="rounded,filled", fillcolor="{FILL}", label="{l}"];\n'
    def dec(n):
        return f'{n} [shape=diamond, label="", width=0.35, height=0.35];\n'
    body += act("parse", "Parse arguments (CommandParser)") + dec("d1")
    body += act("help", "Print help") + act("load", "Load task collection (JsonTaskRepository)")
    body += dec("d2") + act("handler", "Run command handler (TaskManager)") + dec("d3")
    body += act("save", "Save collection atomically") + act("out", "Print result (DisplayManager)")
    body += act("err", "Print error message") + dec("m")
    body += 'i -> parse; parse -> d1;\n'
    body += 'd1 -> help [label="[no command]"]; d1 -> load [label="[command given]"];\n'
    body += 'load -> d2; d2 -> handler [label="[file readable]"]; d2 -> err [label="[StorageError]"];\n'
    body += 'handler -> d3; d3 -> save [label="[state changed]"]; d3 -> out [label="[read only]"];\n'
    body += 'd3 -> err [label="[DevTaskError]"];\n'
    body += 'save -> out; out -> m [label="exit code 0"]; err -> m [label="exit code 1"]; help -> m [label="exit code 0"]; m -> f;\n'
    dot("fig07_activity_control", body)


# ---------------------------------------------------------------- Figure 8
def core_classes():
    body = "rankdir=TB; nodesep=0.35; ranksep=0.7;\n"
    body += cls("TaskManager", ["- _repository: TaskRepository", "- _clock: Clock", "- _collection: TaskCollection"],
                ["+ add(title, description, priority, tags): Task", "+ get(task_id): Task",
                 "+ list_tasks(status, priority, tag, focus): Task [*]", "+ update(task_id, ...): Task",
                 "+ delete(task_id): Task", "+ start_timer(task_id): Task", "+ stop_timer(task_id [0..1]): (Task, int)",
                 "+ save_context(task_id, files, notes, url): Task", "+ get_context(task_id): ContextSnapshot",
                 "+ switch_to(task_id, files, notes, url): SwitchResult", "+ active_task(): Task [0..1]", "- _in_focus(task): bool"])
    body += cls("TaskRepository", None, ["+ load(): TaskCollection", "+ save(collection)"], stereo="interface", italic=True)
    body += cls("SwitchResult", ["paused: Task [0..1]", "paused_seconds: int", "resumed: Task"], None)
    body += cls("TaskCollection", ["tasks: Task [*]", "next_id: int"], None)
    body += cls("Task", ["id: int", "title: str", "description: str", "tags: str [*]", "created_at: datetime",
                         "updated_at: datetime", "active_timer: datetime [0..1]"],
                ["+ start_timer(now)", "+ stop_timer(now): int", "+ total_seconds(now): int", "+ change_status(status, now)",
                 "+ save_context(snapshot)", "+ validate_title(title): str", "+ to_dict(): dict", "+ from_dict(data): Task", "/ is_running: bool"])
    body += cls("TimeEntry", ["start: datetime", "end: datetime", "/ seconds: int"], None)
    body += cls("ContextSnapshot", ["saved_at: datetime", "files: str [*]", "notes: str", "url: str"], ["+ is_empty(): bool"])
    body += cls("Status", ["TODO", "IN_PROGRESS", "REVIEW", "DONE"], None, stereo="enumeration")
    body += cls("Priority", ["CRITICAL", "HIGH", "MEDIUM", "LOW", "/ rank: int"], None, stereo="enumeration")
    body += cls("DevTaskError", None, None)
    for e in ("ValidationError", "TaskNotFoundError", "TimerError", "StorageError"):
        body += cls(e, None, None)
        body += f'{e} -> DevTaskError [{GEN}];\n'
    body += f'TaskManager -> TaskRepository [{ASSOC}, label=" repository", headlabel="1 "];\n'
    body += f'TaskManager -> TaskCollection [{COMP}, headlabel="1 "];\n'
    body += f'TaskManager -> SwitchResult [{DEP}, label=" «create»"];\n'
    body += f'TaskManager -> DevTaskError [{DEP}, label=" «throws»"];\n'
    body += f'TaskCollection -> Task [{COMP}, headlabel="0..* "];\n'
    body += f'Task -> TimeEntry [{COMP}, headlabel="0..* ", label=" time_log"];\n'
    body += f'Task -> ContextSnapshot [{COMP}, headlabel="0..1 ", label=" context"];\n'
    body += f'Task -> Status [{ASSOC}];\nTask -> Priority [{ASSOC}];\n'
    body += '{rank=same; TaskRepository; TaskCollection; SwitchResult; DevTaskError}\n'
    body += '{rank=same; TimeEntry; ContextSnapshot; Status; Priority}\n'
    dot("fig08_core_classes", body)


# ---------------------------------------------------------------- Figure 9
def storage_classes():
    body = "rankdir=LR; nodesep=0.5; ranksep=1.0;\n"
    body += cls("JsonTaskRepository", ["+ path: Path", "SCHEMA_VERSION: int = 2 {readOnly}"],
                ["+ load(): TaskCollection", "+ save(collection)", "- _restrict(path, mode)",
                 "default_data_file(): Path  «module function»"])
    body += cls("TaskRepository", None, ["+ load(): TaskCollection", "+ save(collection)"], stereo="interface", italic=True, fill=EXT)
    body += cls("TaskCollection", None, None, fill=EXT)
    body += cls("Task", None, ["+ to_dict(): dict", "+ from_dict(data): Task"], fill=EXT)
    body += cls("StorageError", None, None, fill=EXT)
    body += f'JsonTaskRepository -> TaskRepository [{REAL}];\n'
    body += f'JsonTaskRepository -> TaskCollection [{DEP}, label="«create»"];\n'
    body += f'JsonTaskRepository -> Task [{DEP}, label="serialises"];\n'
    body += f'JsonTaskRepository -> StorageError [{DEP}, label="«throws»"];\n'
    body += 'note [shape=note, fontsize=9, label="Grey classes belong to\\nthe core package."];\n'
    dot("fig09_storage_classes", body)


# ---------------------------------------------------------------- Figure 10
def cli_classes():
    body = "rankdir=LR; nodesep=0.4; ranksep=0.9;\n"
    body += cls("DevTaskApp", ["- _repository: TaskRepository", "+ display: DisplayManager", "+ parser: CommandParser",
                               "+ manager: TaskManager [0..1]", "- _handlers: Map<str, Handler>"],
                ["+ run(argv): int", "- _add(args)", "- _list(args)", "- _update(args)", "- _delete(args)", "- _start(args)",
                 "- _stop(args)", "- _switch(args)", "- _ctx_save(args)", "- _ctx_get(args)", "- _export(args)",
                 "main(argv): int  «module function»"])
    body += cls("CommandParser", ["- _parser: ArgumentParser"], ["+ parse(argv): Namespace", "+ print_help()", "- _build(): ArgumentParser",
                                                                   "- _context_options(parser)"])
    body += cls("DisplayManager", ["+ stream: TextIO", "+ use_color: bool"],
                ["+ success(text)", "+ error(text)", "+ line(text)", "+ task_row(task, now, verbose)", "+ task_list(tasks, now, title, verbose)",
                 "+ context(snapshot, indent)", "+ markdown(tasks, now)", "- _paint(text, code): str",
                 "format_duration(seconds): str  «module function»"])
    body += cls("TaskManager", None, None, fill=EXT)
    body += cls("TaskRepository", None, None, stereo="interface", italic=True, fill=EXT)
    body += cls("JsonTaskRepository", None, None, fill=EXT)
    body += cls("argparse.ArgumentParser", None, None, fill=EXT)
    body += f'DevTaskApp -> CommandParser [{COMP}, headlabel="1 "];\n'
    body += f'DevTaskApp -> DisplayManager [{COMP}, headlabel="1 "];\n'
    body += f'DevTaskApp -> TaskManager [{ASSOC}, label="«create»"];\n'
    body += f'DevTaskApp -> TaskRepository [{ASSOC}];\n'
    body += f'DevTaskApp -> JsonTaskRepository [{DEP}, label="default"];\n'
    body += f'CommandParser -> argparse_ArgumentParser [{ASSOC}];\n'
    dot("fig10_cli_classes", body)


# ---------------------------------------------------------------- Appendix
def object_diagram():
    body = "rankdir=LR; nodesep=0.4; ranksep=0.9;\n"
    def obj(ident, title, slots):
        rows = "".join(f'<tr><td align="left">{esc(s)}</td></tr>' for s in slots)
        return (f'{ident} [shape=plain, label=<<table border="0" cellborder="1" cellspacing="0" cellpadding="4">'
                f'<tr><td bgcolor="{FILL}"><u>{esc(title)}</u></td></tr><tr><td><table border="0" cellborder="0" '
                f'cellspacing="0" cellpadding="1">{rows}</table></td></tr></table>>];\n')
    body += obj("c", ": TaskCollection", ["nextId = 3"])
    body += obj("t1", "endpoint : Task", ['id = 1', 'title = "Implement REST endpoint /orders"', "status = IN_PROGRESS",
                                           "priority = HIGH", "activeTimer = null"])
    body += obj("t2", "review : Task", ['id = 2', 'title = "Review pull request #42"', "status = IN_PROGRESS",
                                         "priority = CRITICAL", "activeTimer = 10:30"])
    body += obj("e", ": TimeEntry", ["start = 09:45", "end = 10:30", "seconds = 2700"])
    body += obj("s", ": ContextSnapshot", ["savedAt = 10:30", 'files = ["auth.py", "middleware.py", "router.py"]',
                                           'notes = "Bug likely in token validation"', 'url = "https://docs.example.com/auth"'])
    body += 'c -> t1 [arrowhead=none]; c -> t2 [arrowhead=none];\n'
    body += 't1 -> e [arrowhead=none, label="timeLog"]; t1 -> s [arrowhead=none, label="context"];\n'
    dot("figA1_object_diagram", body)


if __name__ == "__main__":
    for fn in (use_case, analysis_model, sequence, statechart, packages, deployment, activity,
               core_classes, storage_classes, cli_classes, object_diagram):
        fn()
        print("ok", fn.__name__)
