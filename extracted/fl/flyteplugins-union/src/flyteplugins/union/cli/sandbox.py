"""``flyte get``, ``suspend``, ``delete``, ``connect`` and ``fork sandbox``: sandboxes by name.

``flyte get sandbox`` lists the project's sandboxes; ``flyte get sandbox NAME``
shows one, and the runs it has had (a sandbox started again after its run
ended is on its next run, its ``generation``). ``flyte suspend sandbox NAME``
pauses a running one for ``--keep``; ``flyte delete sandbox NAME...`` ends
sandboxes for good.

``flyte connect sandbox NAME`` gives you a shell in the sandbox named NAME,
creating it if there is none: the same sandbox every time, so you can leave
and come back to it. Leaving suspends it by default (``--on-exit``), so the
next connect within ``--keep`` resumes it where it was, processes and all;
the shell itself is found again by its name (``--shell-id``), unless it has
exited or ``--new-shell`` asks for another.

``flyte fork sandbox SOURCE NAME`` forks a running sandbox: NAME is restored
from a snapshot of SOURCE, memory and processes and all, and is then a
sandbox like any other (``flyte fork`` routes its ``sandbox`` subcommand
here).

``connect`` is a group of its own (``flyte connect``) since the flyte CLI ships
no such verb, as ``fork`` and ``mount`` are; flyte, the remote objects and the
sandbox stack are imported inside the commands, so loading the entry point
stays cheap.
"""

from __future__ import annotations

import asyncio
import importlib
import importlib.util
import os
import re
import sys
import time
import uuid
from pathlib import Path
from typing import Any, List, Optional, Tuple

import rich_click as click
from flyte.cli import _common as common

#: The shell ``flyte connect sandbox`` starts, by its name in the sandbox: a
#: later connect finds it by this name and attaches to it again.
SHELL_ID = "cli-shell"

#: The shell's environment, beyond what the sandbox's commands get.
SHELL_ENV = {"LANG": "C.UTF-8"}

_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}


def _duration(value: str, what: str, *, zero: bool = False) -> float:
    """``value`` in seconds: ``90``, ``90s``, ``10m``, ``2h`` or ``1d``. Positive,
    or 0 as well with ``zero``."""
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([smhd]?)\s*", str(value))
    if not m or float(m.group(1)) < 0 or (not zero and float(m.group(1)) == 0):
        kind = "a duration of 0 or more" if zero else "a positive duration"
        raise click.BadParameter(f"{value!r}: {kind}, e.g. 90, 90s, 10m, 2h", param_hint=what)
    return float(m.group(1)) * _UNITS[m.group(2) or "s"]


def _when(dt: Any) -> str:
    return dt.isoformat(timespec="seconds") if dt else ""


# --- flyte get sandbox -------------------------------------------------------------------------


def _summary(sb: Any) -> List[Tuple[str, Any]]:
    """One sandbox, as now: what ``flyte get sandbox NAME`` shows first. Its
    run's phase says where it is (a get carries no ready/pending state: only
    a watch does)."""
    rows: List[Tuple[str, Any]] = [
        ("name", sb.name),
        ("phase", sb.phase),
        ("run", sb.run),
        ("generation", sb.generation),
        ("created", _when(sb.created_at)),
    ]
    if sb.error:
        rows.append(("error", sb.error))
    return rows


@click.command("sandbox", cls=common.CommandBase)
@click.argument("name", type=str, required=False)
@click.option("--limit", type=int, default=100, show_default=True, help="Most sandboxes to list.")
@click.pass_obj
def get_sandbox(
    cfg: common.CLIConfig,
    name: Optional[str],
    limit: int,
    project: Optional[str] = None,
    domain: Optional[str] = None,
):
    """Get or list sandboxes.

    Without NAME, lists the sandboxes of the project and domain. With NAME,
    shows that sandbox as it is now (the phase of the run that is it now, that
    run, and which of its runs that is), then the runs it has had: a sandbox started
    again after its run ended is on its next run, from what the last kept.
    Where the platform can't list a sandbox's runs yet, its current run alone
    is shown.

    Examples:

        $ flyte get sandbox

        $ flyte get sandbox my-agent

        $ flyte -of json get sandbox my-agent
    """
    from flyteplugins.union.remote import Sandbox

    cfg.init(project=project, domain=domain)
    console = common.get_console()
    fmt = cfg.output_format
    try:
        if name:
            # Two calls that don't depend on each other: asked for together,
            # so the command waits for one round trip, not two.
            from concurrent.futures import ThreadPoolExecutor

            with ThreadPoolExecutor(max_workers=2) as pool:
                got = pool.submit(Sandbox.get, name, project=project, domain=domain)
                had = pool.submit(Sandbox.runs, name, project=project, domain=domain)
                sb, runs = got.result(), had.result()
            if fmt in ("json", "json-raw"):
                detail = dict(_summary(sb))
                detail["runs"] = [r.to_dict() for r in runs]
                console.print(common.format(f"Sandbox {name}", [detail], fmt))
                return
            console.print(common.format(f"Sandbox {name}", [_summary(sb)], fmt))
            console.print(common.format("Runs", runs, fmt))
        else:
            sandboxes = list(Sandbox.listall(limit=limit, project=project, domain=domain))
            if not sandboxes:
                console.print("[yellow]No sandboxes found.[/yellow]")
                return
            console.print(common.format("Sandboxes", sandboxes, fmt))
    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Unable to get sandbox(es): {e}") from e


