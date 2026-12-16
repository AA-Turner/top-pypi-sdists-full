"""``al apps``: run an app locally (``preview``, ``dev``), ``deploy`` it, and manage it.

Like the rest of ``al``, it acts on the configured ``service.uri`` (``al config set service.uri
...`` or ``al --config service.uri=...``) as your ``al auth login`` session, or
``ARRAYLAKE_TOKEN``. The logic is in :mod:`arraylake.apps`.

``preview`` and ``dev`` run the apps gateway itself, the ``arraylake-apps-gateway`` binary (its
own package, one wheel per platform), so an app runs locally on the same code as deployed.

Every command takes ``--output json`` for scripts and agents: the result as JSON on stdout
(for ``preview`` and ``dev``, one event per line), and a failure as ``{"error": code,
"detail": ...}`` on stderr with exit status 1.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
import sysconfig
from collections.abc import Callable, Coroutine
from enum import StrEnum
from pathlib import Path
from typing import Any, NoReturn, TypeVar

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from arraylake import apps as deploys
from arraylake.apps import AppsError, AppsHttpClient, describe_virtual_prefixes, parse_app_name
from arraylake.cli.utils import rich_console
from arraylake.config import default_service_uri, default_token
from arraylake.token import resolve_token_path

GATEWAY_BINARY = "arraylake-apps-gateway"
T = TypeVar("T")

app = typer.Typer(help="Run, deploy and manage Arraylake apps", no_args_is_help=True)
error_console = Console(stderr=True)


class Output(StrEnum):
    rich = "rich"
    json = "json"


NAME_ARGUMENT = typer.Argument(..., metavar="ORG/APP", help="The app, served at **APP--ORG**")
DIR_ARGUMENT = typer.Argument(..., metavar="DIR", help="The built app: a folder with an index.html")
OUTPUT_OPTION = typer.Option(Output.rich, "--output", help="Output format. **json** is for scripts and agents.")
PORT_OPTION = typer.Option(8787, help="The local port; **0** picks a free one")
VERBOSE_OPTION = typer.Option(False, "--verbose", "-v", help="Log every request (to stderr)")


# ----------------------------------------------------------------- helpers


def fail(output: Output, error: AppsError) -> NoReturn:
    if output == Output.json:
        typer.echo(json.dumps(error.to_json()), err=True)
    else:
        error_console.print(f"[bold red]{escape(error.detail)}[/bold red] [dim]({error.error})[/dim]")
    raise typer.Exit(code=1)


def emit(output: Output, result: Any, text: Callable[[], None]) -> None:
    """The command's result: JSON on stdout, or ``text()`` for people."""
    if output == Output.json:
        typer.echo(json.dumps(result, default=str))
    else:
        text()


def name_or_fail(value: str, output: Output) -> tuple[str, str]:
    try:
        return parse_app_name(value)
    except AppsError as e:
        fail(output, e)


def with_api(output: Output, work: Callable[[AppsHttpClient], Coroutine[Any, Any, T]]) -> T:
    """Run ``work`` against the configured API, signed in, turning failures into exit 1."""
    api = AppsHttpClient(default_service_uri().rstrip("/"), token=default_token())
    try:
        return asyncio.run(work(api))
    except AppsError as e:
        fail(output, e)


def say(output: Output) -> Callable[[str], None]:
    """Progress lines for people; nothing in JSON mode."""
    return (lambda _: None) if output == Output.json else (lambda line: rich_console.print(escape(line)))


def _when(timestamp: str | None) -> str:
    return (timestamp or "")[:19].replace("T", " ")


def _kib(size: int) -> str:
    return f"{size / 1024:.0f} KiB"


# ------------------------------------------------------------------- local


def gateway_binary() -> str | None:
    """The gateway installed alongside this package (its wheel puts it in the scripts folder),
    else one on PATH (e.g. ``cargo install --path apps/gateway``)."""
    name = GATEWAY_BINARY + (".exe" if os.name == "nt" else "")
    for folder in (sysconfig.get_path("scripts"), str(Path(sys.executable).parent)):
        candidate = Path(folder) / name
        if candidate.is_file():
            return str(candidate)
    return shutil.which(name)


