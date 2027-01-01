"""`action-platform scopes <verb>` — where an app's releases are deployed: read and change them on the platform."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.markup import escape

from action_platform.cli.apply import DRY_RUN, confirmed
from action_platform.cli.commands import deploy as deploy_cmd
from action_platform.core.exception import ActionPlatformError
from action_platform.core.proxy import MAX_TIMEOUT, OPTIONS, PROTOCOLS, ProxySpec
from action_platform.core.scopes import CRITICALITIES, KINDS
from action_platform.remote import scopes as found
from action_platform.remote.client import Remote
from action_platform.remote.link import required
from action_platform.remote.schemas import (
    AppRef,
    ApprovalHeld,
    ProjectRow,
    ScopeProxy,
    ScopeRow,
    Scopes,
)

console = Console()

app = typer.Typer(
    help="Where an app's releases are deployed. The platform keeps them, for the app of this checkout or --app.",
    invoke_without_command=True,
)

NAME = typer.Argument(..., help="A scope name from `scopes list`")
READ_APP = typer.Option(
    None,
    "--app",
    help="App id or name on the platform the CLI is logged in to: read its scopes there; default: the app of this checkout",
)
KIND = typer.Option(None, "--kind", help=f"One of: {', '.join(KINDS)}")
CRITICALITY = typer.Option(
    None,
    "--criticality",
    help=f"One of: {', '.join(CRITICALITIES)}; decides which releases the scope takes",
)
PROTOCOL = typer.Option(
    None,
    "--protocol",
    help=f"How the proxy speaks to the app: {', '.join(PROTOCOLS)}, or {found.DEFAULT_PROTOCOL} to leave it to the proxy",
)
CONNECT_TIMEOUT = typer.Option(
    None,
    "--connect-timeout",
    min=0,
    max=MAX_TIMEOUT,
    help="Seconds the proxy waits to connect to the app; 0 leaves it to the proxy",
)
RESPONSE_TIMEOUT = typer.Option(
    None,
    "--response-timeout",
    min=0,
    max=MAX_TIMEOUT,
    help="Seconds the proxy waits for the app to start its answer; 0 leaves it to the proxy",
)


@app.callback()
def main(ctx: typer.Context, app_: str | None = READ_APP) -> None:
    """Where an app's releases are deployed."""
    if ctx.invoked_subcommand is None:
        listing(app_)


def _local() -> list[ScopeRow]:
    """The scopes the platform keeps for the app of this checkout."""
    return required(Path.cwd()).scopes().items


def _proxy(proxy: ScopeProxy) -> str:
    """The proxy options that are set, in words; empty when none is."""
    return str(ProxySpec(**proxy.model_dump(include=set(OPTIONS))))


def _line(row: ScopeRow) -> None:
    proxy = _proxy(row.proxy)
    console.print(
        f"[bold]{escape(row.name)}[/bold] {escape(row.kind)} [dim]{escape(row.criticality)}[/dim]"
        + (f" {escape(proxy)}" if proxy else "")
    )


def _remote(app_: str | None) -> tuple[Remote, ProjectRow, AppRef, str | None]:
    remote, project, row = deploy_cmd._remote_app(app_)
    organization = project.organization.id if project.organization else None

    return remote, project, row, organization


def _checked(
    kind: str | None, criticality: str | None, protocol: str | None = None
) -> None:
    if kind is not None and kind not in KINDS:
        raise ActionPlatformError(f"kind {kind!r} is not one of: {', '.join(KINDS)}")

    if criticality is not None and criticality not in CRITICALITIES:
        raise ActionPlatformError(
            f"criticality {criticality!r} is not one of: {', '.join(CRITICALITIES)}"
        )

    protocols = (*PROTOCOLS, found.DEFAULT_PROTOCOL)

    if protocol is not None and protocol not in protocols:
        raise ActionPlatformError(
            f"protocol {protocol!r} is not one of: {', '.join(protocols)}"
        )


def _report(answer: Scopes | ApprovalHeld) -> None:
    if isinstance(answer, ApprovalHeld):
        console.print(escape(answer.message))
        return

    for row in answer.items:
        _line(row)


def listing(app_: str | None = READ_APP) -> None:
    """The scopes the platform keeps for this checkout's app or for --app. None means it does not deploy."""
    if app_:
        remote, project, row, organization = _remote(app_)

        for scope in remote.scopes(project.id, row.id, organization).items:
            _line(scope)

        return

    for scope in _local():
        _line(scope)


