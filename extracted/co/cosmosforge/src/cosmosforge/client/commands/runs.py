"""Readable listing of a user's evaluation runs."""

import json
from datetime import datetime, timezone

import typer
from rich.console import Console
from rich.table import Table

from cosmosforge.client.commands.catalog import validate_options
from cosmosforge.client.config import load_config
from cosmosforge.client.formatting.timestamps import TIMEZONE_LABEL, format_timestamp
from cosmosforge.core.internal_analysis import MODEL_CHECKS


def _metadata(run: dict) -> dict:
    meta = run.get("meta") or {}
    if isinstance(meta, str):
        try:
            meta = json.loads(meta)
        except json.JSONDecodeError:
            return {}
    return meta if isinstance(meta, dict) else {}


def _run_type(run: dict) -> str:
    kind = _metadata(run).get("kind")
    return {None: "Review", "eval": "Review", "review": "Review", "rollout": "Rollout",
            "refine": "Refine"}.get(kind, "-")


def _is_folder_review(meta: dict) -> bool:
    task_ids = meta.get("task_ids") or []
    return meta.get("target_type") == "folder" or bool(
        task_ids and (len(task_ids) != 1 or task_ids[0] != meta.get("task_id")))


def _last_active(run: dict, now: datetime | None = None) -> str:
    if run.get("state") not in {"running", "cancelling"}:
        return "-"
    value = run.get("last_agent_active_at")
    if not value:
        return "-"
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
        elapsed = max(0, int(((now or datetime.now(timezone.utc)) - moment).total_seconds()))
    except (ValueError, TypeError):
        return "-"
    if elapsed < 60:
        return f"{elapsed}s ago"
    if elapsed < 3600:
        return f"{elapsed // 60}min ago"
    if elapsed < 86400:
        return f"{elapsed // 3600}h ago"
    return f"{elapsed // 86400}d ago"


def _row(run_id: str, run: dict) -> tuple[str, ...]:
    meta = _metadata(run)
    run_type = _run_type(run)
    if run_type == "Rollout":
        harness = meta.get("harness", "codex")
        work = f"{harness} N={meta.get('n', 1)}"
        if meta.get("model"):
            work = f"{harness} / {meta['model']} N={meta.get('n', 1)}"
        if meta.get("imported"):
            work = f"Imported · {meta.get('trial_count')} trials · N={meta.get('n')}"
    else:
        checks = meta.get("checks") or run.get("checks") or []
        if isinstance(checks, str):
            checks = [name.strip() for name in checks.split(",")]
        work = ", ".join(checks) or "-"
    state = run.get("state") or meta.get("state") or "unknown"
    passed = run.get("passed", meta.get("passed"))
    if run_type == "Rollout":
        outcome = "View details"
    elif state == "cancelled":
        outcome = "CANCELLED"
    elif run_type == "Review" and (any(c in MODEL_CHECKS for c in checks) or _is_folder_review(meta)):
        outcome = "View details"
    else:
        outcome = "PASS" if passed is True else "FAIL" if passed is False else "-"
    started = format_timestamp(meta.get("started_at"), timespec="minutes")
    pending = run.get("queued")
    if pending is None and run.get("total") is not None:
        pending = max(0, run["total"] - run.get("completed", 0)
                      - run.get("error", 0) - run.get("running", 0)
                      - run.get("cancelled", 0))
    downloading = run.get("downloading")
    active_count = run.get("running", 0)
    if downloading is not None:
        downloading = min(downloading, active_count)
    running = active_count - (downloading or 0)
    downloading_display = "-" if downloading is None and active_count else downloading or 0
    progress = (f"{run.get('completed', 0)} / {run.get('error', 0)} / "
                f"{running} / {downloading_display} / {pending}"
                if run.get("total") is not None else "-")
    if run.get("waiting_for_provider"):
        progress += f" ({run['waiting_for_provider']} waiting for provider)"
    if run.get("cancelled"):
        progress += f" (+{run['cancelled']} cancelled)"
    return (run_id, meta.get("source_path") or run.get("task_id") or meta.get("task_id") or "-",
            run_type, work, progress, state, outcome, _last_active(run), started,
            meta.get("backend") or "docker")


def _print_compact(rows: list[tuple[str, ...]], console: Console, *, local=False) -> None:
    console.print("Run ID              Type     Result", markup=False)
    for run_id, target, run_type, work, progress, state, outcome, active, started, k8s in rows:
        console.print(f"{run_id:<19} {run_type:<8} {outcome}", markup=False)
        console.print(f"  {'Path: ' if local else ''}{target}", markup=False)
        console.print(f"  {work}  |  {state}  |  Last Active {active}  |  {started} ({TIMEZONE_LABEL})", markup=False)
        console.print(f"  Done / Error / Running / Downloading / Pending: {progress}  |  Backend: {k8s}", markup=False)