def run_gateway(args: list[str], port: int, verbose: bool, output: Output, command: list[str] | None = None) -> None:
    """Hand over to the gateway binary, which owns the terminal from here. It gets the same API
    and credentials the rest of ``al`` would use, resolved from arraylake's config. ``command``
    goes last, after ``--``: anything after it is the command's, not the gateway's."""
    binary = gateway_binary()
    if binary is None:
        fail(
            output,
            AppsError(
                "gateway_not_installed",
                f"The {GATEWAY_BINARY} binary is not installed: `pip install {GATEWAY_BINARY}`, "
                "or from a checkout `cargo install --path apps/gateway`.",
            ),
        )
    service_uri = default_service_uri().rstrip("/")
    argv = [binary, *args, "--api", service_uri, "--port", str(port)]
    argv += ["--output", "json" if output == Output.json else "text", *(["--verbose"] if verbose else [])]
    if command is not None:
        argv += ["--", *command]
    env = {**os.environ, "ARRAYLAKE_SERVICE__TOKEN_PATH": str(resolve_token_path(service_uri))}
    env.pop("ARRAYLAKE_TOKEN", None)
    token = default_token()
    if token:
        env["ARRAYLAKE_TOKEN"] = token
    if os.name == "nt":
        raise typer.Exit(code=subprocess.call(argv, env=env))
    os.execve(binary, argv, env)


@app.command()
def preview(
    name: str = NAME_ARGUMENT,
    directory: Path = DIR_ARGUMENT,
    port: int = PORT_OPTION,
    verbose: bool = VERBOSE_OPTION,
    output: Output = OUTPUT_OPTION,
) -> None:
    """**Preview** a built app at http://APP--ORG.localhost:8787

    Its `/_arraylake/*` routes are the deployed gateway's, acting as you, so it reads your data as it
    will once deployed. It is also at http://127.0.0.1:PORT/, for HTTP clients that don't resolve
    `*.localhost`. With **--output json**, the first line on stdout is a `ready` event with both URLs.

    **Examples**

    - Preview a build of _my-app_ in _my-org_

        ```
        $ al apps preview my-org/my-app ./dist
        ```

    - From a script: a free port, and a JSON `ready` line to read the URL from

        ```
        $ al apps preview my-org/my-app ./dist --port 0 --output json
        ```
    """
    name_or_fail(name, output)
    run_gateway(["preview", name, str(directory)], port, verbose, output)


@app.command()
def dev(
    name: str = NAME_ARGUMENT,
    command: list[str] = typer.Argument(..., metavar="CMD", help="Your dev server command, after `--`"),
    upstream: str | None = typer.Option(None, help="The dev server's URL. Defaults to the first local URL the command prints."),
    upstream_timeout: int = typer.Option(120, help="Fail if the command prints no local URL within this many seconds"),
    port: int = PORT_OPTION,
    verbose: bool = VERBOSE_OPTION,
    output: Output = OUTPUT_OPTION,
) -> None:
    """Run your **dev** server and serve it at http://APP--ORG.localhost:8787

    The app's files and hot reload come from your dev server, `/_arraylake/*` from the gateway, acting as
    you. Stopping either stops both; if the dev command fails, this exits 1. With **--output json**, stdout
    has one event per line: `dev_output` for each line the command prints, `ready` once its URL is known,
    and `dev_exited`.

    **Examples**

    - Develop _my-app_ in _my-org_ with Vite

        ```
        $ al apps dev my-org/my-app -- npm run dev
        ```
    """
    name_or_fail(name, output)
    options = [*(["--upstream", upstream] if upstream else []), "--upstream-timeout", str(upstream_timeout)]
    run_gateway(["dev", name, *options], port, verbose, output, command)


# ------------------------------------------------------------------ deploy


