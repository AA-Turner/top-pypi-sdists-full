"""Task-level terminal view for local reviews."""

from pathlib import PurePath

from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from cosmosforge.client.commands.runs import _row
from cosmosforge.client.formatting.live_progress import describe, output_age
from cosmosforge.client.formatting.timestamps import TIMEZONE_LABEL


_STATES = {
    "running": ("Running", "cyan", "Waiting for check output"),
    "downloading": ("Downloading", "blue", "Downloading dependencies"),
    "queued": ("Queued", "dim", "Waiting to start"),
    "pending": ("Queued", "dim", "Waiting to start"),
    "done": ("Done", "green", "Review finished"),
    "error": ("Error", "red", "Review ended with an error"),
    "cancelled": ("Cancelled", "yellow", "Review cancelled"),
    "cancelling": ("Cancelling", "yellow", "Cancellation requested"),
    "unknown": ("Unknown", "dim", "Task status unavailable"),
}
_ORDER = {"running": 0, "downloading": 0, "cancelling": 0, "error": 1,
          "queued": 2, "pending": 2, "done": 3, "cancelled": 3}


def _task_table(run, *, width):
    meta = run.get("meta") or {}
    paths = meta.get("source_tasks") or {}
    latest = {entry["task_id"]: entry for entry in reversed(run.get("live_progress") or [])
              if entry.get("task_id")}
    tasks = {task["task_id"]: task for task in run.get("tasks") or []}
    identifiers = dict.fromkeys((*paths, *tasks, *latest))
    if not identifiers:
        return None
    stacked = width < 84
    wide = width >= 96
    table = Table(box=None, pad_edge=False, header_style="bold", expand=True)
    table.add_column("Task / latest activity" if stacked else "Task",
                     ratio=2, min_width=10, overflow="fold")
    table.add_column("Status", no_wrap=True)
    if not stacked:
        table.add_column("Latest activity", ratio=3, min_width=10, overflow="fold")
    if wide:
        table.add_column("Last output", justify="right", no_wrap=True, style="dim")

    def state(ident):
        task = tasks.get(ident, {})
        return task.get("phase") or task.get("state") or ("running" if ident in latest else "unknown")

    for ident in sorted(identifiers, key=lambda ident: _ORDER.get(state(ident), 4)):
        status = state(ident)
        entry = latest.get(ident)
        label, style, message = _STATES.get(status, (status.title(), "dim", "—"))
        age = None
        if entry and status in {"running", "downloading", "cancelling"}:
            message = describe(entry, include_path=False, include_age=False)
            age = output_age(entry)
        elif status == "error" and (error := tasks[ident].get("error")):
            message = error.strip().partition("\n")[0][:180] or message
        name = paths.get(ident) or (entry or {}).get("path") or ident
        if name == ".":
            name = PurePath(meta.get("source_path") or ident).name or ident
        activity = Text(message, style="dim" if status in {"queued", "pending", "unknown"} else "")
        if age and not wide:
            activity.append(f" · {age}", style="dim")
        task_name = Text(name, style="bold" if status in {"running", "downloading", "error"} else "")
        if stacked:
            task_name.append("\n  ")
            task_name.append_text(activity)
        cells = [task_name, Text(label, style=style)]
        if not stacked:
            cells.append(activity)
        if wide:
            cells.append(Text(age or "—"))
        table.add_row(*cells)
    return table


def print_local_runs(runs, console):
    console.print(Text("Local runs · Docker", style="bold"))
    if not runs:
        console.print("No runs found.")
        return
    for run_id, run in runs.items():
        _, path, kind, work, _, state, outcome, _, started, _ = _row(run_id, run)
        label, style, _ = _STATES.get(state, (state.title(), "dim", ""))
        title = Text(run_id, style="bold bright_cyan")
        title.append(f"  {kind} · {label}", style=style)
        console.print(Rule(title, align="left", style="dim"))
        console.print(Text(path, style="dim", overflow="fold"))
        info = [value for value in (work, outcome, f"{started} {TIMEZONE_LABEL}" if started != "-" else "-")
                if value not in {"-", "View details"}]
        if info:
            console.print(Text(" · ".join(info)))
        if (total := run.get("total")) is not None:
            running = run.get("running") or 0
            downloading = min(run.get("downloading") or 0, running)
            errors = run.get("error") or 0
            counts = [(f"{run.get('completed', 0)}/{total} done", "green"),
                      (f"{running - downloading} running", "cyan"),
                      (f"{downloading} downloading", "blue"),
                      (f"{run.get('queued', 0)} queued", "dim"),
                      (f"{errors} {'error' if errors == 1 else 'errors'}", "red")]
            if cancelled := run.get("cancelled"):
                counts.append((f"{cancelled} cancelled", "yellow"))
            console.print(Text("  ·  ", style="dim").join(Text(part, style=color) for part, color in counts))
        if (table := _task_table(run, width=console.width)) is not None:
            console.print(table)
        console.print()
