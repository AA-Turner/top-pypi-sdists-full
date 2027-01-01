"""Critical metric scenario commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import console, print_error, print_json, print_output, print_success

app = typer.Typer(help="Read and update critical-metric-scenarios.")

COLUMNS = ["id", "metric", "scenario", "status", "created_at"]


@app.command("list")
def list_items(
    format: str = typer.Option("table", "--format", "-f"),
    metric_id: Optional[int] = typer.Option(None, "--metric-id"),
    project_id: Optional[int] = typer.Option(None, "--project-id"),
) -> None:
    """List critical-metric-scenarios."""
    try:
        params = {}
        if metric_id:
            params["metric_id"] = metric_id
        if project_id:
            params["project_id"] = project_id
        client = get_client()
        data = client.critical_metric_scenarios.list(**params)
        if format == "json":
            print_json(data)
            return
        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No items found.[/dim]")
            return
        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("update")
def update(
    id: int = typer.Argument(help="Critical-metric-scenario ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    status: Optional[str] = typer.Option(None, "--status"),
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Partial-update a critical-metric-scenario entry."""
    try:
        data: dict = {}
        if from_file:
            path = Path(from_file)
            if not path.exists():
                print_error(f"File not found: {from_file}")
                raise SystemExit(2)
            data = json.loads(path.read_text())
        if json_str:
            data.update(json.loads(json_str))
        if status:
            data["status"] = status
        if not data:
            print_error("Provide fields via --status, --from-file, or --json.")
            raise SystemExit(2)
        client = get_client()
        result = client.critical_metric_scenarios.update(id, **data)
        print_success(f"Critical-metric-scenario {id} updated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