# --- flyte suspend sandbox ---------------------------------------------------------------------

#: The longest a node keeps a suspended sandbox paused (its MAX_KEEP), seconds.
MAX_KEEP_S = 3600
#: How long a suspended SOURCE is kept after `flyte fork sandbox` resumed it to take the snapshot.
SUSPENDED_SOURCE_KEEP_S = 600.0


@click.group("suspend")
def suspend() -> None:
    """Suspend something running in Union, by its name."""


@suspend.command("sandbox", cls=common.CommandBase)
@click.argument("name", type=str)
@click.option(
    "--keep",
    default="0",
    show_default=True,
    help=(
        "How long it is kept paused (at most 1h): a connect within that resumes it where it was. "
        "0 ends it once its snapshot is taken, and the next connect starts it again from that."
    ),
)
@click.option("--ready-timeout", default="5m", show_default=True, help="How long to wait to reach it.")
@click.pass_obj
def suspend_sandbox(
    cfg: common.CLIConfig,
    name: str,
    keep: str,
    ready_timeout: str,
    project: Optional[str] = None,
    domain: Optional[str] = None,
):
    """Suspend a running sandbox.

    Pauses it where it is, processes and all, and keeps it paused for
    --keep: `flyte connect sandbox NAME` (or `env.connect(NAME)`) within that
    resumes it in about a second. Past --keep its run ends, and a connect
    starts its next run from the snapshot. --keep is 0 by default: its run
    ends as soon as the snapshot is taken. A sandbox that has ended is left
    as it is.

    Examples:

        $ flyte suspend sandbox my-agent

        $ flyte suspend sandbox my-agent --keep 1h
    """
    from flyteplugins.union.remote import Sandbox

    keep_s = _duration(keep, "--keep", zero=True)
    if keep_s > MAX_KEEP_S:
        # The node keeps a suspended sandbox at most this long, and would cut it silently.
        raise click.BadParameter(f"at most 1h, got {keep}", param_hint="--keep")
    timeout_s = _duration(ready_timeout, "--ready-timeout")
    cfg.init(project=project, domain=domain)
    try:
        now = Sandbox.current(name, project=project, domain=domain)
    except Exception as e:
        raise click.ClickException(f"Unable to find sandbox {name}: {e}") from e
    # A connect to an ended sandbox would start its next run: not what a suspend asks for.
    if now.is_ended:
        raise click.ClickException(f"Sandbox {name} has ended ({now.phase}): there is nothing to suspend.")
    if not now.is_ready:
        raise click.ClickException(f"Sandbox {name} is {now.state or 'starting'}: suspend it once it is running.")
    # Its own settings stand (it exists): these only make an environment to reach it with.
    env = _default_env(name, None, None, None, None, "microvm", "none")
    try:
        asyncio.run(_suspend(env, name, keep_s, timeout_s))
    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(f"Unable to suspend sandbox {name}: {e}") from e


async def _suspend(env: Any, name: str, keep: float, ready_timeout: float) -> None:
    async with env.connect(name, create=False, on_exit="detach", ready_timeout=ready_timeout) as sb:
        was = sb.connected
        snapshot = await sb.suspend(keep=keep)
    again = "already suspended: suspended again" if was == "resumed" else "suspended"
    taken = f"snapshot {getattr(snapshot, 'name', '') or 'taken'}"
    if not keep:
        click.echo(
            f"Sandbox {name} {again} and ended ({taken}): `flyte connect sandbox {name}` starts it again from that.",
            err=True,
        )
        return
    click.echo(
        f"Sandbox {name} {again} for {keep:g}s ({taken}): `flyte connect sandbox {name}` within that resumes it.",
        err=True,
    )


# --- flyte delete sandbox ----------------------------------------------------------------------


@click.command("sandbox", cls=common.CommandBase)
@click.argument("names", metavar="NAME...", type=str, nargs=-1, required=True)
@click.option("--reason", type=str, default="", help="Why, recorded on the run it aborts.")
@click.option("-y", "--yes", is_flag=True, help="Delete without asking.")
@click.pass_obj
def delete_sandbox(
    cfg: common.CLIConfig,
    names: Tuple[str, ...],
    reason: str,
    yes: bool,
    project: Optional[str] = None,
    domain: Optional[str] = None,
):
    """Delete sandboxes by name.

    A deleted sandbox is gone for good: its run, if one is running, is
    aborted, the disks its runs kept are dropped, and it can't be connected
    to or resumed again. Its name is free for a new sandbox. Each NAME is
    deleted on its own; one that fails is reported and the rest are still
    deleted.

    Examples:

        $ flyte delete sandbox my-agent

        $ flyte delete sandbox agent-1 agent-2 --yes --reason "done with the experiment"
    """
    from flyteplugins.union.remote import Sandbox

    if not yes:
        listed = ", ".join(names)
        click.confirm(
            f"Delete {len(names)} sandbox{'es' if len(names) != 1 else ''} ({listed}), with the disks their runs kept?",
            abort=True,
        )
    cfg.init(project=project, domain=domain)
    console = common.get_console()
    failed: List[str] = []
    for name in names:
        try:
            Sandbox.delete(name, reason=reason, project=project, domain=domain)
        except Exception as e:
            failed.append(name)
            console.print(f"[red]Unable to delete sandbox {name}: {e}[/red]")
            continue
        console.print(f"Deleted sandbox {name}")
    if failed:
        raise click.ClickException(f"{len(failed)} of {len(names)} not deleted: {', '.join(failed)}")


