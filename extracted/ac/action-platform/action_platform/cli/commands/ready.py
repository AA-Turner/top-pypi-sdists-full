"""`action-platform pull-requests ready` command: mark a draft pull request ready for review through the hosted platform."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.markup import escape

from action_platform.cli.commands.agents import SESSION_ID, in_session
from action_platform.cli.commands.deploy import _remote_app

console = Console()


def run(
    number: int = typer.Argument(..., help="The pull request number"),
    app: str | None = typer.Option(
        None,
        "--app",
        help="App id or name on the platform; default: this repository's project name",
    ),
    session: str | None = SESSION_ID,
) -> None:
    """Mark a draft pull request ready for review; one already ready is left as it is."""
    remote, _, row = _remote_app(app)
    answer = remote.ready_pr(row.registry_id, number, **in_session(session))
    state = "marked ready" if answer.was_draft else "already ready"

    console.print(
        f"[bold]#{answer.number}[/bold] {escape(answer.head)} → {escape(answer.base)} "
        f"[green]{state}[/green] {escape(answer.url)}"
    )
