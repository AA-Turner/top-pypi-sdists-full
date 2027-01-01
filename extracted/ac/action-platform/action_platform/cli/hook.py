"""The app a git hook shim runs: `hook` alone, without the commands it never reaches."""

from __future__ import annotations

import typer

from action_platform.cli.commands import gitflow

app = typer.Typer(name="action-platform", pretty_exceptions_enable=False)


@app.callback()
def main() -> None:
    """Run what a git hook asks for."""


app.command("hook")(gitflow.hook)
