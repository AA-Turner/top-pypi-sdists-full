"""Billing info commands."""

from __future__ import annotations

import typer

from cekura.cli._client import get_client
from cekura.cli._output import print_error, print_output

app = typer.Typer(help="View billing info.")


@app.command("info")
def billing_info(
    format: str = typer.Option("table", "--format", "-f"),
) -> None:
    """Show billing info for the current organization.

    Note: this endpoint requires an **organization-scoped API key** —
    the backend determines the org from the API key. OAuth bearer
    (``cekura auth login``) and project-scoped API keys are not
    sufficient. Set ``CEKURA_API_KEY`` to an org-scoped key.
    """
    try:
        client = get_client()
        data = client.billing.info()
        print_output(data, format=format)
    except Exception as e:
        msg = str(e)
        if "API key authentication required" in msg or "401" in msg:
            print_error(
                "Billing info is only accessible with an organization-scoped API key. "
                "Set CEKURA_API_KEY to an org-scoped key and retry. "
                "OAuth bearer (auth login) is not supported by this endpoint."
            )
            raise SystemExit(2)
        print_error(msg)
        raise SystemExit(2)
