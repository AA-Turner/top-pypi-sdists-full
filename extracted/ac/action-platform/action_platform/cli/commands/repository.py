"""`action-platform repository <verb>` — an app's repository on its code host."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.markup import escape

from action_platform.cli.apply import DRY_RUN, YES, confirmed
from action_platform.cli.commands import deploy as deploy_cmd
from action_platform.remote.schemas import ApprovalHeld, Repository

console = Console()

app = typer.Typer(
    help="An app's repository on its code host: visibility, description, homepage and topics.",
    no_args_is_help=True,
)


def show(row: Repository) -> None:
    console.print(
        f"[bold]{escape(row.repository)}[/bold] {escape(row.visibility)} "
        f"[dim]{escape(row.url)}[/dim]"
    )
    console.print(f"  description: {escape(row.description or '-')}")

    if row.homepage is not None:
        console.print(f"  homepage: {escape(row.homepage or '-')}")

    if row.topics is not None:
        console.print(f"  topics: {escape(', '.join(row.topics) or '-')}")


def get(app_: str | None = deploy_cmd.APP) -> None:
    """The repository as the code host has it now."""
    remote, project, row = deploy_cmd._remote_app(app_)
    show(remote.repository(project.id, row.id))


def update(
    visibility: str | None = typer.Option(
        None, "--visibility", help="public, private or internal; needs --confirm"
    ),
    description: str | None = typer.Option(
        None, "--description", help="Empty clears it"
    ),
    homepage: str | None = typer.Option(
        None, "--homepage", help="An http(s) URL; empty clears it"
    ),
    topic: list[str] | None = typer.Option(
        None, "--topic", help="Repeat for each; replaces every topic"
    ),
    no_topics: bool = typer.Option(False, "--no-topics", help="Remove every topic"),
    confirm: str = typer.Option(
        "",
        "--confirm",
        help="The repository's full name, required with --yes to change visibility",
    ),
    yes: bool = YES,
    dry_run: bool = DRY_RUN,
    app_: str | None = deploy_cmd.APP,
) -> None:
    """Change the repository's settings (needs app.configure; visibility needs project.manage). A dry run unless --yes."""
    yes = confirmed(yes, dry_run)

    if no_topics and topic:
        raise typer.BadParameter("--topic and --no-topics are opposites: give one")

    changes = {
        "visibility": visibility,
        "description": description,
        "homepage": homepage,
        "topics": [] if no_topics else (topic or None),
    }

    if all(value is None for value in changes.values()):
        raise typer.BadParameter("nothing to change: give at least one setting")

    remote, project, row = deploy_cmd._remote_app(app_)
    answer = remote.update_repository(project.id, row.id, changes, confirm, not yes)

    if isinstance(answer, ApprovalHeld):
        console.print(escape(answer.message))

        return

    for name, change in answer.changes.items():
        console.print(
            escape(f"{name}: {change.before or '-'} -> {change.after or '-'}")
        )

    if not answer.changes:
        console.print("nothing differs")
    elif answer.applied:
        console.print(f"updated {escape(answer.repository)}")
    else:
        needed = (
            f" --confirm {answer.repository}" if "visibility" in answer.changes else ""
        )
        console.print(escape(f"dry run: run again with --yes{needed} to change it"))


app.command("get")(get)
app.command("update")(update)
