"""`action-platform domains <verb>` — an app's domains: hostname, scope, criticality and whether a person (`manual`) or the platform's deploys (`automatic`) keep it."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.markup import escape

from action_platform.cli.apply import DRY_RUN, YES, confirmed
from action_platform.cli.commands import deploy as deploy_cmd
from action_platform.remote.client import Remote
from action_platform.remote.schemas import DomainRow

console = Console()

app = typer.Typer(
    help="An app's domains: hostnames per scope with a criticality, kept by hand or by the platform from each deploy.",
    no_args_is_help=True,
)

CRITICALITIES = ("low", "medium", "high")
CONNECTION = typer.Option(
    None,
    "--connection",
    help="A domain connection id from `domains connections` that keeps the DNS record; the default one when left out",
)
DOMAIN = typer.Argument(..., help="A domain id from `domains list`, or its hostname")


def _app(app_: str | None) -> tuple[Remote, str, str]:
    remote, project, row = deploy_cmd._remote_app(app_)

    return remote, project.id, row.id


def _criticality(value: str | None) -> str | None:
    if value is not None and value not in CRITICALITIES:
        raise typer.BadParameter(f"criticality is one of {', '.join(CRITICALITIES)}")

    return value


def show(row: DomainRow) -> None:
    console.print(
        f"[bold]{escape(row.hostname)}[/bold] [dim]{escape(row.id)}[/dim] "
        f"{escape(row.scope)} {escape(row.criticality)} {escape(row.source)}"
    )


def listing(
    page: int = typer.Option(1, "--page", min=1, help="Page to read"),
    per: int = typer.Option(25, "--per", min=1, max=100, help="Domains per page"),
    app_: str | None = deploy_cmd.APP,
) -> None:
    """One page of the app's domains."""
    remote, project_id, app_id = _app(app_)
    found = remote.domains(project_id, app_id, page, per)

    for row in found.items:
        show(row)

    console.print(f"[dim]page {found.page}, {found.total} domain(s)[/dim]")


def get(domain: str = DOMAIN, app_: str | None = deploy_cmd.APP) -> None:
    """One domain of the app."""
    remote, project_id, app_id = _app(app_)
    row = remote.find_domain(project_id, app_id, domain)
    show(row)
    console.print(
        f"created {row.created_at:%Y-%m-%d %H:%M} by {escape(row.created_by or 'the platform')}, "
        f"updated {row.updated_at:%Y-%m-%d %H:%M} by {escape(row.updated_by or 'the platform')}"
    )


def create(
    hostname: str = typer.Argument(..., help="Hostname, such as api.example.com"),
    scope: str = typer.Option(..., "--scope", "-s", help="A scope of the app"),
    criticality: str = typer.Option(
        "low", "--criticality", "-c", help="low, medium or high, kept as given"
    ),
    connection: str | None = CONNECTION,
    app_: str | None = deploy_cmd.APP,
) -> None:
    """Add a manual domain on one of the app's scopes (needs domains.write, app.release on a scope of criticality medium or above, and the domains service: `services add domains`)."""
    _criticality(criticality)
    remote, project_id, app_id = _app(app_)
    show(
        remote.create_domain(
            project_id, app_id, hostname, scope, criticality, connection
        )
    )


def update(
    domain: str = DOMAIN,
    hostname: str | None = typer.Option(None, "--hostname", help="New hostname"),
    scope: str | None = typer.Option(None, "--scope", "-s", help="New scope"),
    criticality: str | None = typer.Option(
        None, "--criticality", "-c", help="low, medium or high"
    ),
    connection: str | None = CONNECTION,
    app_: str | None = deploy_cmd.APP,
) -> None:
    """Change a domain's hostname, scope, criticality or the connection that keeps its DNS record (needs domains.write, and app.release when the scope it has or gets is of criticality medium or above); an automatic domain keeps its hostname and scope. A new connection writes the record on its provider and never deletes the old provider's."""
    _criticality(criticality)

    if all(v is None for v in (hostname, scope, criticality, connection)):
        raise typer.BadParameter(
            "give --hostname, --scope, --criticality or --connection"
        )

    remote, project_id, app_id = _app(app_)
    row = remote.find_domain(project_id, app_id, domain)
    show(
        remote.update_domain(
            project_id,
            app_id,
            row.id,
            hostname=hostname,
            scope=scope,
            criticality=criticality,
            connection_id=connection,
        )
    )


def delete(
    domain: str = DOMAIN,
    yes: bool = YES,
    dry_run: bool = DRY_RUN,
    app_: str | None = deploy_cmd.APP,
) -> None:
    """Delete a manual domain (needs domains.delete); an automatic one goes only with the domains service. A dry run unless --yes."""
    yes = confirmed(yes, dry_run)
    remote, project_id, app_id = _app(app_)
    row = remote.find_domain(project_id, app_id, domain)

    if row.source == "automatic":
        raise typer.BadParameter(
            f"{row.hostname} is an automatic domain: it goes only when the domains service is removed"
        )

    if not yes:
        console.print(
            f"would delete domain {escape(row.hostname)} ({escape(row.scope)})"
        )
        console.print("dry run: run again with --yes to delete it")

        return

    remote.delete_domain(project_id, app_id, row.id)
    console.print(f"deleted {escape(row.hostname)}")


def connections() -> None:
    """The organization's domain connections and the providers installed plugins provide (needs connect.manage)."""
    found = Remote.from_credentials().domain_connections()

    for row in found.items:
        default = " default" if row.is_default else ""
        console.print(
            f"[bold]{escape(row.name)}[/bold] {escape(row.plugin)} {escape(row.state)}{default}"
        )

    console.print(
        "providers: " + (", ".join(escape(p.slug) for p in found.providers) or "none")
    )


app.command("list")(listing)
app.command("get")(get)
app.command("create")(create)
app.command("update")(update)
app.command("delete")(delete)
app.command("connections")(connections)
