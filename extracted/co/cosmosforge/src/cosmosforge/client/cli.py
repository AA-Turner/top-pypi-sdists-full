"""Client CLI (`cf`). Talks to the resident HTTP service on the server."""

from __future__ import annotations

import contextlib
import json
import re
import tarfile
import tempfile
import time
from importlib.metadata import version
from pathlib import Path
from urllib.parse import quote

import httpx
import typer
from rich.console import Console
from rich.table import Table

from cosmosforge.client import ssh
from cosmosforge.client.commands.catalog import validate_options
from cosmosforge.client.config import CONFIG_PATH, HostConfig, load_config
from cosmosforge.client.commands.collect import collect
from cosmosforge.client.commands.folders import folder, folders, submit_folder
from cosmosforge.client.commands.refine import RefineRejected, refine_submission
from cosmosforge.client.commands.runs import runs
from cosmosforge.client.commands.status import status
from cosmosforge.client.upload import upload_archive
from cosmosforge.client.submission import (
    _submission_endpoint as _submission_endpoint, _submit_run as _submit_run,
    eval, rollout, tbs_analyze, trace_audit,
)

app = typer.Typer(no_args_is_help=True)
app.command("submit-folder")(submit_folder)
app.command("folders")(folders)
app.command("folder")(folder)
app.command("runs")(runs)
app.command("status")(status)
app.command("collect")(collect)
from cosmosforge.client.commands.storage import app as storage_app, delete_app
app.add_typer(storage_app, name="storage")
app.add_typer(delete_app, name="delete")

from cosmosforge.client.train.commands import app as train_app, delete_folder, delete_task
app.add_typer(train_app, name="train")
app.command("delete-folder")(delete_folder)
app.command("delete-task")(delete_task)

POLL_INTERVAL = 2.0


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"cf {version('cosmosforge')}")
        raise typer.Exit()


@app.callback()
def root_callback(
    show_version: bool = typer.Option(False, "--version", callback=_version_callback,
                                      is_eager=True, help="Show the CLI package version."),
):
    """CosmosForge client commands."""


@contextlib.contextmanager
def _client(cfg: HostConfig) -> httpx.Client:
    """HTTP client routed through an SSH tunnel to the server."""
    transport = contextlib.nullcontext(cfg.port) if cfg.direct else ssh.tunnel(cfg.host, cfg.user, cfg.port)
    with transport as local_port:
        with httpx.Client(base_url=f"http://127.0.0.1:{local_port}", timeout=httpx.Timeout(120.0, read=570.0),
                          headers={"X-Token": cfg.token}, trust_env=False) as client:
            try:
                yield client
            except httpx.RequestError as exc:
                if cfg.direct:
                    typer.echo("Local service unavailable. Run `cf local up`.", err=True)
                typer.echo(f"{exc.request.method} {exc.request.url.path}: "
                           f"{type(exc).__name__}: {exc}", err=True)
                raise typer.Exit(1) from None


@app.command()
def init(
    host: str = typer.Option(..., help="SSH hostname or IP of the server."),
    user: str = typer.Option(..., help="SSH user on the server."),
    port: int = typer.Option(18080, help="Port the service listens on."),
    server_cmd: str = typer.Option(ssh.DEFAULT_SERVER_CMD,
                                   help="Absolute path of cf-server on the host."),
):
    """Provision an API token using SSH.

    Configure SSH keys separately for password-free commands. All commands
    talk to the server through an SSH tunnel; only port 22 must be reachable.
    """
    token = ssh.provision_token(host, user, server_cmd)
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(
        f'host = "{host}"\nuser = "{user}"\nport = {port}\ntoken = "{token}"\n'
    )
    CONFIG_PATH.chmod(0o600)
    typer.echo(f"initialized. config written to {CONFIG_PATH}\n"
               "Commands use an SSH tunnel. Set up SSH key authentication "
               "to avoid a password prompt for each command.")