# --- flyte connect sandbox ---------------------------------------------------------------------


@click.group("connect")
def connect() -> None:
    """Connect to something running in Union, by its name."""


def _load_env(ref: str) -> Any:
    """The SandboxEnvironment ``ref`` names: ``module:variable`` or
    ``path/to/file.py:variable``."""
    from flyteplugins.union.sandbox import SandboxEnvironment

    where, sep, var = ref.rpartition(":")
    if not sep or not where or not var:
        raise click.BadParameter(f"{ref!r}: module:variable or path/to/file.py:variable", param_hint="--env")
    try:
        if where.endswith(".py") or os.sep in where:
            path = Path(where).resolve()
            spec = importlib.util.spec_from_file_location(path.stem, path)
            if spec is None or spec.loader is None:
                raise ImportError(f"can't load {path}")
            module = importlib.util.module_from_spec(spec)
            sys.path.insert(0, str(path.parent))
            sys.modules[path.stem] = module
            spec.loader.exec_module(module)
        else:
            sys.path.insert(0, os.getcwd())
            module = importlib.import_module(where)
    except Exception as e:
        raise click.BadParameter(f"{ref!r}: {e}", param_hint="--env") from e
    env = getattr(module, var, None)
    if not isinstance(env, SandboxEnvironment):
        raise click.BadParameter(
            f"{ref!r} is of type {type(env).__name__}, not a SandboxEnvironment", param_hint="--env"
        )
    return env


def _default_env(
    name: str,
    image: Optional[str],
    cpu: Optional[str],
    memory: Optional[str],
    max_duration: Optional[float],
    runtime: str,
    network: str,
) -> Any:
    """A SandboxEnvironment from the command's flags, for a sandbox it creates."""
    import flyte

    from flyteplugins.union.sandbox import Network, SandboxEnvironment

    resources = None
    if cpu is not None or memory is not None:
        cpu_value: Any = cpu
        if cpu is not None:
            try:
                cpu_value = float(cpu) if "." in cpu else int(cpu)
            except ValueError:
                cpu_value = cpu
        resources = flyte.Resources(cpu=cpu_value, memory=memory)
    slug = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")[:40]
    kwargs: dict = {
        "name": f"cli-{slug}" if slug else "cli-sandbox",
        "network": {"none": Network.blocked, "pypi": Network.pypi, "internet": Network.internet}[network](),
        "runtime_class": runtime,
    }
    if image is not None:
        kwargs["image"] = image
    if resources is not None:
        kwargs["resources"] = resources
    if max_duration is not None:
        kwargs["max_duration"] = int(max_duration)
    try:
        return SandboxEnvironment(**kwargs)
    except Exception as e:
        raise click.ClickException(str(e)) from e


async def open_shell(sb: Any, shell: str, shell_id: str, new_shell: bool, rows: int, cols: int) -> Tuple[Any, str]:
    """The shell to wire this terminal to: (its Process, ``reattached`` or
    ``started``).

    The shell named ``shell_id`` is attached to again if it still runs,
    unless ``new_shell``. A new one is started under that name; if the
    sandbox still holds a command of that name (one that exited within the
    last ten minutes, or the one ``new_shell`` replaces, which is hung up
    on), the new one gets a name of its own, as the sandbox would otherwise
    hand back the old one."""
    import signal

    from flyteplugins.union.sandbox import ProcessError, Tty

    found = None
    try:
        found = await sb.process(shell_id)
    except ProcessError:
        found = None
    if found is not None:
        try:
            await asyncio.wait_for(found._done.wait(), 0.5)
        except asyncio.TimeoutError:
            if not new_shell:
                try:
                    await found.resize(rows, cols)
                except Exception:
                    pass
                return found, "reattached"
            try:
                await found.signal(signal.SIGHUP)
            except Exception:
                pass
        found._stop("replaced by a new shell")
        shell_id = f"{shell_id}-{uuid.uuid4().hex[:6]}"
    term = os.environ.get("TERM") or "xterm-256color"
    proc = await sb.start(shell, env=dict(SHELL_ENV, TERM=term), tty=Tty(rows, cols), id=shell_id)
    return proc, "started"


def _interactive() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


async def _terminal(sb: Any, opts: dict) -> Tuple[str, Optional[int], str]:
    """Runs the shell in this terminal: (``exited`` or ``detached``, its exit
    code if it exited, its name in the sandbox)."""
    from flyteplugins.union.cli import _terminal as term

    stdin_fd, stdout_fd = sys.stdin.fileno(), sys.stdout.fileno()
    rows, cols = term.terminal_size(stdout_fd)
    proc, how = await open_shell(sb, opts["shell"], opts["shell_id"], opts["new_shell"], rows, cols)
    click.echo(
        f"{'Reattached to' if how == 'reattached' else 'Started'} shell {proc.id} "
        f"(Ctrl-] detaches; it runs on in the sandbox)",
        err=True,
    )
    with term.raw_mode(stdin_fd):
        ended = await term.run_terminal(proc, stdin_fd=stdin_fd, stdout_fd=stdout_fd, size_fd=stdout_fd)
    code = None
    if ended == "exited":
        try:
            code = (await proc.wait(check=False)).exit_code
        except Exception:
            code = None
    return ended, code, proc.id