def get(name: str = NAME, app_: str | None = READ_APP) -> None:
    """One scope as JSON: name, kind, criticality and proxy options, from the platform for this checkout's app or --app."""
    if app_:
        remote, project, row, organization = _remote(app_)
        scope = found.find(remote.scopes(project.id, row.id, organization).items, name)
        typer.echo(scope.model_dump_json(indent=2))

        return

    local = next((s for s in _local() if s.name == name), None)

    if local is None:
        raise ActionPlatformError(f"no scope {name!r}: `scopes list` shows them")

    typer.echo(local.model_dump_json(indent=2))


def create(
    name: str = typer.Argument(
        ..., help="Unique within the app: staging, prod-eu, nightly-jobs"
    ),
    kind: str | None = KIND,
    criticality: str = typer.Option(
        "low",
        "--criticality",
        help=f"One of: {', '.join(CRITICALITIES)}; decides which releases the scope takes",
    ),
    yes: bool = deploy_cmd.YES,
    app_: str | None = deploy_cmd.APP,
    dry_run: bool = DRY_RUN,
) -> None:
    """Create a scope of the app on the platform (needs project.manage). A dry run unless --yes."""
    yes = confirmed(yes, dry_run)
    _checked(kind, criticality)
    remote, project, row, organization = _remote(app_)
    current = remote.scopes(project.id, row.id, organization).items

    if any(s.name == name for s in current):
        raise ActionPlatformError(f"scope {name!r} already exists on {row.name}")

    shown_kind = kind or "the kind of the app's project type"

    if not yes:
        console.print(
            f"would create scope {escape(name)} on {escape(row.name)}: kind {escape(shown_kind)}, criticality {escape(criticality)}"
        )
        console.print("dry run: run again with --yes to create it")

        return

    body = {"name": name, "criticality": criticality}

    if kind:
        body["kind"] = kind

    _report(remote.create_scope(project.id, row.id, body, organization))


def update(
    name: str = NAME,
    kind: str | None = KIND,
    criticality: str | None = CRITICALITY,
    protocol: str | None = PROTOCOL,
    connect_timeout: int | None = CONNECT_TIMEOUT,
    response_timeout: int | None = RESPONSE_TIMEOUT,
    yes: bool = deploy_cmd.YES,
    app_: str | None = deploy_cmd.APP,
    dry_run: bool = DRY_RUN,
) -> None:
    """Change a scope's kind, criticality or proxy options on the platform; what is not given stays, and the name cannot change. A dry run unless --yes. Changing the criticality needs project.manage, the rest app.release. The next deploy to the scope applies the proxy options, and every one after it."""
    yes = confirmed(yes, dry_run)
    _checked(kind, criticality, protocol)
    proxied = (protocol, connect_timeout, response_timeout)

    if all(value is None for value in (kind, criticality, *proxied)):
        raise ActionPlatformError(
            "give --kind, --criticality, --protocol, --connect-timeout or --response-timeout: nothing to change"
        )

    remote, project, row, organization = _remote(app_)
    current = found.find(remote.scopes(project.id, row.id, organization).items, name)
    body: dict[str, Any] = {
        "name": name,
        "kind": kind or current.kind,
        "criticality": criticality or current.criticality,
    }
    proxy = found.changed_proxy(current.proxy, *proxied)

    if proxy is not None:
        body["proxy"] = proxy.model_dump()

    if not yes:
        console.print(f"would change scope {escape(name)} on {escape(row.name)}:")
        console.print(f"  kind {escape(current.kind)} -> {escape(body['kind'])}")
        console.print(
            f"  criticality {escape(current.criticality)} -> {escape(body['criticality'])}"
        )

        if proxy is not None:
            console.print(
                f"  proxy {escape(_proxy(current.proxy) or 'default')} -> {escape(_proxy(proxy) or 'default')}"
            )

        console.print("dry run: run again with --yes to change it")

        return

    _report(remote.update_scope(project.id, row.id, name, body, organization))


def delete(
    name: str = NAME,
    yes: bool = deploy_cmd.YES,
    app_: str | None = deploy_cmd.APP,
    dry_run: bool = DRY_RUN,
) -> None:
    """Delete a scope of the app on the platform, so deployments no longer accept it; refused while a deploy to it is running (needs project.manage). A dry run unless --yes."""
    yes = confirmed(yes, dry_run)
    remote, project, row, organization = _remote(app_)
    current = found.find(remote.scopes(project.id, row.id, organization).items, name)

    if not yes:
        console.print(
            f"would delete scope {escape(name)} ({escape(current.kind)}, {escape(current.criticality)}) from {escape(row.name)}"
        )
        console.print("dry run: run again with --yes to delete it")

        return

    _report(remote.delete_scope(project.id, row.id, name, organization))


app.command("list")(listing)
app.command("get")(get)
app.command("create")(create)
app.command("update")(update)
app.command("delete")(delete)
