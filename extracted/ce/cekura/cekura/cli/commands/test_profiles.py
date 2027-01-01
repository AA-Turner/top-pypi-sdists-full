"""Test profile management commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import console, print_error, print_json, print_output, print_success

app = typer.Typer(help="Manage reusable test configuration profiles.")

COLUMNS = ["id", "name", "agent", "created_at"]


@app.command("list")
def list_test_profiles(
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Filter by agent"),
) -> None:
    """List test profiles."""
    try:
        client = get_client()
        params = {}
        if agent_id:
            params["agent_id"] = agent_id
        data = client.test_profiles.list(**params)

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
            console.print("[dim]No test profiles found.[/dim]")
            return

        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_test_profile(
    id: int = typer.Argument(help="Test profile ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get test profile details."""
    try:
        client = get_client()
        data = client.test_profiles.get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("create")
def create_test_profile(
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with profile data"),
    name: Optional[str] = typer.Option(None, "--name", help="Profile name"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id", help="Agent ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Create a new test profile."""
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

        if not data:
            print_error("Provide profile data via --from-file or flags.")
            raise SystemExit(2)

        client = get_client()
        result = client.test_profiles.create(**data)
        print_success("Test profile created.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("update")
def update_test_profile(
    id: int = typer.Argument(help="Test profile ID"),
    from_file: Optional[str] = typer.Option(None, "--from-file", help="Path to JSON file with fields to update"),
    name: Optional[str] = typer.Option(None, "--name", help="New profile name"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Update a test profile (partial update)."""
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

        if not data:
            print_error("Provide at least one field to update.")
            raise SystemExit(2)

        client = get_client()
        result = client.test_profiles.update(id, **data)
        print_success(f"Test profile {id} updated.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("delete")
def delete_test_profile(
    id: int = typer.Argument(help="Test profile ID"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
) -> None:
    """Delete a test profile."""
    try:
        if not yes:
            typer.confirm(f"Delete test profile {id}?", abort=True)
        client = get_client()
        client.test_profiles.delete(id)
        print_success(f"Test profile {id} deleted.")
    except typer.Abort:
        console.print("[dim]Aborted.[/dim]")
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
