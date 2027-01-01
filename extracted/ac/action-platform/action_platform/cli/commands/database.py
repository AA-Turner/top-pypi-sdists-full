"""`action-platform database <verb>` — an app's databases, one per scope, kept by the platform. No command shows a password."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.markup import escape

from action_platform.cli.apply import DRY_RUN, YES, confirmed
from action_platform.cli.commands import deploy as deploy_cmd
from action_platform.remote.client import Remote
from action_platform.remote.schemas import DatabaseAsk, DatabaseRow, DatabaseScopeRow

console = Console()

app = typer.Typer(
    help="An app's databases: one Postgres database per scope, handed to every deploy as DATABASE_URL.",
    no_args_is_help=True,
)

DATABASE = typer.Argument(
    ..., help="A database id from `database list`, its name or its scope"
)


def _app(app_: str | None) -> tuple[Remote, str, str]:
    remote, project, row = deploy_cmd._remote_app(app_)

    return remote, project.id, row.id


def _options(given: list[str]) -> dict[str, str]:
    found: dict[str, str] = {}

    for pair in given:
        key, equals, value = pair.partition("=")

        if not equals or not key.strip():
            raise typer.BadParameter(f"--option takes KEY=VALUE, not {pair!r}")

        found[key.strip()] = value.strip()

    return found


def _asks(label: str, asked: list[DatabaseAsk]) -> None:
    if not asked:
        return

    shown = ", ".join(f"{a.key}={a.default}" if a.default else a.key for a in asked)
    console.print(f"  {label}: {escape(shown)}")


def _reach(scopes: list[DatabaseScopeRow]) -> None:
    """The mode each scope takes by default and the targets that do not reach another."""
    for scope in scopes:
        console.print(f"  {escape(scope.scope)}: {escape(scope.access)} by default")

        for found in scope.reach:
            if not found.ok:
                console.print(
                    f"    {escape(found.target)} does not reach a {escape(found.access)} one: {escape(found.detail)}"
                )


def show(row: DatabaseRow) -> None:
    console.print(
        f"[bold]{escape(row.name)}[/bold] [dim]{escape(row.id)}[/dim] "
        f"{escape(row.scope)} {escape(row.engine)} {escape(row.provider)} {escape(row.state)}"
    )

    if row.state == "error" and row.detail:
        console.print(f"  {escape(row.detail)}")


def enable(app_: str | None = deploy_cmd.APP) -> None:
    """Enable the database service on the app (needs app.configure)."""
    remote, project_id, app_id = _app(app_)
    remote.enable_databases(project_id, app_id)
    console.print("database service enabled")


def listing(
    page: int = typer.Option(1, "--page", min=1, help="Page to read"),
    per: int = typer.Option(25, "--per", min=1, max=100, help="Databases per page"),
    app_: str | None = deploy_cmd.APP,
) -> None:
    """One page of the app's databases."""
    remote, project_id, app_id = _app(app_)
    found = remote.databases(project_id, app_id, page, per)

    for row in found.items:
        show(row)

    console.print(f"[dim]page {found.page}, {found.total} database(s)[/dim]")


def get(database: str = DATABASE, app_: str | None = deploy_cmd.APP) -> None:
    """One database of the app."""
    remote, project_id, app_id = _app(app_)
    found = remote.find_database(project_id, app_id, database)
    row = remote.get_database(project_id, app_id, found.id)
    show(row)

    if row.host:
        tls = " tls" if row.tls else ""
        path = f"/{escape(row.database)}" if row.database else ""
        console.print(
            f"{escape(row.username)}@{escape(row.host)}:{row.port or ''}{path}{tls}"
        )

    if row.access:
        kept = " ".join(f"{key}={value}" for key, value in row.options.items())
        console.print(escape(f"{row.access} {kept}".strip()))


def create(
    scope: str = typer.Option(..., "--scope", "-s", help="A scope of the app"),
    connection: str | None = typer.Option(
        None,
        "--connection",
        help="A database connection id from `database providers`; the default one when left out",
    ),
    access: str | None = typer.Option(
        None,
        "--access",
        help="public or private, among what `database providers` lists; the one the scope's targets reach when left out",
    ),
    option: list[str] = typer.Option(
        [],
        "--option",
        "-o",
        help="KEY=VALUE, such as region=eu-west-1, once per option of `database providers`",
    ),
    app_: str | None = deploy_cmd.APP,
) -> None:
    """Create the scope's database (needs database.write, app.release on a scope of criticality medium or above, and the database service: `database enable`)."""
    options = _options(option)
    remote, project_id, app_id = _app(app_)
    show(remote.create_database(project_id, app_id, scope, connection, access, options))


def delete(
    database: str = DATABASE,
    confirm: str = typer.Option(
        "", "--confirm", help="The database's name, required with --yes"
    ),
    yes: bool = YES,
    dry_run: bool = DRY_RUN,
    app_: str | None = deploy_cmd.APP,
) -> None:
    """Delete a database and all its data (needs database.delete). A dry run unless --yes, which also needs --confirm <name>."""
    yes = confirmed(yes, dry_run)
    remote, project_id, app_id = _app(app_)
    row = remote.find_database(project_id, app_id, database)

    if not yes:
        console.print(
            f"would delete database {escape(row.name)} ({escape(row.scope)}) and all its data"
        )
        console.print(
            f"dry run: run again with --yes --confirm {escape(row.name)} to delete it"
        )

        return

    if confirm != row.name:
        raise typer.BadParameter(f"--confirm must be the database's name: {row.name}")

    remote.delete_database(project_id, app_id, row.id, confirm)
    console.print(f"deleted {escape(row.name)}")


def providers(app_: str | None = deploy_cmd.APP) -> None:
    """The connections a database of the app can be created on (needs database.write)."""
    remote, project_id, app_id = _app(app_)

    for row in remote.database_providers(project_id, app_id).items:
        default = " default" if row.is_default else ""
        console.print(
            f"[bold]{escape(row.name)}[/bold] [dim]{escape(row.id)}[/dim] "
            f"{escape(row.plugin)} {escape(row.state)}{default}"
        )

        if row.access:
            console.print(f"  access: {escape(', '.join(row.access))}")

        _asks("options", row.options)
        _asks("private options", row.private_options)
        _reach(row.scopes)


def connections() -> None:
    """The organization's database connections and the providers installed plugins provide (needs connect.manage)."""
    found = Remote.from_credentials().database_connections()

    for row in found.items:
        default = " default" if row.is_default else ""
        console.print(
            f"[bold]{escape(row.name)}[/bold] {escape(row.plugin)} {escape(row.state)}{default}"
        )

    console.print(
        "providers: " + (", ".join(escape(p.slug) for p in found.providers) or "none")
    )


app.command("enable")(enable)
app.command("list")(listing)
app.command("get")(get)
app.command("create")(create)
app.command("delete")(delete)
app.command("providers")(providers)
app.command("connections")(connections)