@app.command()
def deploy(
    name: str = NAME_ARGUMENT,
    directory: Path = DIR_ARGUMENT,
    bucket_config_nickname: str | None = typer.Option(
        None, help="Bucket config nickname for the app's files, when creating it. Defaults to the org's default bucket."
    ),
    kind: str | None = typer.Option(
        None,
        help="For a new app: **oauth** (the default; reads as each visitor, who signs in) or **owned** "
        "(reads as the app's own read-only account, so anyone can open it and read through it what "
        "**--reads** gives it; takes an org admin).",
    ),
    reads: str | None = typer.Option(
        None,
        help="Owned apps, required for a new one: what the app's account reads, which anyone can read "
        "through the app. **org** (every repo in the org, including later ones), **REPO[,REPO...]**, or "
        "**public** (only fully public repos, with no account at all). Anything but public takes an org admin.",
    ),
    visibility: str | None = typer.Option(
        None,
        help="Who may open the app, as for repos: **PRIVATE** (the org's members who read its repos, and anyone "
        "granted it), **AUTHENTICATED_PUBLIC** (anyone signed in to Arraylake) or **PUBLIC** (anyone, with no "
        "sign-in; owned apps only). Changing it takes CAN_MANAGE_USERS on the app, and a new OAuth app that isn't "
        "PRIVATE takes an org admin. A new app defaults to "
        "**PRIVATE** (owned: **PUBLIC**).",
    ),
    scopes: str | None = typer.Option(
        None,
        help="What the app's pages may do as the viewer, comma separated: **read:data** (always), **write:data** "
        "(commits to repos the viewer can write), **read:compute** (finds the org's compute services) and "
        "**run:compute** (uses them, with the org's compute credits: reads from its Flux services, EDR, tiles, WMS, "
        "DAP2, Zarr, with read:compute; runs zax queries), e.g. **read:data,read:compute,run:compute**. OAuth apps "
        "only. A new app defaults to **read:data**.",
    ),
    thumbnail: Path | None = typer.Option(
        None,
        help="An image or video for app lists: png, webp, jpg, gif, mp4 or webm, at most 10 MiB, 16:9 looks best. "
        "Uploaded separately from the app's files after the deploy. Anyone with its URL can load it, even for a private app.",
    ),
    activate: bool = typer.Option(True, help="Make the deploy the app's current one"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would change, and change nothing"),
    output: Output = OUTPUT_OPTION,
) -> None:
    """**Deploy** a built app, creating the app the first time

    Uploads the folder as a new deploy and makes it current; files unchanged since the current deploy
    aren't uploaded again. **--visibility** and **--scopes** change an existing app's settings. The org needs
    the `apps` feature flag. Prints the app's URL.

    By default the app reads data as each visitor, who signs in and consents to its scopes: it can read
    whatever they can, in any org, not only this one. An **owned** app instead reads as an account of its
    own, for anyone, with no sign-in: it publishes the repos **--reads** gives it, or the whole org.

    **Examples**

    - Deploy a build of _my-app_ to _my-org_

        ```
        $ al apps deploy my-org/my-app ./dist
        ```

    - See what a deploy would change first

        ```
        $ al apps deploy my-org/my-app ./dist --visibility AUTHENTICATED_PUBLIC --dry-run
        ```

    - Deploy a tool anyone signed in to Arraylake can open, to use on data they can read

        ```
        $ al apps deploy my-org/my-app ./dist --visibility AUTHENTICATED_PUBLIC
        ```

    - Publish a page anyone can open without signing in, reading two of the org's repos

        ```
        $ al apps deploy my-org/my-app ./dist --kind owned --reads era5,gfs --dry-run
        ```
    """
    org, app_name = name_or_fail(name, output)
    folder = directory.resolve()

    async def work(api: AppsHttpClient) -> dict[str, Any]:
        planned = await deploys.plan(
            api,
            org,
            app_name,
            folder,
            bucket=bucket_config_nickname,
            visibility=visibility,
            scopes=scopes,
            kind=kind,
            reads=reads,
            thumbnail=thumbnail.resolve() if thumbnail else None,
        )
        if dry_run:
            return {"dry_run": True, **planned.to_json()}
        return await deploys.apply(api, planned, activate=activate, log=say(output))

    result = with_api(output, work)

    def text() -> None:
        if dry_run:
            if result["create"]:
                rich_console.print(f"Would create app {app_name} in {org} with {escape(json.dumps(result['app_settings']))}")
            elif result["app_settings"]:
                rich_console.print(f"Would update app {app_name}: {escape(json.dumps(result['app_settings']))}")
            rich_console.print(
                f"Would deploy {result['files']} files ({_kib(result['bytes'])}): "
                f"{len(result['upload'])} to upload, {len(result['unchanged'])} unchanged"
            )
            if result["thumbnail"]:
                rich_console.print(f"Thumbnail: {result['thumbnail']} (public to anyone with its URL)")
            if "readable_by_anyone" in result:
                repos = ", ".join(result["readable_by_anyone"]) or "none yet"
                rich_console.print(f"[bold]Anyone can read these repos through this app[/bold]: {escape(repos)}")
            for line in describe_virtual_prefixes(result.get("virtual_prefixes_readable_by_anyone") or []):
                rich_console.print(escape(line))
        elif result["url"]:
            # Where people open and share it.
            rich_console.print(f"[bold]{result['url']}[/bold]")
        else:
            rich_console.print(f"Preview it with `al apps preview {org}/{app_name} {directory}` (this API serves no apps)")

    emit(output, result, text)


# ------------------------------------------------------------------ manage


def _apps_table(title: str, apps: list[dict[str, Any]]) -> Table:
    table = Table(title=title, min_width=80)
    for column in ("Name", "URL", "Kind", "Visibility", "Scopes", "Current deploy", "Updated"):
        table.add_column(column, style="cyan" if column == "Name" else "green")
    for a in apps:
        table.add_row(
            a["name"],
            a.get("url") or "",
            a.get("kind", "oauth"),
            a["visibility"],
            ",".join(a["scopes"]),
            str(a.get("current_deploy_id") or "none"),
            _when(a.get("updated_at")),
        )
    return table


@app.command(name="list")
def list_apps(org: str = typer.Argument(..., help="The organization name"), output: Output = OUTPUT_OPTION) -> None:
    """**List** the apps in an organization

    **Examples**

    ```
    $ al apps list my-org
    ```
    """
    apps = with_api(output, lambda api: api.pages(f"/orgs/{org}/apps"))
    emit(
        output,
        apps,
        lambda: rich_console.print(_apps_table(f"Arraylake apps in [bold]{org}[/bold]", apps) if apps else "No apps"),
    )


@app.command()
def status(name: str = NAME_ARGUMENT, output: Output = OUTPUT_OPTION) -> None:
    """Show an app's **status**: its URL, settings and current deploy

    **Examples**

    ```
    $ al apps status my-org/my-app --output json
    ```
    """
    org, app_name = name_or_fail(name, output)

    async def work(api: AppsHttpClient) -> dict[str, Any]:
        found = await api.app(org, app_name)
        if found is None:
            raise AppsError("not_found", f"No app {app_name!r} in {org!r}", status=404)
        history = await api.deploys(org, app_name)
        current = next((d for d in history if d["id"] == found.get("current_deploy_id")), None)
        return {**found, "current_deploy": current, "deploys": len(history)}

    result = with_api(output, work)

    def text() -> None:
        rich_console.print(_apps_table(f"{org}/{app_name}", [result]))
        current = result["current_deploy"]
        if current:
            rich_console.print(
                f"Current deploy {current['id']}: {current['file_count']} files, {_kib(current['total_bytes'])}, "
                f"finalized {_when(current.get('finalized_at'))} ({result['deploys']} deploys in all)"
            )
        else:
            rich_console.print("No deploy yet: `al apps deploy` one")

    emit(output, result, text)


@app.command(name="deploys")
def list_deploys(name: str = NAME_ARGUMENT, output: Output = OUTPUT_OPTION) -> None:
    """List an app's **deploys**, newest first

    **Examples**

    ```
    $ al apps deploys my-org/my-app
    ```
    """
    org, app_name = name_or_fail(name, output)

    async def work(api: AppsHttpClient) -> list[dict[str, Any]]:
        found = await api.app(org, app_name)
        if found is None:
            raise AppsError("not_found", f"No app {app_name!r} in {org!r}", status=404)
        return [{**d, "current": d["id"] == found.get("current_deploy_id")} for d in await api.deploys(org, app_name)]

    history = with_api(output, work)

    def text() -> None:
        table = Table(title=f"Deploys of [bold]{org}/{app_name}[/bold]", min_width=80)
        for column in ("ID", "Status", "Files", "Size", "Created", "Current"):
            table.add_column(column, style="cyan" if column == "ID" else "green")
        for d in history:
            table.add_row(
                d["id"],
                d["status"],
                str(d["file_count"]),
                _kib(d["total_bytes"]),
                _when(d["created_at"]),
                "✓" if d["current"] else "",
            )
        rich_console.print(table if history else "No deploys")

    emit(output, history, text)


@app.command()
def rollback(
    name: str = NAME_ARGUMENT,
    deploy_id: str | None = typer.Argument(None, help="The deploy to make current. Defaults to the one before the current deploy."),
    output: Output = OUTPUT_OPTION,
) -> None:
    """**Roll back** an app to an earlier deploy (or point it at any ready deploy)

    **Examples**

    - Go back to the previous deploy

        ```
        $ al apps rollback my-org/my-app
        ```

    - Make a specific deploy current (see `al apps deploys`)

        ```
        $ al apps rollback my-org/my-app 0b6f9c3e-...
        ```
    """
    org, app_name = name_or_fail(name, output)

    async def work(api: AppsHttpClient) -> dict[str, Any]:
        found = await api.app(org, app_name)
        if found is None:
            raise AppsError("not_found", f"No app {app_name!r} in {org!r}", status=404)
        target = deploy_id
        if target is None:
            ready = [d["id"] for d in await api.deploys(org, app_name) if d["status"] == "ready"]
            current = found.get("current_deploy_id")
            earlier = ready[ready.index(current) + 1 :] if current in ready else []
            if not earlier:
                raise AppsError("no_earlier_deploy", f"{org}/{app_name} has no ready deploy before the current one")
            target = earlier[0]
        updated = await api.json("PATCH", f"/orgs/{org}/apps/{app_name}", json={"current_deploy_id": target})
        return {**updated, "previous_deploy_id": found.get("current_deploy_id")}

    result = with_api(output, work)
    emit(
        output,
        result,
        lambda: rich_console.print(
            f"{org}/{app_name} now serves deploy {result['current_deploy_id']} (was {result['previous_deploy_id']})"
        ),
    )


@app.command()
def delete(
    name: str = NAME_ARGUMENT,
    confirm: bool = typer.Option(False, help="Delete without prompting"),
    output: Output = OUTPUT_OPTION,
) -> None:
    """**Delete** an app and all its deploys

    Its URL stops working within about a minute (the gateway caches apps briefly). This can't be undone.

    **Examples**

    ```
    $ al apps delete my-org/my-app --confirm
    ```
    """
    org, app_name = name_or_fail(name, output)
    if not confirm:
        if output == Output.json or not sys.stdin.isatty():
            fail(output, AppsError("confirm_required", "Pass --confirm to delete without a prompt"))
        typer.confirm(f"Delete {org}/{app_name} and all its deploys?", abort=True)
    with_api(output, lambda api: api.call("DELETE", f"/orgs/{org}/apps/{app_name}"))
    emit(output, {"deleted": f"{org}/{app_name}"}, lambda: rich_console.print(f"Deleted {org}/{app_name}"))
