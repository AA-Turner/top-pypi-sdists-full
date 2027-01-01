"""Predefined metric template commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import console, print_error, print_json, print_output, print_success

app = typer.Typer(help="Browse the predefined-metrics catalog.")

COLUMNS = ["id", "name", "slug", "description"]


@app.command("list")
def list_predefined(
    format: str = typer.Option("table", "--format", "-f"),
    project_id: Optional[int] = typer.Option(None, "--project-id"),
) -> None:
    """List predefined metric templates."""
    try:
        params = {}
        if project_id:
            params["project_id"] = project_id
        client = get_client()
        data = client.predefined_metrics.list(**params)
        if format == "json":
            print_json(data)
            return
        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No predefined metrics found.[/dim]")
            return
        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("copy")
def copy_predefined(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with request body"),
    ids: Optional[str] = typer.Option(None, "--ids", help="Comma-separated predefined metric IDs to copy"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Target agent ID"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Target project ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Copy predefined metrics into a project/agent as custom metrics."""
    try:
        data: dict = {}
        if from_file:
            path = Path(from_file)
            if not path.exists():
                print_error(f"File not found: {from_file}")
                raise SystemExit(2)
            data = json.loads(path.read_text())
        if ids:
            data["predefined_metric_ids"] = [int(x.strip()) for x in ids.split(",")]
        if agent_id:
            data["agent_id"] = agent_id
        if project_id:
            data["project_id"] = project_id
        if not data:
            print_error("Provide request data via --from-file or --ids.")
            raise SystemExit(2)
        client = get_client()
        result = client.predefined_metrics.copy(**data)
        print_success("Predefined metrics copied.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
