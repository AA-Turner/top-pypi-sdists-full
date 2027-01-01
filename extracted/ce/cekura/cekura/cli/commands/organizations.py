"""Organization commands."""

from __future__ import annotations

import typer

from cekura.cli._client import get_client
from cekura.cli._output import console, print_error, print_json, print_output

app = typer.Typer(help="List the current user's organizations.")

COLUMNS = ["id", "name", "role", "created_at"]


@app.command("list")
def list_organizations(
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """List organizations the current user belongs to (requires bearer-token auth)."""
    try:
        client = get_client()
        data = client.organizations.list()
        if format == "json":
            print_json(data)
            return
        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No organizations found.[/dim]")
            return
        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
