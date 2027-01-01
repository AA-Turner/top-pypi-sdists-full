"""Alert management commands — configure and review observability alerts."""

from __future__ import annotations

from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import (
    console,
    load_json_body,
    print_error,
    print_json,
    print_output,
    print_success,
)

app = typer.Typer(help="Configure and review observability alerts.")

COLUMNS = ["id", "name", "source_object_name", "threshold", "enabled", "created_at"]


@app.command("list")
def list_alerts(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Filter by agent"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List configured alerts."""
    try:
        params = {
            k: v
            for k, v in {"project_id": project_id, "agent_id": agent_id}.items()
            if v is not None
        }
        client = get_client()
        data = client.alerts.list(**params)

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
            console.print("[dim]No alerts found.[/dim]")
            return

        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_alert(
    id: int = typer.Argument(help="Alert ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get alert details."""
    try:
        client = get_client()
        data = client.alerts.get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("review")
def review_alerts(
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Retrieve the alert review summary."""
    try:
        params = {"project_id": project_id} if project_id is not None else {}
        client = get_client()
        data = client.alerts.review(**params)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("create")
def create_alert(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with alert data"),
    name: Optional[str] = typer.Option(None, "--name", help="Alert name"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Create an alert."""
    try:
        data = load_json_body(from_file)
        if name:
            data["name"] = name

        if not data:
            print_error("Provide alert data via --from-file or flags.")
            raise SystemExit(2)

        client = get_client()
        result = client.alerts.create(**data)
        print_success("Alert created.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("update")
def update_alert(
    id: int = typer.Argument(help="Alert ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with fields to update"),
    name: Optional[str] = typer.Option(None, "--name", help="New name"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Update an alert (partial update)."""
    try:
        data = load_json_body(from_file)
        if name:
            data["name"] = name

        if not data:
            print_error("Provide at least one field to update.")
            raise SystemExit(2)

        client = get_client()
        result = client.alerts.update(id, **data)
        print_success(f"Alert {id} updated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("delete")
def delete_alert(
    id: int = typer.Argument(help="Alert ID"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
) -> None:
    """Delete an alert."""
    try:
        if not yes:
            typer.confirm(f"Delete alert {id}?", abort=True)
        client = get_client()
        client.alerts.delete(id)
        print_success(f"Alert {id} deleted.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
