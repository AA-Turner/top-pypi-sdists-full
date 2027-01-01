"""Phone number commands."""

from __future__ import annotations

from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import console, print_error, print_json, print_output

app = typer.Typer(help="Phone number tooling.")

COLUMNS = ["id", "phone_number", "agent", "phone_number_id", "created_at"]


@app.command("inbound")
def inbound(
    format: str = typer.Option("table", "--format", "-f"),
    project_id: Optional[int] = typer.Option(None, "--project-id"),
    agent_id: Optional[int] = typer.Option(None, "--agent-id"),
) -> None:
    """List inbound phone numbers."""
    try:
        params = {}
        if project_id:
            params["project_id"] = project_id
        if agent_id:
            params["agent_id"] = agent_id
        client = get_client()
        data = client.phone_numbers.inbound(**params)
        if format == "json":
            print_json(data)
            return
        items = data["results"] if isinstance(data, dict) and "results" in data else data
        if not items:
            console.print("[dim]No inbound phone numbers found.[/dim]")
            return
        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
