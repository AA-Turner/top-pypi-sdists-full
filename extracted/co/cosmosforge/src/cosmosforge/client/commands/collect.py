"""Collect a qualified evaluation task and publish it to training storage."""

import json
import math

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text


def collect(
    folder: str | None = typer.Option(None, "--folder", help="Source folder in CosmosForge."),
    task: str | None = typer.Option(None, "--task", help="Source task name."),
    train: bool = typer.Option(False, "--train", help="Publish the task to training storage."),
    destination: str | None = typer.Option(None, "--destination", help="Named server-configured storage destination."),
    domain: str | None = typer.Option(None, "--domain"),
    field: str | None = typer.Option(None, "--field"),
    subfield: str | None = typer.Option(None, "--subfield"),
    method: str | None = typer.Option(None, "--method"),
    datasource: str | None = typer.Option(None, "--datasource"),
    expert_time_estimate_hours: float | None = typer.Option(None, "--expert-time-estimate-hours"),
    list_tasks: bool = typer.Option(False, "--list", help="List eligibility across the account or one folder."),
    check: bool = typer.Option(False, "--check", help="Check one task without uploading."),
    show: str | None = typer.Option(None, "--show", help="List ready (default), blocked, or all tasks."),
    output: str | None = typer.Option(None, "--output", help="Query output format: table or json."),
    tag: list[str] | None = typer.Option(None, "--tag", help="Repeat for each tag. Replaces keywords and tags."),
):
    """Query collection eligibility or publish a qualified task to training storage."""
    if sum((train, list_tasks, check)) != 1:
        raise typer.BadParameter("Choose exactly one of --train, --list, and --check.")
    if show is not None and (not list_tasks or show not in {"ready", "blocked", "all"}):
        raise typer.BadParameter("Use --show ready, blocked, or all with --list.")
    if output is not None and (train or output not in {"table", "json"}):
        raise typer.BadParameter("Use --output table or json with --check or --list.")
    if not list_tasks and (not folder or not task):
        raise typer.BadParameter("--folder and --task are required.")
    if train and not destination:
        raise typer.BadParameter("--destination is required with --train.")
    if expert_time_estimate_hours is not None and not math.isfinite(expert_time_estimate_hours):
        raise typer.BadParameter("--expert-time-estimate-hours must be finite.")
    from cosmosforge.client.cli import _client
    from cosmosforge.client.config import load_config

    metadata = {
        "domain": domain, "field": field, "subfield": subfield, "method": method,
        "datasource": datasource, "expert_time_estimate_hours": expert_time_estimate_hours,
        "tags": tag or None,
    }
    overrides = {key: value for key, value in metadata.items() if value is not None}
    if list_tasks and (task is not None or destination is not None or overrides):
        raise typer.BadParameter("Use --task, --destination, and metadata overrides with --check or --train.")
    request = {"folder": folder, "task": task, "destination": destination, "metadata": overrides}
    with _client(load_config()) as client:
        if list_tasks:
            params = {"show": show or "ready"}
            if folder is not None:
                params["folder"] = folder
            response = client.get("/collect/eligibility", params=params, timeout=None)
        elif check:
            response = client.post("/collect/eligibility", json=request, timeout=None)
        else:
            response = client.post("/collect", json={**request, "train": True}, timeout=None)
    if response.status_code != 200:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        typer.echo(detail.get("message", detail) if isinstance(detail, dict) else detail, err=True)
        raise typer.Exit(1)
    data = response.json()
    if train or output == "json":
        typer.echo(json.dumps(data, indent=2, ensure_ascii=False))
    elif list_tasks:
        render_list(data["items"])
    else:
        render_check(data)
    if check and data["status"] != "READY":
        raise typer.Exit(1)


def render_list(items):
    table = Table("#", "Task", "Status", "Ladder", "Mean@N", "Blockers")
    for index, item in enumerate(items, start=1):
        ladder = item["checks"].get("ladder", {}).get("status", "").upper()
        mean = f"{item['mean_at_n']:.4g} (N={item['n']})" if "mean_at_n" in item else "-"
        blockers = "\n".join(row["message"] for row in item["blockers"])
        table.add_row(f"#{index}", Text(item["task_id"]), item["status"], ladder or "-", mean, Text(blockers))
    if items:
        Console().print(table)
    else:
        typer.echo("No matching tasks.")


def render_check(item):
    typer.echo(f"{item['task_id']}  {item['status']}")
    for check, detail in item["checks"].items():
        message = detail.get("message")
        typer.echo(f"  {check:<12} {detail['status'].upper()}" + (f"  {message}" if message else ""))
    for label, key in (("Review run", "review_run_id"), ("Rollout run", "rollout_run_id"), ("Path", "path")):
        if key in item:
            typer.echo(f"  {label:<12} {item[key]}")
    if "mean_at_n" in item:
        typer.echo(f"  mean@{item['n']}       {item['mean_at_n']:.4g}  rewards={item['rewards']}")
