"""Server-side CLI (`cf-server`), invoked over SSH by the client."""

from __future__ import annotations

import json
import os
import signal
from datetime import datetime, timezone
from pathlib import Path

import typer

from cosmosforge import config
from cosmosforge.core.checks import parse_checks
from cosmosforge.core.evaluation import evaluate_task
from cosmosforge.server import store

app = typer.Typer(no_args_is_help=True)


def _provider_admin(name, action, limit=None):
    from cosmosforge.server.queue.admission import probes, providers

    if name not in providers.NAMES:
        raise typer.BadParameter("Expected bingxing or deepseek")
    try:
        providers.configure(name, action, limit)
        if action in ("probe", "enable"):
            probes.probe(name, force=True)
        provider_status()
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc


@app.command()
def provider_status():
    """Show current DeepSeek channel health and occupancy."""
    from cosmosforge.server.queue.admission import providers
    with providers.connect() as db:
        typer.echo(json.dumps(providers.status(db), indent=2))


@app.command()
def provider_probe(name: str):
    """Probe a channel now, respecting administrative disables."""
    _provider_admin(name, "probe")


@app.command()
def provider_enable(name: str):
    """Probe and reopen a channel."""
    _provider_admin(name, "enable")


@app.command()
def provider_disable(name: str):
    """Stop sending new work to a channel."""
    _provider_admin(name, "disable")


@app.command()
def provider_limit(name: str, limit: int):
    """Set the Bingxing slot cap."""
    _provider_admin(name, "limit", limit)


@app.command()
def deepseek_provider(
    both: str | None = typer.Argument(None, help="Set both workloads to deepseek or bingxing."),
    review: str | None = typer.Option(None, help="Preferred review provider."),
    rollout: str | None = typer.Option(None, help="Preferred rollout provider."),
):
    """Show or atomically change DeepSeek routing for future trials."""
    import fcntl
    from cosmosforge.core.providers import deepseek_config as cfg

    if both is not None and (review is not None or rollout is not None):
        raise typer.BadParameter("Choose one provider for both or use the per-workload options")
    path = cfg.config_path()
    try:
        if both is None and review is None and rollout is None:
            data = cfg.load()
        else:
            with path.with_suffix(".lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                if both is not None:
                    data = dict.fromkeys(cfg.WORKLOADS, both)
                else:
                    data = {} if review is not None and rollout is not None else cfg.load() or {}
                    if review is not None:
                        data["review"] = review
                    if rollout is not None:
                        data["rollout"] = rollout
                cfg.save(data)
    except (OSError, ValueError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(json.dumps({"path": str(path), "preferences": data}))


@app.command()
def receive(
    user: str = typer.Argument(...),
    task_id: str = typer.Argument(...),
    tar_path: Path = typer.Argument(..., help="Path to uploaded tar.gz."),
    original_name: str = typer.Argument(""),
):
    """Extract an uploaded bundle, validate structure, register the task."""
    if config.task_dir(user, task_id).exists():
        typer.echo(f"task already exists: {user}/{task_id}", err=True)
        raise typer.Exit(1)
    payload = store.save_upload(tar_path, user, task_id, original_name or task_id)
    from cosmosforge.core.structure import check_structure

    errors = check_structure(payload)
    if errors:
        for e in errors:
            typer.echo(f"structure error: {e}", err=True)
        import shutil

        shutil.rmtree(config.task_dir(user, task_id))
        raise typer.Exit(1)
    typer.echo(f"TASK_ID={task_id}")
    typer.echo(f"task {task_id} received for user {user}, payload: {payload}")


@app.command()
def eval(
    user: str = typer.Argument(...),
    task_id: str = typer.Argument(...),
    check: list[str] = typer.Option(None, "--check", help="Checks, comma-separated or repeated."),
):
    """Run selected checks; default is oracle-nop."""
    try:
        selected = parse_checks(check)
    except ValueError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    try:
        task_dir = store.find_task_payload(user, task_id)
    except FileNotFoundError as e:
        typer.echo(str(e), err=True)
        raise typer.Exit(1)

    run_id = store.new_run_id()
    run_path = config.run_dir(run_id)
    store.save_run_meta(run_id, {
        "user": user,
        "task_id": task_id,
        "kind": "eval",
        "checks": selected,
        "started_at": datetime.now(timezone.utc).isoformat(),
    })

    jobs_dir = run_path / "harbor"
    report = evaluate_task(task_id, task_dir, jobs_dir, selected)
    out = store.save_report(run_id, report.to_json())

    typer.echo(f"RUN_ID={run_id}")
    typer.echo(report.to_json())
    typer.echo(f"harbor artifacts: {jobs_dir / 'cosmosforge-eval'}", err=True)
    typer.echo(f"report saved to {out}", err=True)
    if not report.passed:
        raise typer.Exit(1)


@app.command()
def tasks(
    user: str = typer.Argument(...),
):
    """List tasks for a user."""
    for t in store.list_tasks(user):
        typer.echo(t)


@app.command()
def runs():
    """List all run IDs."""
    for r in store.list_runs():
        typer.echo(r)


@app.command()
def report(
    run_id: str = typer.Argument(...),
):
    """Print the stored report for a run."""
    path = config.report_path(run_id)
    if not path.is_file():
        typer.echo(f"report not found: {path}", err=True)
        raise typer.Exit(1)
    typer.echo(path.read_text())


@app.command()
def provision_user(
    user: str = typer.Argument(...),
):
    """Create or show the API token for a user. Called once via SSH at cf init."""
    import secrets

    token_path = config.USERS_DIR / user / "token"
    token_path.parent.mkdir(parents=True, exist_ok=True)
    if not token_path.is_file():
        token_path.write_text(secrets.token_urlsafe(32))
        token_path.chmod(0o600)
    typer.echo(f"TOKEN={token_path.read_text().strip()}")


@app.command()
def serve_provision():
    """Serve SSH account token provisioning through a local Unix socket."""
    from cosmosforge.server.provision import serve as serve_tokens

    serve_tokens()


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1"),
    port: int = typer.Option(18080),
    read_only: bool = typer.Option(False, "--read-only", help="Serve reads without starting workers."),
    api_only: bool = typer.Option(False, "--api-only", help="Serve HTTP without starting workers."),
):
    """Run the resident HTTP evaluation service."""
    import uvicorn

    from cosmosforge.server.api import app as api_app

    if read_only and api_only:
        raise typer.BadParameter("Choose either --read-only or --api-only")
    target = api_app
    if read_only:
        api_app.state.read_only = True
        target = _read_only_app(api_app)
    else:
        from cosmosforge.server.storage.maintenance import start
        start()
        if api_only:
            api_app.state.api_only = True
            target = _track_writer_requests(api_app)
        else:
            _validate_worker_generation()
    uvicorn.run(target, host=host, port=port, **({"lifespan": "off"} if read_only or api_only else {}))


def _track_writer_requests(api_app):
    api_app.state.active_requests = 0

    async def endpoint(scope, receive, send):
        tracked = scope["type"] == "http" and scope["path"] != "/readyz"
        if tracked:
            api_app.state.active_requests += 1
        try:
            await api_app(scope, receive, send)
        finally:
            if tracked:
                api_app.state.active_requests -= 1

    return endpoint


def _read_only_app(api_app):
    from starlette.responses import JSONResponse

    async def endpoint(scope, receive, send):
        if scope["type"] == "http" and scope["method"] not in {"GET", "HEAD", "OPTIONS"}:
            response = JSONResponse({"detail": "This server is read-only."}, status_code=405)
            await response(scope, receive, send)
        else:
            await api_app(scope, receive, send)

    return endpoint

def _postgres_command(name, requirement, *args, **kwargs):
    if not os.environ.get("COSMOSFORGE_DATABASE_URL"):
        raise typer.BadParameter(requirement + " COSMOSFORGE_DATABASE_URL")
    from cosmosforge.server.queue import postgres_queue
    try:
        return getattr(postgres_queue, name)(*args, **kwargs)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc


def _validate_worker_generation():
    if "COSMOSFORGE_WORKER_GENERATION" in os.environ:
        _postgres_command("worker_generation", "Worker generations require")


@app.command()
def worker():
    """Consume queued tasks without running an HTTP server."""
    from cosmosforge.server.execution.consumer import Worker

    _validate_worker_generation()
    consumer = Worker()

    def drain(signum, frame):
        consumer.stop.set()

    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, drain)
    from cosmosforge.core.rollouts.model_lookup import serve

    with serve():
        consumer.start()
        typer.echo(f"Worker ready (PID {os.getpid()})")
        consumer.wait()