class _Progress:
    """What ``flyte connect sandbox`` shows while it waits for the sandbox: a
    spinner with what it is doing and for how long on a terminal, one line
    per change otherwise. It is ``env.connect``'s ``on_phase``; the library
    only says what changed, and the clock is kept here.

    It must be stopped (:meth:`stop`, which is safe to repeat) before the
    shell takes the terminal over: the spinner redraws the screen, and
    redirects stdout and stderr, while it runs."""

    #: How long a sandbox may wait for a node, unplaced, before the wait says
    #: no node has picked it up.
    STUCK_SECONDS = 20.0

    def __init__(self, name: str, *, live: Optional[bool] = None) -> None:
        from rich.console import Console

        self.name = name
        self.console = Console(stderr=True)
        self.live = self.console.is_terminal if live is None else live
        self.started = time.monotonic()
        self.event: Any = None
        #: When the sandbox was first heard of waiting with no node, in this wait.
        self.unplaced_since: Optional[float] = None
        self._status: Any = None
        self._said = ""
        self._stuck_said = False

    # -- on_phase -------------------------------------------------------------------------------

    def __call__(self, event: Any) -> None:
        if event.step in ("deleted", "delete_failed"):
            self._print(self._deleted(event))
            return
        if event.step == "waiting" and not event.placed:
            if self.unplaced_since is None:
                self.unplaced_since = time.monotonic()
        elif event.step != "finding":
            self.unplaced_since, self._stuck_said = None, False
        self.event = event
        if not self.live:
            self._line(self.text(live=False))

    # -- what it says ---------------------------------------------------------------------------

    def stuck(self) -> bool:
        """Whether the sandbox has waited unplaced for :data:`STUCK_SECONDS`."""
        return self.unplaced_since is not None and time.monotonic() - self.unplaced_since >= self.STUCK_SECONDS

    @staticmethod
    def _queue(queue: Optional[str]) -> str:
        if queue is None:
            return "its queue"
        return f"queue {queue!r}" if queue else "the default queue"

    def text(self, *, live: bool = True) -> str:
        e, name = self.event, self.name
        now = time.monotonic()
        if e is None or e.step == "finding":
            said = f"Finding or creating sandbox {name}…"
        elif e.step == "waiting" and not e.placed:
            generation = f"generation {e.generation}, " if e.generation else ""
            queued = int(now - (self.unplaced_since or now))
            if self.stuck():
                said = (
                    f"Waiting for a node to start sandbox {name} ({generation}queued {queued}s): no node has "
                    f"picked it up yet on {self._queue(e.queue)}; is there capacity?"
                )
            elif live:
                said = f"Waiting for a node to start sandbox {name} ({generation}queued {queued}s)…"
            else:
                said = f"Waiting for a node to start sandbox {name}" + (f" ({generation[:-2]})…" if generation else "…")
        elif e.step == "waiting":
            said = f"Sandbox {name} is starting on a node ({e.phase.replace('_', ' ')})…"
        elif e.step == "restoring":
            said = f"Starting sandbox {name} again from its last disk (generation {e.generation})…"
        elif e.step == "connecting":
            said = f"Connecting to sandbox {name} (resuming it if suspended)…"
        elif e.step == "resumed":
            said = f"Resumed suspended sandbox {name}; connecting…"
        elif e.step == "ending":
            said = f"Sandbox {name} was suspended past its keep and is ending; waiting to start it again…"
        elif e.step == "retrying":
            said = f"Sandbox {name} did not answer ({e.message}); trying again…"
        else:
            said = f"Connecting to sandbox {name} ({e.step})…"
        if live:
            said += f" [{int(now - self.started)}s]"
        return said

    def _deleted(self, e: Any) -> str:
        if e.step == "deleted":
            return f"Deleted sandbox {self.name}, which this connect created: {e.message}."
        return (
            f"Sandbox {self.name}, which this connect created, may not have been deleted ({e.message}): "
            f"`flyte get sandbox {self.name}` shows it."
        )

    def __rich__(self) -> Any:
        from rich.text import Text

        return Text(self.text())

    # -- showing it -----------------------------------------------------------------------------

    def _print(self, text: str) -> None:
        # While the spinner runs, stderr is its proxy: the line goes above it.
        click.echo(text, err=True)

    def _line(self, text: str) -> None:
        if text != self._said:
            self._said = text
            self._print(text)

    def start(self) -> None:
        if self.live and self._status is None:
            from rich.status import Status

            self._status = Status(self, console=self.console)
            self._status.start()

    def tick(self) -> None:
        """Once a second, off a terminal: says, once, that a wait is stuck."""
        if not self.live and not self._stuck_said and self.stuck():
            self._stuck_said = True
            self._line(self.text(live=False))

    async def ticking(self) -> None:
        while True:
            await asyncio.sleep(1.0)
            self.tick()

    def stop(self) -> None:
        status, self._status = self._status, None
        if status is not None:
            status.stop()


