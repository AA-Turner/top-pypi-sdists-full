"""`action-platform projects …` — a project on the hosted platform: archiving and reactivating it."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.markup import escape

from action_platform.remote.catalog import org_of, project_of
from action_platform.remote.client import Remote

app = typer.Typer(
    help="A project on the platform: archiving and reactivating it.",
    no_args_is_help=True,
)
console = Console()
PROJECT_HELP = "Project id or slug"
REACTIVATE = typer.Option(
    False, "--reactivate", help="Reactivate an archived project instead"
)
ORGANIZATION = typer.Option(
    None,
    "--organization",
    help="Organization id or slug, for a token that spans every one",
)


def _archive(project: str, archived: bool, organization: str | None = None) -> None:
    remote = Remote.from_credentials()
    row = project_of(remote, project, organization, archived="include")
    remote.archive_project(row.id, archived, org_of(row))
    console.print(f"{escape(row.name)} {'archived' if archived else 'reactivated'}")


@app.command("archive")
def archive(
    project: str = typer.Argument(..., help=PROJECT_HELP),
    reactivate: bool = REACTIVATE,
    organization: str | None = ORGANIZATION,
) -> None:
    """Archive the project with every app inside it: they leave insights, delivery, risk and readiness totals, security counts and scans, scheduled jobs and CI-driven actions; their history stays. --reactivate brings it back."""
    _archive(project, not reactivate, organization)