def runs(
    limit: int = typer.Option(20, min=1, help="Maximum recent runs, or recent error runs with --overview."),
    output: str = typer.Option("table", help="Display format: table or json."),
    include_archived: bool = typer.Option(False, help="Include runs with deleted artifacts."),
    run_type: str | None = typer.Option(None, "--type", help="Filter by review or rollout."),
    folder: str | None = typer.Option(None, "--folder", help="Find runs for a folder or its tasks."),
    task: str | None = typer.Option(None, "--task", help="Find runs containing a task ID or name."),
    overview: bool = typer.Option(False, "--overview", help="Priority-user system overview."),
    user: str | None = typer.Option(None, "--user", help="Overview run owner."),
    state: str | None = typer.Option(None, "--state", help="Overview state: running, pending, cancelling, done or error."),
    target: str | None = typer.Option(None, "--target", help="Exact overview folder or task target."),
    offset: int = typer.Option(0, min=0, help="Skip this many recent error runs in the overview."),
):
    """List your recent evaluation and rollout runs, newest first."""
    from cosmosforge.client.cli import _client, _require_status

    validate_options(output)
    if run_type is not None and run_type not in {"review", "rollout"}:
        raise typer.BadParameter("choose review or rollout", param_hint="--type")
    if (folder is not None and not folder.strip()) or (task is not None and not task.strip()):
        raise typer.BadParameter("folder and task must not be empty")
    if overview and (folder or task):
        raise typer.BadParameter("--folder and --task are for personal runs; use --target with --overview")
    if overview:
        from cosmosforge.client.commands.overview import display
        display(output=output, limit=limit, offset=offset, owner=user,
                state=state, kind=run_type, target=target)
        return
    if user or state or target or offset:
        raise typer.BadParameter("--user, --state, --target and --offset require --overview")
    # Older servers do not support target filters. Fetch all before filtering
    # so a recent unrelated run cannot hide an older matching run.
    params = {} if folder or task else {"limit": limit}
    if include_archived:
        params["include_archived"] = True
    if run_type:
        params["kind"] = run_type
    with _client(load_config()) as client:
        response = client.get("/runs", params=params)
    _require_status(response)
    data = response.json()
    if not isinstance(data, dict):
        typer.echo("invalid runs response", err=True)
        raise typer.Exit(1)
    if run_type:
        data = {run_id: run for run_id, run in data.items()
                if _run_type(run).lower() == run_type}
    if folder or task:
        def matches(run):
            meta = _metadata(run)
            target = meta.get("task_id") or ""
            ids = list(meta.get("task_ids") or [])
            if "/" in target:
                ids.append(target)
            in_folder = lambda ident: not folder or ident.startswith(folder + "/")
            folder_match = not folder or target == folder or any(in_folder(i) for i in ids)
            task_match = not task or any(
                in_folder(i) and (i == task if "/" in task else i.rsplit("/", 1)[-1] == task)
                for i in ids
            )
            return folder_match and task_match
        data = {run_id: run for run_id, run in data.items() if matches(run)}
    ordered = sorted(data.items(), key=lambda item:
                     (_metadata(item[1]).get("started_at") or "", item[0]), reverse=True)
    if output == "json":
        typer.echo(json.dumps(dict(ordered[:limit]), indent=2))
        return
    if not data:
        typer.echo(f"No {run_type} runs found." if run_type else "No runs found.")
        return
    visible = [_row(run_id, run) for run_id, run in ordered[:limit]]
    console = Console()
    from cosmosforge.client.local.settings import active
    local = active.get()
    if local:
        console.print("Service: local | Backend: docker", markup=False)
    if console.width < 190:
        _print_compact(visible, console, local=local)
        if len(ordered) > limit:
            typer.echo(f"Showing {limit} of {len(ordered)} runs. Use --limit to see more.")
        return
    table = Table(box=None, pad_edge=False, show_header=True, header_style="bold")
    columns = ("Run ID", "Path" if local else "Task / folder", "Type", "Work",
               "Done / Error / Running / Downloading / Pending", "State", "Result", "Last Active", f"Started ({TIMEZONE_LABEL})", "Backend")
    for column in columns:
        table.add_column(column, no_wrap=column in {"Run ID", "Type", "State", "Result", "Last Active", f"Started ({TIMEZONE_LABEL})", "k8s"},
                         max_width=48 if column in {"Task / folder", "Path"} else
                         36 if column == "Work" else None,
                         overflow="fold" if column in {"Task / folder", "Path", "Work"} else None)
    for row in visible:
        table.add_row(*row)
    console.print(table)
    if len(ordered) > limit:
        typer.echo(f"Showing {limit} of {len(ordered)} runs. Use --limit to see more.")