@app.command()
def activate_workers(
    generation: str = typer.Argument(..., help="Generation allowed to claim new jobs."),
    expected: str = typer.Option(..., "--from", help="Currently active generation."),
):
    """Route new PostgreSQL job claims to a staged service generation."""
    _postgres_command("activate_workers", "Worker activation requires", generation, expected=expected)
    typer.echo(f"Active worker generation: {generation}")


@app.command()
def recover_worker(pid: int = typer.Argument(..., min=2, help="PID of a stopped local worker.")):
    """Schedule interrupted PostgreSQL attempts for fenced recovery."""
    count = _postgres_command("recover_stopped_worker", "Worker recovery requires", pid)
    typer.echo(f"Scheduled {count} attempt(s) for recovery.")


@app.command()
def retry_rollout_trial(run_id: str, task_id: str, trial: int = typer.Option(..., min=1)):
    """Queue one failed rollout trial as a linked recovery run."""
    from fastapi import HTTPException
    from cosmosforge.server.execution.manual_retry import retry_trial

    if not os.environ.get("COSMOSFORGE_DATABASE_URL"):
        raise typer.BadParameter("Rollout trial recovery requires COSMOSFORGE_DATABASE_URL")
    try:
        result = retry_trial(run_id, task_id, trial)
    except (ValueError, HTTPException, FileNotFoundError) as exc:
        raise typer.BadParameter(str(getattr(exc, "detail", exc))) from exc
    typer.echo(json.dumps(result))


def main():
    app()


if __name__ == "__main__":
    main()
