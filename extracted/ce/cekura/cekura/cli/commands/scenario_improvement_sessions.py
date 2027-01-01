"""Scenario improvement session commands — track iterative evaluator refinement."""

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

app = typer.Typer(help="Manage scenario improvement sessions.")

COLUMNS = ["id", "title", "status", "message_count", "created_at"]


@app.command("list")
def list_sessions(
    scenario_id: Optional[int] = typer.Option(None, "--scenario-id", help="Filter by scenario"),
    project_id: Optional[int] = typer.Option(None, "--project-id", help="Filter by project"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List scenario improvement sessions."""
    try:
        params = {
            k: v
            for k, v in {"scenario_id": scenario_id, "project_id": project_id}.items()
            if v is not None
        }
        client = get_client()
        data = client.scenario_improvement_sessions.list(**params)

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
            console.print("[dim]No improvement sessions found.[/dim]")
            return

        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_session(
    id: int = typer.Argument(help="Session ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get improvement session details."""
    try:
        client = get_client()
        data = client.scenario_improvement_sessions.get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("create")
def create_session(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with session data"),
    scenario_id: Optional[int] = typer.Option(None, "--scenario-id", help="Scenario to improve"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Create a scenario improvement session."""
    try:
        data = load_json_body(from_file)
        if scenario_id is not None:
            data["scenario"] = scenario_id

        if not data:
            print_error("Provide session data via --from-file or --scenario-id.")
            raise SystemExit(2)

        client = get_client()
        result = client.scenario_improvement_sessions.create(**data)
        print_success("Improvement session created.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("update")
def update_session(
    id: int = typer.Argument(help="Session ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with fields to update"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Update a scenario improvement session (partial update)."""
    try:
        data = load_json_body(from_file)

        if not data:
            print_error("Provide fields to update via --from-file.")
            raise SystemExit(2)

        client = get_client()
        result = client.scenario_improvement_sessions.update(id, **data)
        print_success(f"Session {id} updated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
