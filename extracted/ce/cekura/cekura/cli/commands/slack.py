"""Slack commands — inspect connected Slack workspaces."""

from __future__ import annotations

from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import console, print_error, print_json, print_output

app = typer.Typer(help="Inspect connected Slack workspaces.")

COLUMNS = ["id", "team_name", "channel_id", "is_verified"]


@app.command("workspaces")
def list_workspaces(
    organization_id: Optional[int] = typer.Option(None, "--organization-id", help="Filter by organization"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
) -> None:
    """List Slack workspaces connected to the organization."""
    try:
        params = {"organization_id": organization_id} if organization_id is not None else {}
        client = get_client()
        data = client.slack.list_workspaces(**params)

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
            console.print("[dim]No Slack workspaces found.[/dim]")
            return

        print_output(items, format="table", columns=COLUMNS)
    except Exception as e:
        print_error(str(e))
        raise SystemExit(2)
