"""`action-platform service` commands."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from action_platform.core.scaffold.catalog import load_matrix
from action_platform.core.scaffold.platform_services import (
    is_platform_service,
)
from action_platform.core.wiring import wired
from action_platform.remote.link import required
from action_platform.runtime.logging import logger

app = typer.Typer(
    help="Add application dependencies (database, cache, storage) to a project.",
    no_args_is_help=True,
)
console = Console()


@app.command("add")
def add(
    name: str = typer.Argument(..., help="postgres, redis, s3, secrets, ..."),
    provider: str | None = typer.Option(
        None, "--provider", help="docker, aws-rds, aws, ... (default: first listed)"
    ),
    project: Path = typer.Option(
        None, "--project", "-p", help="Project directory (default: cwd)"
    ),
    update: bool = typer.Option(False, "--update", help="Refresh the templates cache"),
    source: str | None = typer.Option(
        None,
        "--source",
        help="Another templates repository, url[@ref]; default is the official one",
    ),
) -> None:
    """Add services/<name>/ with up + link scripts to the checkout of an app and record it on the platform; a service the platform runs (secrets) is only recorded there."""
    target = (project or Path.cwd()).resolve()
    link = required(target)

    if is_platform_service(name):
        link.add_service(name, provider)
        logger.info("enabled platform service %s on %s", name, link.app.name)

        return

    repo, matrix = load_matrix(update=update, source=source)

    tables = wired.scaffolder().apply_service(
        repo, matrix.service(name), target, link.configuration(), provider=provider
    )
    link.configure({"services": tables["services"]})

    logger.info("added service %s to %s", name, target)


@app.command("list")
def list_() -> None:
    """List available services and their providers."""
    _, matrix = load_matrix()

    for service in matrix.services:
        console.print(
            f"[bold]{service.name}[/bold]  {service.description}  "
            f"[dim]({', '.join(service.providers)})[/dim]"
        )