@app.command()
def submit(
    task_dir: Path = typer.Argument(..., help="Local Harbor task directory."),
    folder: str = typer.Option("default", "--folder", help="Existing remote folder to add to or update."),
    name: str | None = typer.Option(None, "--name", help="Remote task name; defaults to the local directory basename."),
    replace: bool = typer.Option(False, "--replace", help="Replace an existing task, keeping its ID. Active tasks cannot be replaced."),
    train: bool = typer.Option(False, "--train", help="Retired. Use cf collect to publish training tasks."),
    dry_run: bool = False,
    auto_refine: bool = typer.Option(False, "--auto-refine", help="Apply simple Dockerfile fixes and report build issues before upload."),
):
    """Add one task, or replace it with --replace; prints TASK_ID=folder/name.

    Example: cf submit ./new-task --folder batch --name old-task --replace
    """
    if train:
        raise typer.BadParameter(
            "Training uploads moved to cf collect --folder FOLDER --task TASK --train --destination NAME."
        )
    if dry_run:
        raise typer.BadParameter("--dry-run is no longer supported for submit.")
    task_id_base = name if name is not None else task_dir.resolve().name
    for label, value in (("folder", folder), ("task name", task_id_base)):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
            typer.echo(f"Invalid {label}: use letters, digits, '.', '_' or '-', starting with a letter or digit.", err=True)
            raise typer.Exit(2)
    cfg = load_config()
    from cosmosforge.core.structure import check_structure

    errors = check_structure(task_dir)
    if errors:
        for e in errors:
            typer.echo(f"structure error: {e}", err=True)
        raise typer.Exit(1)

    with _client(cfg) as c:
        expected_hash = None
        if replace:
            response = c.get(f"/folders/{quote(folder, safe='')}/task-hash",
                             params={"name": task_id_base})
            if response.status_code != 200:
                typer.echo(f"Cannot check replacement target: {response.text}", err=True)
                raise typer.Exit(1)
            expected_hash = response.json()["content_hash"]
            if expected_hash is None:
                typer.echo(f"Task {folder}/{task_id_base} does not exist; omit --replace to add it.", err=True)
                raise typer.Exit(1)
        with tempfile.TemporaryDirectory(prefix="cf-submit-") as tmp:
            tar_path = Path(tmp) / f"{task_id_base}.tar.gz"
            with Console(stderr=True).status(f"Packing {task_id_base}"):
                source = task_dir
                if auto_refine:
                    try:
                        source = refine_submission(task_dir, Path(tmp) / "refined", task_id_base)
                    except (OSError, RefineRejected) as exc:
                        typer.echo(f"Auto-refine {task_id_base}: {exc}", err=True)
                        raise typer.Exit(1) from exc
                with tarfile.open(tar_path, "w:gz") as tar:
                    tar.add(source, arcname=task_id_base)
            resp = upload_archive(c, tar_path, task_id_base, folder,
                                  conflict="write" if replace else None,
                                  expected_hash=expected_hash)
    if resp.status_code != 200:
        typer.echo(f"submit failed: {resp.text}", err=True)
        if resp.status_code == 409:
            typer.echo("Replacement requires --replace and an idle target. If the target changed during upload, inspect it before retrying.", err=True)
        elif resp.status_code == 404:
            typer.echo("Use an existing --folder, or create a batch with cf submit-folder PATH --name FOLDER.", err=True)
        raise typer.Exit(1)
    task_id = resp.json()["task_id"]
    typer.echo(f"TASK_ID={task_id}")


app.command("tbs-analyze")(tbs_analyze)
app.command("trace-audit")(trace_audit)
app.command("eval")(eval)
app.command("review")(eval)
app.command()(rollout)


@app.command()
def trace(
    run_id: str = typer.Argument(...),
    task: str = typer.Option(..., help="Task ID from the rollout report."),
    trial: int = typer.Option(1, min=1, help="Trial number."),
):
    """Print a Harbor trial trace as JSON or partial JSON Lines."""
    with _client(load_config()) as client:
        resp = client.get(f"/runs/{run_id}/trace", params={"task_id": task, "trial": trial})
    _print_json_or_error(resp)


@app.command()
def cancel(run_id: str = typer.Argument(..., help="RUN_ID to stop.")):
    """Cancel queued tasks and stop running Harbor attempts."""
    with _client(load_config()) as client:
        resp = client.post(f"/runs/{run_id}/cancel")
    _require_status(resp, "cancel")
    data = resp.json()
    typer.echo(f"{data['cancelled']} queued cancelled; {data['stopping']} running stopping")


@app.command()
def tasks(
    folder: str | None = typer.Option(None, help="Only tasks in this folder."),
    output: str = typer.Option("table", help="table or json."),
    names_only: bool = typer.Option(False, "--names-only", help="Print a JSON name list."),
    sort: str = typer.Option("uploaded", help="uploaded or name."),
):
    """List uploaded tasks, sizes, and associated run counts."""
    from cosmosforge.client.commands.catalog import browse

    browse(folder or None, output, names_only, sort)


