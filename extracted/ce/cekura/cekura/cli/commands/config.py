"""Config commands — get, set, path."""

from __future__ import annotations

from typing import Optional

import typer

from cekura.cli._config import get_config, get_config_path, set_config
from cekura.cli._output import console

app = typer.Typer(help="CLI configuration management.")


@app.command("get")
def config_get(
    key: Optional[str] = typer.Argument(None, help="Config key to retrieve. Omit to show all."),
) -> None:
    """Get a config value or show all config."""
    if key:
        value = get_config(key)
        if value is None:
            console.print(f"[dim]Key '{key}' not set.[/dim]")
        else:
            console.print(value)
    else:
        config = get_config()
        if config:
            for k, v in config.items():
                if k == "api_key":
                    v = v[:4] + "..." + v[-4:] if len(v) > 8 else "****"
                console.print(f"[bold]{k}:[/bold] {v}")
        else:
            console.print("[dim]No configuration set.[/dim]")


@app.command("set")
def config_set(
    key: str = typer.Argument(help="Config key"),
    value: str = typer.Argument(help="Config value"),
) -> None:
    """Set a config value."""
    set_config(key, value)
    console.print(f"Set {key} = {value}")


@app.command()
def path() -> None:
    """Show config file location."""
    console.print(str(get_config_path()))
