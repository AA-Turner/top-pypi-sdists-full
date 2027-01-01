"""Project management commands."""

from __future__ import annotations

import typer

from cekura.cli._client import get_client
from cekura.cli._output import print_error, print_output

app = typer.Typer(help="Manage projects.")

COLUMNS = ["id", "name"]


@app.command("list")
def list_projects(
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List all projects."""
    try:
        from cekura.cli._config import apply_scope_defaults
        client = get_client()
        params = apply_scope_defaults({})
        data = client.projects.list(**params)
        print_output(data, format=format, columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)


@app.command("get")
def get_project(
    id: int = typer.Argument(help="Project ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """Get project details."""
    try:
        client = get_client()
        data = client.projects.get(id)
        print_output(data, format=format)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