@app.command()
def results(
    run_id: str = typer.Argument(..., help="Run ID from a submission or `cf runs`."),
    output: str = typer.Option("table", help="Display format: table or json."),
    details: bool = typer.Option(False, "--details", help="Show live logs, criteria, audit evidence and full errors."),
    overview: bool = typer.Option(False, "--overview", help="Priority-user access to any run's report."),
):
    """Show a run's progress and available reports."""
    validate_options(output)
    cfg = load_config()
    if getattr(cfg, "direct", False) and overview:
        raise typer.BadParameter("--overview is only available on the cloud service.")
    with _client(cfg) as c:
        resp = c.get(f"/overview/runs/{run_id}" if overview else f"/runs/{run_id}",
                     params={"include_progress": "true"})
    _require_status(resp)
    data = resp.json()
    if output == "table":
        from cosmosforge.client.panels import print_run_results
        print_run_results(run_id, data, details=details)
    else:
        from cosmosforge.client.ladder import add_ladder_checks
        typer.echo(json.dumps(data, ensure_ascii=False) if add_ladder_checks(data.get("report"))
                   else resp.text)


@app.command()
def artifacts(
    run_id: str = typer.Argument(..., help="RUN_ID from an evaluation or rollout."),
    limit: int = typer.Option(50, min=1, help="Maximum files to show."),
    output: str = typer.Option("table", help="Display format: table or json."),
):
    """List retained Harbor job files, including rubric reports and traces."""
    validate_options(output)
    path = f"/runs/{run_id}/artifacts"
    with _client(load_config()) as client:
        if output == "json":
            with client.stream("GET", path) as resp:
                if resp.status_code != 200:
                    resp.read()
                    _require_status(resp)
                for chunk in resp.iter_text():
                    typer.echo(chunk, nl=False)
                typer.echo()
            return
        resp = client.get(path, params={"limit": limit})
    _require_status(resp)
    listing = resp.json()
    files = listing["files"]
    table = Table("Path", "Bytes", box=None)
    for entry in files[:limit]:
        table.add_row(entry["path"], str(entry["bytes"]))
    Console().print(table)
    if listing.get("has_more") or len(files) > limit:
        typer.echo(f"Showing the first {limit}. Use --limit to show more or --output json for all files.")


@app.command()
def artifact(
    run_id: str = typer.Argument(...),
    path: str = typer.Argument(..., help="Relative path shown by `cf artifacts`."),
    output: Path = typer.Option(..., help="Local destination file."),
):
    """Download one retained Harbor job file."""
    with _client(load_config()) as client:
        resp = client.get(f"/runs/{run_id}/artifacts/{quote(path, safe='/')}")
    _require_status(resp)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(resp.content)
    typer.echo(str(output))


def _wait_for_run(c: httpx.Client, run_id: str) -> None:
    from rich.live import Live
    from cosmosforge.client.panels import print_run_results

    console = Console(stderr=True)
    display = (Live(console=console, transient=True, auto_refresh=False) if console.is_interactive
               else contextlib.nullcontext())
    with display as live:
        data = _poll_run(c, run_id, live)
    print_run_results(run_id, data)
    raise typer.Exit(0 if data["state"] == "done" and data.get("passed") else 1)


def _poll_run(c: httpx.Client, run_id: str, live) -> dict:
    from cosmosforge.client.formatting.live_progress import run_progress
    from cosmosforge.core.images.policy.dependencies import reported_dependency_error

    started = time.monotonic()
    last_progress = None
    shown_build_errors = set()
    while True:
        resp = c.get(f"/runs/{run_id}", params={"include_report": "false"})
        _require_status(resp, "poll")
        data = resp.json()
        state = data.get("state")
        if state in ("done", "error", "cancelled"):
            if data.get("report") is None:
                resp = c.get(f"/runs/{run_id}")
                _require_status(resp, "results fetch")
                data = resp.json()
            return data
        for task in data.get("tasks", []):
            error = task.get("error")
            key = task.get("job_key", task["task_id"]), error
            if key not in shown_build_errors and reported_dependency_error(error):
                typer.echo(f"{task['task_id']}: {error}", err=True)
                shown_build_errors.add(key)
        progress = (state, data.get("queued"), data.get("running"), data.get("completed"),
                    data.get("downloading", 0))
        if live and data.get("total"):
            live.update(run_progress(data, time.monotonic() - started), refresh=True)
        elif progress != last_progress:
            if data.get("total") is not None:
                downloading = min(data.get("downloading", 0), data["running"])
                typer.echo(f"{state}: {data['completed']}/{data['total']} complete, "
                           f"{data['running'] - downloading} running, "
                           f"{downloading} downloading, {data['queued']} queued")
            else:
                typer.echo(f"state: {state}")
            last_progress = progress
        time.sleep(POLL_INTERVAL)


def _require_status(response, action="request", expected=200):
    if response.status_code != expected:
        typer.echo(f"{action} failed: {response.text}", err=True)
        raise typer.Exit(1)


def _print_json_or_error(resp: httpx.Response) -> None:
    _require_status(resp)
    typer.echo(resp.text)


from cosmosforge.client.local.commands import register as register_local
register_local(app)


def main():
    app()


if __name__ == "__main__":
    main()