def _with_volumes(specs: Tuple[str, ...]) -> List[Tuple[str, str]]:
    """``--with-volume PATH=VOLUME`` values: each mount's path and its volume's
    locator, split at the first ``=`` (a locator may hold more)."""
    out: List[Tuple[str, str]] = []
    for spec in specs:
        path, sep, locator = spec.partition("=")
        if "://" in path:
            # A bare locator: the mount path was left out (its '=' is the locator's own, if any).
            raise click.BadParameter(
                f"give the path to mount it at, then '=': for example --with-volume /data={spec}",
                param_hint="--with-volume",
            )
        if not sep or not path or not locator:
            raise click.BadParameter(
                f"{spec!r} is not PATH=VOLUME (a path in the sandbox, '=', and a block volume's locator)",
                param_hint="--with-volume",
            )
        if any(p == path for p, _ in out):
            raise click.BadParameter(f"{path} is given twice", param_hint="--with-volume")
        out.append((path, locator))
    return out


#: What an object store's client says when this machine has no credentials for
#: the bucket: AWS's instance-metadata fallback, or a refusal.
_NO_CREDENTIALS = re.compile(
    r"169\.254\.169\.254|NoCredentials|credential|AccessDenied|InvalidAccessKeyId|ExpiredToken|\b403\b",
    re.IGNORECASE,
)


def _load_error(e: Exception) -> str:
    """Why a volume's locator couldn't be read: the error's first line (an
    object store's error runs to dozens), and, when it looks like missing
    credentials, what to do about it."""
    text = str(e).strip()
    first = text.splitlines()[0] if text else type(e).__name__
    if not _NO_CREDENTIALS.search(text):
        return first
    return (
        f"{first}\nThe locator is read from object storage on this machine, so this machine needs credentials "
        f"for its bucket. With AWS, export them (AWS_PROFILE alone is not read): "
        f'eval "$(aws configure export-credentials --profile <profile> --format env)"'
    )


async def _load_volumes(mounts: List[Tuple[str, str]]) -> Tuple[Optional[dict], Optional[str]]:
    """The volumes ``--with-volume`` names, by path, each mounted read-only,
    checked as a session's create checks them; or, for one that can't be
    loaded or mounted, why not, naming the flag and its locator."""
    if not mounts:
        return None, None
    from flyteplugins.union.io import Volume
    from flyteplugins.union.sandbox._volumes import mount_fields

    volumes = {}
    for path, locator in mounts:
        try:
            volumes[path] = await Volume.from_locator(locator)
        except Exception as e:
            return None, f"--with-volume {path}={locator}: could not load the volume: {_load_error(e)}"
    try:
        mount_fields(volumes)
    except Exception as e:
        return None, f"--with-volume: {e}"
    return volumes, None


async def _connect(
    env: Any,
    name: str,
    opts: dict,
    overridden: List[str],
    progress: Optional[_Progress] = None,
    volumes: Optional[dict] = None,
    create: bool = True,
) -> None:
    progress = progress or _Progress(name, live=False)
    ticker = asyncio.ensure_future(progress.ticking())
    try:
        kw: dict = {"volumes": volumes} if create else {"create": False}
        async with env.connect(
            name,
            ready_timeout=opts["ready_timeout"],
            on_exit=opts["on_exit"],
            keep=opts["keep"],
            on_phase=progress,
            **kw,
        ) as sb:
            # Before anything else is written, and before the shell takes the terminal.
            ticker.cancel()
            progress.stop()
            await _connected(sb, opts, overridden)
    finally:
        ticker.cancel()
        progress.stop()
    _left(name, opts, getattr(sb, "left", None))


def _left(name: str, opts: dict, left: Optional[str] = None) -> None:
    """Says what leaving did to the sandbox named ``name`` (``left``, as the session recorded
    it; else what ``--on-exit`` asked for), and how to come back."""
    keep = opts["keep"]
    again = f"flyte connect sandbox {name}"
    if left == "suspend_failed":
        click.echo(
            f"Warning: sandbox {name} could not be suspended, and was left running: `{again}` connects to it "
            f"again, and `flyte suspend sandbox {name}` retries the suspend.",
            err=True,
        )
    elif opts["on_exit"] == "suspend" and not keep:
        click.echo(f"Sandbox {name} suspended and ended: `{again}` starts it again from its snapshot.", err=True)
    elif opts["on_exit"] == "suspend":
        click.echo(f"Sandbox {name} suspended for {keep:g}s: `{again}` within that resumes it.", err=True)
    elif opts["on_exit"] == "detach":
        click.echo(f"Sandbox {name} left running: `{again}` connects to it again.", err=True)
    else:
        click.echo(f"Sandbox {name} closed.", err=True)


