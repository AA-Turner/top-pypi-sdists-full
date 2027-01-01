"""Shared readable task and folder listings."""

import json
from urllib.parse import quote

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text

from cosmosforge.client.formatting.timestamps import TIMEZONE_LABEL, format_timestamp


def size_text(value):
    if value is None:
        return "-"
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{value} B"
        value /= 1024


def _check_text(value):
    return {True: "PASS", False: "FAIL", None: "-"}.get(value, "-")


def browse(folder, output, names_only, sort, *, folders=False, train=False, limit=None):
    from cosmosforge.client.cli import _client, load_config

    validate_options(output, sort)
    if train:
        from cosmosforge.client.train.commands import listing
        listing(folder, names_only, output=output, sort=sort, limit=limit)
        return
    path, params = "/tasks", None
    if folders:
        path = "/folders"
        if limit is not None:
            params = {"limit": limit, "sort": sort}
    elif folder is not None:
        path = f"/folders/{quote(folder, safe='')}"
        if names_only:
            params = {"include_checks": "false"}
    with _client(load_config()) as client:
        response = client.get(path, params=params)
    display(response, folders=folders, output=output, names_only=names_only, sort=sort, limit=limit)


def display(response, *, folders=False, output="table", names_only=False, sort="uploaded", limit=None):
    from cosmosforge.client.cli import _require_status

    _require_status(response)
    rows = response.json()
    key = "name" if folders else "task_id"
    stamp = "latest_uploaded_at" if folders else "uploaded_at"
    # A new CLI can still list names when connected to an older server.
    rows = [{key: row} if isinstance(row, str) else row for row in rows]
    rows.sort(key=lambda row: row[key])
    if sort == "uploaded":
        rows.sort(key=lambda row: row.get(stamp) or "", reverse=True)
    rows = rows[:limit]
    if names_only:
        typer.echo(json.dumps([row[key] for row in rows]))
        return
    if output == "json":
        typer.echo(json.dumps(rows, indent=2))
        return
    console = Console()
    if not rows:
        console.print("No folders found." if folders else "No tasks found.")
        return
    headers = (["Folder", "Tasks", "Size", f"Latest upload ({TIMEZONE_LABEL})", "Review", "Rollout"] if folders
               else ["Task", f"Uploaded ({TIMEZONE_LABEL})", "Size", "Review", "Rollout"])
    checks = not folders and any("ladder_check" in row for row in rows)
    if checks:
        headers += ["Ladder Check", "Ladder Run ID", "Rollout Check", "Rollout Run IDs"]
    wide = console.width >= (140 if checks else 100)
    table = Table(box=None, pad_edge=False)
    for index, header in enumerate(headers):
        table.add_column(header, overflow="fold", no_wrap=index != 0,
                         justify="right" if header in {"Tasks", "Size", "Review", "Rollout"} else "left")
    for row in rows:
        uploaded = format_timestamp(row.get(stamp), timespec="minutes")
        size = size_text(row.get("size_bytes"))
        review, rollout = str(row.get("review_count", "-")), str(row.get("rollout_count", "-"))
        if checks:
            ladder = _check_text(row.get("ladder_check"))
            rollout_check = _check_text(row.get("rollout_check"))
            ladder_id = row.get("ladder_run_id") or "-"
            rollout_ids = row.get("rollout_run_ids") or ["-"]
        if not wide:
            console.print(row[key], markup=False, soft_wrap=True)
            extra = f"Tasks {row.get('task_count', '-')} | " if folders else ""
            console.print(f"  {extra}{uploaded} ({TIMEZONE_LABEL}) | {size} | Review {review} | Rollout {rollout}", markup=False)
            if checks:
                console.print(f"  Ladder Check {ladder} | Ladder Run ID {ladder_id}", markup=False)
                console.print(f"  Rollout Check {rollout_check} | Rollout Run IDs {', '.join(rollout_ids)}", markup=False)
        else:
            values = ([row[key], str(row.get("task_count", "-")), size, uploaded, review, rollout]
                      if folders else [row[key], uploaded, size, review, rollout])
            if checks:
                values += [ladder, ladder_id, rollout_check, "\n".join(rollout_ids)]
            table.add_row(*(Text(value) for value in values))
    if wide:
        console.print(table)
    console.print(f"{len(rows)} {'folders' if folders else 'tasks'}", markup=False)


def validate_options(output, sort="uploaded"):
    if output not in {"table", "json"}:
        raise typer.BadParameter("choose table or json", param_hint="--output")
    if sort not in {"uploaded", "name"}:
        raise typer.BadParameter("choose uploaded or name", param_hint="--sort")
