"""`action-platform pull-requests <verb>` — open a pull request, mark it ready and merge it."""

from __future__ import annotations

import typer

from action_platform.cli.commands import (
    merge as merge_cmd,
    pr as pr_cmd,
    ready as ready_cmd,
)

app = typer.Typer(
    help="Pull requests of the app: open one for the current branch, mark a draft ready, merge it once the gates pass.",
    no_args_is_help=True,
)

app.command("open")(pr_cmd.run)
app.command("ready")(ready_cmd.run)
app.command("merge")(merge_cmd.run)