async def _connected(sb: Any, opts: dict, overridden: List[str]) -> None:
    """The body of a connect: says what it found, and runs the shell."""
    click.echo(f"Sandbox {sb.name}: {sb.connected} (generation {sb.generation})", err=True)
    if overridden and sb.connected != "created":
        click.echo(
            f"Note: sandbox {sb.name} already existed, and keeps its own settings: {', '.join(overridden)} ignored.",
            err=True,
        )
    if opts["terminal"]:
        ended, code, shell_id = await _terminal(sb, opts)
        click.echo("", err=True)
        if ended == "exited":
            click.echo(f"Shell {shell_id} exited" + (f" with {code}." if code is not None else "."), err=True)
        else:
            click.echo(f"Detached from shell {shell_id}.", err=True)


@connect.command("sandbox", cls=common.CommandBase)
@click.argument("name", type=str)
@click.option("--env", "env_ref", help="A SandboxEnvironment to create the sandbox from: module:var or file.py:var.")
@click.option("--image", help="The sandbox's image, for one this creates (sandboxes run the platform's base today).")
@click.option("--cpu", help="vCPUs, for a sandbox this creates.")
@click.option("--memory", help="Memory (e.g. 4Gi), for a sandbox this creates.")
@click.option("--max-duration", help="The longest each run of a sandbox this creates lives (e.g. 2h).")
@click.option(
    "--runtime",
    type=click.Choice(["microvm", "gvisor"]),
    default=None,
    help="What a sandbox this creates runs in. [default: microvm]",
)
@click.option(
    "--network",
    type=click.Choice(["none", "pypi", "internet"]),
    default=None,
    help="Outbound network of a sandbox this creates. [default: none]",
)
@click.option(
    "--with-volume",
    "with_volumes",
    multiple=True,
    metavar="PATH=VOLUME",
    help=(
        "Mount a block volume (its locator) read-only at PATH in a sandbox this creates: a private copy, "
        "the volume unchanged. Repeatable. A volume committed from a sandbox holds a filesystem its code wrote, "
        "which the kernel that mounts it reads: mount only volumes you trust."
    ),
)
@click.option("--shell", default="bash", show_default=True, help="The shell to start.")
@click.option("--shell-id", default=SHELL_ID, show_default=True, help="The shell's name in the sandbox.")
@click.option("--new-shell", is_flag=True, help="Start a new shell, rather than attach to the running one.")
@click.option(
    "--on-exit",
    type=click.Choice(["suspend", "detach", "close"]),
    default="suspend",
    show_default=True,
    help="What leaving does to the sandbox: suspend it for --keep, leave it running, or close it.",
)
@click.option(
    "--keep",
    default="0",
    show_default=True,
    help=(
        "How long a suspended sandbox is kept paused (at most 1h): 0 ends it once its snapshot is taken, "
        "and the next connect starts it again from that."
    ),
)
@click.option("--ready-timeout", default="5m", show_default=True, help="How long to wait for the sandbox.")
@click.pass_obj
def connect_sandbox(
    cfg: common.CLIConfig,
    name: str,
    env_ref: Optional[str],
    image: Optional[str],
    cpu: Optional[str],
    memory: Optional[str],
    max_duration: Optional[str],
    runtime: Optional[str],
    network: Optional[str],
    with_volumes: Tuple[str, ...],
    shell: str,
    shell_id: str,
    new_shell: bool,
    on_exit: str,
    keep: str,
    ready_timeout: str,
    project: Optional[str] = None,
    domain: Optional[str] = None,
):
    """Open a shell in the sandbox named NAME, creating it if there is none.

    The same sandbox every time: leave it (Ctrl-] detaches, or exit the
    shell) and connect again later to carry on. Leaving suspends it by
    default; with --keep 10m (say) a connect within that resumes it where it
    was, its processes as they were, and the shell is found again by its name
    unless it exited. --keep is 0 by default: the sandbox ends as soon as its
    snapshot is taken. A sandbox suspended for longer than --keep has ended: a
    platform with sandbox resume starts it again from its disk, one without
    says so.

    A sandbox this creates is made from --env, or from --cpu, --memory,
    --max-duration, --runtime and --network. One that exists keeps its own
    settings, and these are ignored. --with-volume PATH=VOLUME mounts a block
    volume, by its locator, read-only at PATH in a sandbox this creates (with
    --env too); one that exists keeps the volumes it has.

    Examples:

        $ flyte connect sandbox my-agent

        $ flyte connect sandbox my-agent --cpu 2 --memory 4Gi --network internet

        $ flyte connect sandbox my-agent --with-volume /data=s3://bucket/volumes/abc.metadata.json

        $ flyte connect sandbox my-agent --env agents/env.py:sandbox_env --on-exit detach
    """
    opts = {
        "shell": shell,
        "shell_id": shell_id,
        "new_shell": new_shell,
        "on_exit": on_exit,
        "keep": _duration(keep, "--keep", zero=True),
        "ready_timeout": _duration(ready_timeout, "--ready-timeout"),
        "terminal": _interactive(),
    }
    if opts["keep"] > MAX_KEEP_S:
        # The node keeps a suspended sandbox at most this long, and would cut it silently.
        raise click.BadParameter(f"at most 1h, got {keep}", param_hint="--keep")
    flags = {
        "--image": image,
        "--cpu": cpu,
        "--memory": memory,
        "--max-duration": max_duration,
        "--runtime": runtime,
        "--network": network,
    }
    given = [flag for flag, value in flags.items() if value is not None]
    mounts = _with_volumes(with_volumes)
    if not opts["terminal"]:
        click.echo("Not on a terminal: connecting without a shell.", err=True)

    cfg.init(project=project, domain=domain)
    if env_ref:
        if given:
            click.echo(f"Note: {', '.join(given)} ignored with --env.", err=True)
        env = _load_env(env_ref)
    else:
        env = _default_env(
            name,
            image,
            cpu,
            memory,
            _duration(max_duration, "--max-duration") if max_duration else None,
            runtime or "microvm",
            network or "none",
        )
    from flyteplugins.union.errors import SandboxNotFound, SandboxSessionError, SandboxUsageError

    # Before anything is shown: a volume that can't be mounted is said plainly.
    volumes, unmountable = asyncio.run(_load_volumes(mounts))
    progress = _Progress(name)
    progress.start()
    try:
        # --with-volume is a creation flag too, which a sandbox that exists ignores.
        overridden = given + (["--with-volume"] if mounts else [])
        if unmountable is None:
            asyncio.run(_connect(env, name, opts, overridden, progress, volumes))
        else:
            # Only for a sandbox that exists, which ignores the flag; one to
            # create can't be, and the flag's error says why. Any other error
            # (it can't be reached or resumed) is its own.
            try:
                asyncio.run(_connect(env, name, opts, overridden, progress, create=False))
            except SandboxNotFound:
                raise click.ClickException(unmountable) from None
    except (SandboxSessionError, SandboxUsageError) as e:
        raise click.ClickException(str(e)) from e
    finally:
        # However it ended (an error, Ctrl-C): the terminal is left as it was.
        progress.stop()


