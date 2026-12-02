"""``flyte debug <run> [action]`` — relaunch an existing run with ssh-debug, then connect.

The single ssh-into-task entry point: it re-runs the given run with the ssh-debug
env injected (via `flyteplugins.union.debug`, built on `flyte.rerun`), waits for the
new run's ``:6060`` route, and prints the ready-to-paste ``~/.ssh/config`` block.

The relaunch uses a **deterministic** name derived from the source run, so re-running
``flyte debug <run>`` reconnects to the live debug run instead of spawning a duplicate:
the backend's already-exists check short-circuits the relaunch and we just resolve the
route + (re)write the ssh-config.

Registered as a top-level ``debug`` command (the plugin loader won't auto-create a
missing verb group; a single command needs no group).
"""

from __future__ import annotations

import re
from typing import Optional

import rich_click as click

from flyteplugins.union.utils._ssh_debug import DebugRunTerminalError

# Heavy imports (rich, remote objects, the SDK runner) are deferred into the command
# body so registering the entry point stays fast.

# Conservative cap for a derived run name (DNS-label-like: lowercase alphanumeric + hyphens).
_RUN_NAME_MAX = 63
_DEBUG_SUFFIX = "-dbg"


def _sanitize_run_name(source: str, *, reserve: int = 0) -> str:
    """Coerce *source* into a valid run name (DNS-label-like, length-bounded).

    *reserve* leaves room for a caller-appended suffix. The backend rejects user-given run
    names starting with 'u', so a leading 'u' (and any hyphen it exposes) is dropped.
    """
    stem = re.sub(r"[^a-z0-9-]+", "-", source.lower()).strip("-")
    if stem.startswith("u"):
        stem = stem[1:].lstrip("-")
    return stem[: _RUN_NAME_MAX - reserve] or "dbg"


def _debug_run_name(source: str) -> str:
    """Deterministic debug-run name for a source run.

    Re-running ``flyte debug <run>`` derives the same name, so the second invocation hits the
    backend's already-exists check and we reconnect to the live debug run instead of spawning a
    duplicate. The suffix keeps it distinct from the source run.
    """
    return _sanitize_run_name(source, reserve=len(_DEBUG_SUFFIX)) + _DEBUG_SUFFIX


