"""API key commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from cekura.cli._client import get_client
from cekura.cli._output import print_error, print_output, print_success

app = typer.Typer(help="Create Cekura API keys (requires bearer-token auth).")


@app.command("create")
def create_api_key(
    name: Optional[str] = typer.Option(None, "--name"),
    from_file: Optional[str] = typer.Option(None, "--from-file"),
    json_str: Optional[str] = typer.Option(None, "--json"),
    format: str = typer.Option("json", "--format", "-f"),
) -> None:
    """Create a new API key. Requires bearer-token authentication."""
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
        if name:
            data["name"] = name
        client = get_client()
        result = client.api_keys.create(**data)
        print_success("API key created.", json_mode=(format == "json"))
        print_output(result, format=format)
    except SystemExit:
        raise
    except Exception as e:
        msg = str(e)
        # Backend's UserAPIKey ViewSet only accepts SupabaseAuthentication +
        # APIKeyAuthentication — minting new keys via OAuth bearer is intentionally
        # blocked. The default 401 message ("Check your CEKURA_API_KEY") misleads
        # OAuth users, so rewrite it.
        if "Authentication failed" in msg or "401" in msg or "Invalid token" in msg:
            print_error(
                "API key creation is not allowed via OAuth bearer or API-key auth. "
                "Mint new keys from the Cekura web app (Settings → API Keys) while "
                "logged in with your Supabase session."
            )
            raise SystemExit(2)
        print_error(msg)
        raise SystemExit(2)