# --- flyte fork sandbox ------------------------------------------------------------------------


@click.command("sandbox", cls=common.CommandBase)
@click.argument("source", type=str)
@click.argument("name", type=str)
@click.option(
    "--network",
    type=click.Choice(["none", "pypi", "internet"]),
    default="none",
    show_default=True,
    help="Outbound network of the fork (the source's own is not known here: say it again to keep it).",
)
@click.option("--max-duration", help="The longest each run of the fork lives (e.g. 2h).")
@click.option("--shell", default="bash", show_default=True, help="The shell to start, if it has none running.")
@click.option(
    "--shell-id",
    default=SHELL_ID,
    show_default=True,
    help="The shell's name in the fork: the source's shell of that name runs on in it.",
)
@click.option("--new-shell", is_flag=True, help="Start a new shell, rather than attach to the forked one.")
@click.option(
    "--on-exit",
    type=click.Choice(["suspend", "detach", "close"]),
    default="suspend",
    show_default=True,
    help="What leaving does to the fork: suspend it for --keep, leave it running, or close it.",
)
@click.option(
    "--keep",
    default="0",
    show_default=True,
    help=(
        "How long a suspended fork is kept paused (at most 1h): 0 ends it once its snapshot is taken, "
        "and the next connect starts it again from that."
    ),
)
@click.option("--ready-timeout", default="5m", show_default=True, help="How long to wait for each sandbox.")
@click.pass_obj
def fork_sandbox(
    cfg: common.CLIConfig,
    source: str,
    name: str,
    network: str,
    max_duration: Optional[str],
    shell: str,
    shell_id: str,
    new_shell: bool,
    on_exit: str,
    keep: str,
    ready_timeout: str,
    project: Optional[str] = None,
    domain: Optional[str] = None,
):
    """Fork the running sandbox SOURCE into a new sandbox NAME, and open a shell in it.

    NAME starts as SOURCE is at this instant, memory and processes and all:
    it is restored from a snapshot of SOURCE, on a copy of its disk and the
    volumes it mounts, with SOURCE's cpu and memory. Both run on, apart.
    NAME is then a sandbox like any other: `flyte connect sandbox NAME`
    reaches it again.

    Taking the snapshot pauses SOURCE for about a second and resets its
    connections: a command run in it at that moment is cut, and its guest's
    network connections close (processes it started run on). NAME's
    processes share whatever SOURCE's held (secrets, random state already
    drawn); their network connections are gone too.

    SOURCE must be running, and NAME must not exist. The fork runs on a node
    like SOURCE's; its outbound network is --network, not SOURCE's.

    Examples:

        $ flyte fork sandbox my-agent my-agent-try-1

        $ flyte fork sandbox my-agent try-2 --network internet --on-exit detach
    """
    from flyteplugins.union.errors import SandboxSessionError, SandboxUsageError
    from flyteplugins.union.sandbox import _session

    try:
        for n in (source, name):
            _session._remote().check_connect_name(n)
    except SandboxUsageError as e:
        raise click.BadParameter(str(e)) from e
    if source == name:
        raise click.BadParameter(f"the fork needs a name of its own, not {source!r}", param_hint="NAME")
    opts = {
        "shell": shell,
        "shell_id": shell_id,
        "new_shell": new_shell,
        "on_exit": on_exit,
        "keep": _duration(keep, "--keep", zero=True),
        "ready_timeout": _duration(ready_timeout, "--ready-timeout"),
        "terminal": _interactive(),
    }
    if opts["keep"] > MAX_KEEP_S:
        raise click.BadParameter(f"at most 1h, got {keep}", param_hint="--keep")
    duration = _duration(max_duration, "--max-duration") if max_duration else None
    if not opts["terminal"]:
        click.echo("Not on a terminal: forking without a shell.", err=True)

    cfg.init(project=project, domain=domain)
    # Everything that can refuse is asked before the snapshot, which pauses SOURCE.
    _check_fork(source, name, project, domain)
    try:
        asyncio.run(_fork(source, name, opts, network, duration))
    except click.ClickException:
        raise
    except (SandboxSessionError, SandboxUsageError) as e:
        raise click.ClickException(str(e)) from e


