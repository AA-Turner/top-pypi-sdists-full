"""Cron job management commands — schedule recurring evaluation runs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import console, print_error, print_json, print_output, print_success

app = typer.Typer(help="Schedule recurring evaluation runs.")

COLUMNS = ["id", "name", "crontab_expression", "agent", "is_active", "created_at"]


@app.command("list")
def list_cron_jobs(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Filter by agent"),
    organization_id: Optional[int] = typer.Option(None, "--organization-id", help="Filter by organization"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List scheduled cron jobs.

    Backend requires at least one of: --project-id, --agent-id, or --organization-id.
    """
    try:
        params = {
            k: v
            for k, v in {
                "project_id": project_id,
                "agent_id": agent_id,
                "organization_id": organization_id,
            }.items()
            if v is not None
        }
        if not params:
            print_error("Provide one of --project-id, --agent-id, or --organization-id.")
            raise SystemExit(2)
        client = get_client()
        data = client.cron_jobs.list(**params)

        if format == "json":
            print_json(data)
            return

        if isinstance(data, dict) and "results" in data:
            items = data["results"]
        elif isinstance(data, list):
            items = data
        else:
            items = []

        if not items:
            console.print("[dim]No cron jobs found.[/dim]")
            return

        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_cron_job(
    id: int = typer.Argument(help="Cron job ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get cron job details."""
    try:
        client = get_client()
        data = client.cron_jobs.get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("create")
def create_cron_job(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with cron job data"),
    name: Optional[str] = typer.Option(None, "--name", help="Cron job name"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Agent ID"),
    schedule: Optional[str] = typer.Option(None, "--schedule", help='Cron expression (e.g. "0 9 * * 1" for every Monday at 9am)'),
    crontab_expression: Optional[str] = typer.Option(None, "--crontab-expression", hidden=True),
    scenario_ids: Optional[str] = typer.Option(None, "--scenario-ids", help="Comma-separated scenario IDs to run"),
    tags: Optional[str] = typer.Option(None, "--tags", help="Comma-separated tags to select scenarios"),
    mode: Optional[str] = typer.Option(None, "--mode", help="Execution mode: voice, text, sip, livekit_v2, pipecat_v2"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Schedule a recurring evaluation run."""
    try:
        data: dict = {}
        if from_file:
            path = Path(from_file)
            if not path.exists():
                print_error(f"File not found: {from_file}")
                raise SystemExit(2)
            data = json.loads(path.read_text())
        if name:
            data["name"] = name
        if agent_id:
            data["agent"] = agent_id
        expr = crontab_expression or schedule
        if expr:
            data["crontab_expression"] = expr
        if scenario_ids:
            data["scenarios"] = [int(x.strip()) for x in scenario_ids.split(",")]
        if tags:
            data["tags"] = [t.strip() for t in tags.split(",")]
        if mode:
            data["execution_mode"] = mode

        if not data:
            print_error("Provide cron job data via --from-file or flags.")
            raise SystemExit(2)

        client = get_client()
        result = client.cron_jobs.create(**data)
        print_success("Cron job created.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("update")
def update_cron_job(
    id: int = typer.Argument(help="Cron job ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with fields to update"),
    name: Optional[str] = typer.Option(None, "--name", help="New name"),
    schedule: Optional[str] = typer.Option(None, "--schedule", help="New cron expression (e.g. '0 9 * * 1')"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Update a cron job (partial update)."""
    try:
        data: dict = {}
        if from_file:
            path = Path(from_file)
            if not path.exists():
                print_error(f"File not found: {from_file}")
                raise SystemExit(2)
            data = json.loads(path.read_text())
        if name:
            data["name"] = name
        if schedule:
            data["crontab_expression"] = schedule

        if not data:
            print_error("Provide at least one field to update.")
            raise SystemExit(2)

        client = get_client()
        result = client.cron_jobs.update(id, **data)
        print_success(f"Cron job {id} updated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("delete")
def delete_cron_job(
    id: int = typer.Argument(help="Cron job ID"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
) -> None:
    """Delete a cron job."""
    try:
        if not yes:
            typer.confirm(f"Delete cron job {id}?", abort=True)
        client = get_client()
        client.cron_jobs.delete(id)
        print_success(f"Cron job {id} deleted.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