@click.command("debug")
@click.argument("run_name", required=True)
@click.argument("action_name", required=False)
@click.option("--user", type=str, default="root", show_default=True, help="SSH login user inside the pod.")
@click.option(
    "--identity-file",
    "identity_file",
    type=str,
    default=None,
    help="Private key to authenticate with. Defaults to the auto-managed "
    "~/.flyte/ssh-debug/id_ed25519 (created for you; no ssh-keygen needed).",
)
@click.option(
    "--name",
    "name",
    type=str,
    default=None,
    help="Name for this debug session — used as both the ~/.ssh/config Host alias and the remote "
    "debug run name. Re-running with the same name reconnects to the live session; a new name "
    "starts a fresh debug run (handy if the previous one died). "
    "Defaults to a name derived from RUN_NAME.",
)
@click.option(
    "--api-key/--no-api-key",
    "api_key",
    default=False,
    help="Authenticate the tunnel with a dedicated, long-lived API key (created/reused "
    "as `flyte-ssh-debug`) instead of your interactive session token. Survives re-logins "
    "and won't expire mid-session.",
)
@click.option(
    "--refresh-token",
    "refresh_token",
    is_flag=True,
    help="Force a fresh Bearer instead of reusing the cached one (use if you hit auth errors).",
)
# TODO: add a `--recover` flag (recover from the run: reuse its succeeded actions) once the
# flyteidl2 RunSpec.recover field + backend support ship.
@click.option(
    "--write-config",
    "write_config",
    is_flag=True,
    help="Write the Host block into ~/.ssh/config (replacing any prior block for the same name).",
)
@click.option(
    "--wait/--no-wait",
    "wait",
    default=True,
    show_default=True,
    help="Wait for the debug run to start and its ssh route to become ready, then print the "
    "ssh-config. With --no-wait, relaunch and return immediately (don't block on the pod coming "
    "up); re-run the same command later to attach once it's running.",
)
@click.option(
    "--timeout",
    type=float,
    default=300.0,
    show_default=True,
    help="Seconds to wait for the debug route to become ready.",
)
@click.pass_obj
def debug(
    cfg,
    run_name: str,
    action_name: Optional[str],
    user: str,
    identity_file: str,
    name: Optional[str],
    api_key: bool,
    refresh_token: bool,
    write_config: bool,
    wait: bool,
    timeout: float,
) -> None:
    """Relaunch RUN_NAME's task with ssh-debug enabled, then connect.

    Only RUN_NAME is required; ACTION_NAME defaults to the root action ``a0``. The new run
    re-uses the original inputs and comes up with sshd; this then prints its ssh-config.

    Re-running ``flyte debug RUN_NAME`` reconnects to the same debug run (it isn't relaunched
    twice) and refreshes the token in place — so it doubles as "just reattach".

    Examples:

        # Relaunch a prior run in debug mode and print its ssh-config
        $ flyte debug my-run

        # Named session (ssh Host alias + remote run name), written into ~/.ssh/config
        $ flyte debug my-run --name my-dbg --api-key --write-config

        # A new --name starts a fresh debug run (e.g. the previous one died)
        $ flyte debug my-run --name my-dbg2

        # Fire-and-forget: relaunch and return without waiting for the pod to come up
        $ flyte debug my-run --no-wait

        # Then connect (or VS Code -> Remote-SSH -> <name>)
        $ ssh my-dbg
    """
    import flyte.errors
    from flyte.cli import _common as common

    from flyteplugins.union import debug as debug_run
    from flyteplugins.union.remote import SSHDebug

    action_name = action_name or "a0"
    cfg.init()

    console = common.get_console()
    # --name (when given) is both the remote run name and the ssh Host alias; otherwise derive a
    # deterministic run name from RUN_NAME (so re-running reconnects) and use the default host alias.
    debug_name = _sanitize_run_name(name) if name else _debug_run_name(run_name)
    host_alias = name or "flyte-debug"
    # Connect to the debug run regardless of whether we launched it now or it was already up.
    target = debug_name

    with console.status(f"[bold]Relaunching[/] {run_name}/{action_name} with ssh-debug…", spinner="dots"):
        try:
            # Record the chosen host alias on the run (ssh-host-name); the alias used to build the
            # ssh-config below is still threaded directly via host_alias (no read-back).
            new_run = debug_run(run_name, action_name=action_name, name=debug_name, ssh_host_name=name)
            target = new_run.name
            console.print(f"[green]Relaunched[/] as [bold]{new_run.name}[/]  {new_run.url}")
        except flyte.errors.RuntimeUserError as e:
            # A prior `flyte debug {run_name}` already launched this debug run — reconnect to it
            # instead of failing. (Any other user error still surfaces.)
            if getattr(e, "code", None) != "RunAlreadyExistsError":
                raise
            console.print(f"[yellow]Debug run[/] [bold]{debug_name}[/] already exists — reconnecting.")

    if not wait:
        # --no-wait: don't block on the pod booting + sshd coming up. The same command, re-run
        # once the run is going, reconnects (it won't relaunch) and prints the ssh-config.
        reattach = f"flyte debug {run_name}" + (f" --name {name}" if name else "")
        console.print(
            f"[dim]--no-wait: not waiting for the ssh route on [bold]{target}[/]. "
            f"Once it's running, re-run [bold]{reattach}[/] to attach (reconnects, won't relaunch), "
            f"then [bold]ssh {host_alias}[/].[/dim]"
        )
        return

    with console.status(f"[bold]Resolving[/] ssh route for {target}/a0…", spinner="dots"):
        try:
            info = SSHDebug.connect(
                target,
                "a0",
                user=user,
                identity_file=identity_file,
                host_alias=host_alias,
                use_api_key=api_key,
                refresh_token=refresh_token,
                timeout=timeout,
            )
        except (TimeoutError, PermissionError, DebugRunTerminalError) as e:
            raise click.ClickException(str(e)) from e

    _emit(console, info, run_name=target, action_name="a0", write_config=write_config)


def _emit(console, info, *, run_name, action_name, write_config):
    """Write the Host block (optionally) and print the connect panel."""
    import os
    from pathlib import Path

    from rich.panel import Panel
    from rich.syntax import Syntax

    if write_config:
        ssh_config_path = Path(os.path.expanduser("~/.ssh/config"))
        ssh_config_path.parent.mkdir(parents=True, exist_ok=True)
        existing = ssh_config_path.read_text() if ssh_config_path.exists() else ""
        # Drop any prior `Host <alias>` block (header + its indented body) so
        # re-running replaces stale config instead of shadowing it with a dup
        # (ssh honors the first matching Host).
        kept, skipping = [], False
        for line in existing.splitlines():
            if line.strip().startswith("Host ") and line.split()[1:] == [info.host_alias]:
                skipping = True
                continue
            if skipping:
                # Block body is blank or indented; ends at the next non-indented, non-blank line.
                if line and not line[0].isspace():
                    skipping = False
                else:
                    continue
            kept.append(line)
        new_text = "\n".join(kept).rstrip() + "\n\n" + info.ssh_config
        ssh_config_path.write_text(new_text)
        console.print(f"[green]Wrote[/] Host [bold]{info.host_alias}[/] to {ssh_config_path}")

    console.print(
        Panel.fit(
            Syntax(info.ssh_config, "sshconfig", theme="ansi_dark", background_color="default"),
            title=f"[bold]ssh -> {run_name}/{action_name}[/bold]",
            subtitle=f"then: ssh {info.host_alias}   (or VS Code Remote-SSH -> {info.host_alias})",
            border_style="cyan",
        )
    )
    if info.headers_file:
        console.print(f"[dim]Bearer header written to {info.headers_file} (0600)[/dim]")
    # Prominent next step: the literal command to run.
    console.print(f"\n[bold green]➜ Connect now:[/] ssh {info.host_alias}")
    console.print(
        "[dim]Token expired / 401 on reconnect? Just re-run the same `flyte debug` command "
        "(reconnects + refreshes in place — no --write-config needed). "
        "For multi-day sessions use --api-key.[/dim]"
    )