def _check_fork(source: str, name: str, project: Optional[str], domain: Optional[str]) -> None:
    """Refuses a fork before it touches anything: SOURCE not running, or NAME taken."""
    from connectrpc.code import Code
    from connectrpc.errors import ConnectError

    from flyteplugins.union.remote import Sandbox

    try:
        Sandbox.get(source, project=project, domain=domain)
    except ConnectError as e:
        if e.code == Code.NOT_FOUND:
            raise click.ClickException(f"No sandbox named {source}.") from e
        raise click.ClickException(f"Unable to find sandbox {source}: {e}") from e
    except Exception as e:
        raise click.ClickException(f"Unable to find sandbox {source}: {e}") from e
    try:
        now = Sandbox.current(source, project=project, domain=domain)
    except Exception as e:
        raise click.ClickException(f"Unable to find sandbox {source}: {e}") from e
    # A connect to one that isn't running would start or resume it: not a fork's to do.
    if now.is_ended:
        raise click.ClickException(
            f"Sandbox {source} has ended ({now.phase}): only a running sandbox can be forked. "
            f"`flyte connect sandbox {source}` starts it again."
        )
    if not now.is_ready:
        raise click.ClickException(
            f"Sandbox {source} is {now.state or 'starting'}: fork it once it is running "
            f"(`flyte connect sandbox {source}` resumes a suspended one)."
        )
    try:
        Sandbox.get(name, project=project, domain=domain)
    except ConnectError as e:
        if e.code == Code.NOT_FOUND:
            return
        raise click.ClickException(f"Unable to check whether sandbox {name} exists: {e}") from e
    except Exception as e:
        raise click.ClickException(f"Unable to check whether sandbox {name} exists: {e}") from e
    # A connect would find it rather than restore the fork: a shell in the wrong sandbox.
    raise click.ClickException(
        f"Sandbox {name} exists already: fork into a new name (or `flyte delete sandbox {name}` first)."
    )


async def _fork(source: str, name: str, opts: dict, network: str, max_duration: Optional[float]) -> None:
    from flyteplugins.union.sandbox._sandbox import keep_seconds

    # SOURCE's own settings stand (it exists): this environment only reaches it.
    lookup = _default_env(source, None, None, None, None, "microvm", "none")
    async with lookup.connect(source, create=False, on_exit="detach", ready_timeout=opts["ready_timeout"]) as sb:
        click.echo(f"Snapshotting sandbox {source}...", err=True)
        snap = await sb.snapshot()
        if sb.connected == "resumed":
            # It was suspended (still within its --keep, so it reported ready): attaching resumed
            # it. Put it back as it was found, rather than leave it running.
            await sb.suspend(keep=keep_seconds(SUSPENDED_SOURCE_KEEP_S))
            click.echo(
                f"Sandbox {source} was suspended: it was resumed to take the snapshot, and suspended again "
                f"(kept {SUSPENDED_SOURCE_KEEP_S / 60:g}m).",
                err=True,
            )
    # Leaving SOURCE's block with "detach" leaves it as it was.
    if snap.vcpus <= 0 or snap.mem_mib <= 0:
        raise click.ClickException(
            f"Snapshot {snap.name} of {source} has no size ({snap.vcpus} vCPU, {snap.mem_mib} MiB): it can't be "
            f"restored as {name}."
        )
    click.echo(
        f"Snapshot {snap.name} of {source} taken ({snap.vcpus} vCPU, {snap.mem_mib} MiB): restoring it as {name}.",
        err=True,
    )
    # A restore needs the snapshot's cpu and memory. Snapshots are microVM memory snapshots:
    # only a microVM restores one.
    env = _default_env(name, None, str(snap.vcpus), f"{snap.mem_mib}Mi", max_duration, "microvm", network)
    progress = _Progress(name)
    progress.start()
    ticker = asyncio.ensure_future(progress.ticking())
    try:
        # "detach" here, and on_exit done below once it is known to be the fork: a
        # sandbox of that name made since the check is someone else's, never to suspend.
        async with env.connect(
            name,
            snapshot=snap,
            ready_timeout=opts["ready_timeout"],
            on_exit="detach",
            on_phase=progress,
        ) as child:
            ticker.cancel()
            progress.stop()
            if child.connected != "created":
                # The connect found an existing NAME (made between the check and now), and may have
                # resumed or restored it: say what it found, and leave it.
                raise click.ClickException(
                    f"Sandbox {name} was created by someone else while forking (the connect {child.connected} it): "
                    f"it is not the fork, and was not changed further. Fork into another name; snapshot "
                    f"{snap.name} is unused."
                )
            try:
                await _connected(child, opts, [])
            finally:
                await env._leave(child, opts["on_exit"], keep_seconds(opts["keep"]))
    finally:
        ticker.cancel()
        progress.stop()
    _left(name, opts)
