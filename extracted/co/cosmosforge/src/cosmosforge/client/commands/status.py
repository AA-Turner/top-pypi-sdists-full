"""Show the current account's queue and task progress."""

import httpx
import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text

from cosmosforge.client.commands.catalog import validate_options
from cosmosforge.client.config import load_config


def status(output: str = typer.Option("table", help="Display format: table or json.")):
    """Show your runs and available Docker and Kubernetes task slots."""
    from cosmosforge.client.cli import _client, _print_json_or_error

    validate_options(output)
    with _client(load_config()) as client:
        try:
            response = client.get("/status", timeout=15.0)
        except httpx.TimeoutException:
            typer.echo("cf status: the server did not respond within 15 seconds. Try again shortly.",
                       err=True)
            raise typer.Exit(1) from None
    if response.status_code != 200 or output == "json":
        _print_json_or_error(response)
        return
    print_status(response.json(), Console())


def print_status(data, console):
    console.print(f"Status for {data['user']}", markup=False)
    run_states = ("queued", "running", "cancelling", "done", "error", "cancelled")
    runs_table = Table("Backend", *(state.title() for state in run_states),
                       title="Run counts", title_justify="left", box=None)
    slots_table = Table("Backend", "Your used / limit", "Global used / limit", "Global free", "Available",
                        title="Execution slots", title_justify="left", box=None)
    for backend, pool in data["backends"].items():
        runs, slots = pool["runs"], pool["slots"]
        runs_table.add_row(backend, *(str(runs[state]) for state in run_states))
        global_usage = (f"{slots['global_used']} / {slots['global_limit']}"
                        if "global_used" in slots and "global_limit" in slots else "n/a")
        slots_table.add_row(backend, f"{slots['used']} / {slots['limit']}",
                            global_usage, str(slots.get("global_free", "n/a")),
                            str(slots["available"]))
    if data["backends"]:
        console.print(runs_table)
        console.print()
        console.print(slots_table)
        console.print()
    if not data["active_runs"]:
        console.print("No active runs.")
    for run in data["active_runs"]:
        console.print(f"{run['run_id']}  {run['kind']}  {run['target']}  {run['state'].upper()}",
                      markup=False)
        tasks = Table("#", "Task", "Backend", "State", "Progress", box=None)
        tasks.columns[0].justify = "right"
        for index, task in enumerate(run["tasks"], start=1):
            tasks.add_row(str(index), Text(task.get("source_path") or task["task_id"]), task["backend"], task["state"].upper(),
                          Text(_progress(task) + ("; Latest: " + task["latest_step"] if task.get("latest_step") else "")))
        console.print(tasks)


def _progress(task):
    if task.get("trial_index"):
        return f"Trial {task['trial_index']}/{task['trial_total']}"
    if review := task.get("review"):
        parts = []
        if review["completed"]:
            done = ", ".join(f"{name} ({state})" for name, state in review["completed"].items())
            parts.append(f"Finished: {done}")
        if review["current"]:
            attempt = f" (attempt {review['attempt']})" if review["attempt"] else ""
            parts.append(f"Current: {', '.join(review['current'])}{attempt}")
        elif task["state"] in {"running", "cancelling"}:
            parts.append("Current check unavailable")
        return "; ".join(parts) or "-"
    if rollout := task.get("rollout"):
        details = f"{rollout['finished']}/{rollout['total']} trials finished"
        if rollout["errors"]:
            details += f"; {rollout['errors']} with errors"
        if rollout["next"]:
            details += f"; next result: trial {rollout['next']}"
        if rollout.get("retries_used"):
            details += f"; retries {rollout['retries_used']}/{rollout['retry_limit']}"
        if rollout.get("retrying_trial"):
            details += f"; retrying trial {rollout['retrying_trial']}"
        return details
    return "-"
