"""The `probe` command, as its console script runs it: plumbing to the Probe service (service-only T7).

    package     argv, cwd, the whole environment, and fds 0-2 (the terminal, or pipes)
    ensure      a service that answers, started when none does (`start.ensure`); a call waits for one
                still starting while its process runs (`start.SPAWN_SETTLE_S`), an agent's call until
                the seconds it has left (`agent_time_left`)
    cli.run     the service answers a door; the shim connects and waits for its turn (told
                what for: `waiting`, printed after a second), then passes its fds when asked
                (`ready`), forwards its signals (`signals.SignalForwarder`), and waits
    exit        with the command's status: re-raising the signal that ended it, so a shell
                loop stops on Ctrl-C; or `ShimExit` (69 no service, 70 service lost, 75 updating);
                `probe exec` outlives a lost service (`_wait_without_service`);
                `probe exec`'s 69/70 before its program started say "Your job never started"

A command the service never started (it stopped, or restarts after a `probe service stop`) is
asked of the next service, once. A service older than this shim still runs the command (its
host loads the files on disk) and restarts once nothing runs; only one from before `cli.run`
is replaced while it is still the one that refused (`ensure(replacing=<its hello>)`: it cannot serve
this shim, whatever any recorded version says); every start asks for this shim's version as the
floor (`ensure(min_version=...)`, D15).

It does nothing else: no CLI import, no work of its own (the rule of service-only D1). Stdlib only;
`foundation/service_api` is the one client it uses. The program a command asks for (`probe exec`'s)
is the one thing it starts itself, as a minimal waiting parent (`launches.py`, T42).
"""

from __future__ import annotations

import contextlib
import errno
import hashlib
import importlib
import json
import os
import select
import signal
import socket
import sys
import time

from probe.foundation.agent_time_left.agent_time_left import get_seconds_left
from probe.foundation.service_api import paths, start
from probe.foundation.service_api.service_api import Connection, ServiceError
from probe.foundation.service_api.transports import drop
from probe.foundation.service_api.vocabularies import Client, CommandStdio, RefusedReason, ShimExit, ShimReason
from probe.foundation.service_api.wire import ErrorCode, Method, build_hello, encode, request
from probe.foundation.agent_command import AGENT_COMMAND
from probe.foundation.local_help import run_local_help

#: How long the shim waits for a service it started before it says it is still starting (a warm start is
#: ~0.3 s; P3 budgets 1 s); past it, it waits while that service's process runs (`_can_wait`).
START_WAIT_S = 10.0
#: An agent's call (the npm launcher said what it has left, `agent_time_left`) waits for a service still
#: starting until AGENT_START_RESERVE_S before its end, not START_WAIT_S (a first start on a Mac outlasted
#: 10 s, and `sign-in --wait` answered no_service: PR22, F5).
AGENT_START_RESERVE_S = 5.0
#: How often an agent's call asks again for a service that is starting.
START_RETRY_S = 1.0
#: `service.hello` and `cli.run`'s answer (the door, at once): past it the service is stuck.
ANSWER_TIMEOUT_S = 10.0
#: How long a stopping service gets to let go of its socket once its process is gone.
REPLACE_WAIT_S = 10.0
#: How long a stopping service gets to exit before its command is asked of the next one.
RESTART_WAIT_S = 30.0
#: A command still waiting for its turn after this long says what for, once.
WAITING_NOTICE_S = 1.0
#: The signals that end a shell's job: a command that died of one ends the shim the same way.
REPEATED_DEATHS = ("SIGINT", "SIGTERM", "SIGHUP", "SIGQUIT", "SIGPIPE")
#: Another copy's own service roots (D13): `<machine root>/copies/<hash of its sys.prefix>`.
COPY_KEY_LEN = 12
#: What a person reads when no service can be reached (D4, T39).
REINSTALL_HINT = "reinstall: https://platform.prbe.ai/install"
#: The same for a computer on a server of the team's own: its dashboard's page, or who to ask when that is not known.
OWN_REINSTALL_HINT = "reinstall: {site}/install"
OWN_REINSTALL_ASK = "reinstall: ask whoever runs your Probe server"
LIFEBOAT_HINT = "repair it with:  /bin/sh {lifeboat} cli    (or {reinstall})"
#: An uninstall that stopped halfway keeps every other `probe` off: these two finish it.
HALFWAY_UNINSTALL = ("an uninstall of Probe stopped halfway; run `probe repair` to finish it and set Probe up "
                     "again, or `probe uninstall` to finish removing it")
#: The end a command that never started carries: asked of the next service once.
NOT_STARTED = "not_started"
NO_HOST = "no_host"
#: The end of a command whose host was lost: the command itself may live on (`CommandEndReason`'s twin).
SERVICE_LOST = "service_lost"
#: Commands whose work is this computer's Probe: its install, login and service, its agents' sessions and hooks, its
#: daemon (`ask`) and its status. A private service inside a sandbox could not do it (it changes nothing outside the
#: sandbox, and holds none of that state), so a fenced one keeps its refusal or the machine service's answer: run it
#: outside the sandbox. Every other command the machine service fences runs privately (S15, `_run_privately`).
MACHINE_COMMANDS = frozenset({
    "install", "uninstall", "repair", "update", "setup", "login", "logout", "context", "token", "team-key",
    "service", "daemon", "wizard", "session", "statusline", "agent-rules", "mcp", "companion", "approvals",
    "capture", "import", "status", "doctor", "ask",
})
#: Commands whose program the shim starts (`commands.PERSON_RUNS`'s twin). Every service with `cli.run`
#: hands it the program (the launcher channel came with `cli.run`): an exit before it did is the launch's.
LAUNCH_COMMANDS = ("exec",)
#: The shim's exits that can come before such a program started (report f46c8bf4).
PRELAUNCH_EXITS = (ShimExit.UNAVAILABLE, ShimExit.SERVICE_LOST)
#: The cause said when nothing more specific is known: no service answered, or none could start the command.
NO_ANSWER = "Probe's local service did not answer"
#: Said after a cause that names no fix of its own.
RELAUNCH_ADVICE = "launch it again, and if this repeats, run `probe repair`"
#: Said when `probe exec` loses its service or its command: what still runs, and what still records it.
SERVICE_RESTARTED = "Probe's local service stopped or restarted, as it does for an update."
STILL_RECORDING = f"{SERVICE_RESTARTED} Your program keeps running and is still recorded: nothing to do."
STILL_LAUNCHING = f"{SERVICE_RESTARTED} This command carries on and starts your program."
RECORDER_GONE = ("the Probe command recording this run ended early. Your program keeps running, and this waits"
                 " for it; probe run get <run> shows what was recorded.")


#: A sandbox that may not write the drop folder: what fixes it, never a reinstall link. Every command keeps it (not a
#: private service): a one-time `install` gives that sandbox the machine service, warm.
SANDBOX_CLOSED = (
    "this sandbox cannot reach the Probe service (it may not write {folder}).\n"
    f"  Run `{AGENT_COMMAND} install --yes --json` once outside your sandbox (your harness asks the\n"
    "  person to allow it): it lets your coding agent's sandbox reach Probe. Or run this command outside it."
)
#: No service took a sandboxed request (none running, none the OS starts), for a command that changes this
#: computer's Probe (MACHINE_COMMANDS): the machine's service is never started inside a sandbox (D19).
SANDBOX_NO_SERVICE = (
    "the Probe service is not running, and it is never started from inside a sandbox (it would stay inside it).\n"
    "  Run any `probe` command once outside your sandbox (your harness asks the person to allow it;\n"
    "  it starts the service), then try again."
)
#: The caller's own sandbox blocked what this command's private service needs (S15): what, and the way out.
SANDBOX_BLOCKED = (
    "your sandbox blocked {what}, which this command needs to run here.\n"
    "  Run the same command again outside your sandbox (your harness asks the person to allow it)."
)
#: A sandbox that hides this machine's Probe folder (it mounts another over it): no drop folder to write.
SANDBOX_HIDDEN = (
    "this sandbox hides Probe's folder ({folder}), so it cannot reach the Probe service.\n"
    "  Run this command outside your sandbox (your harness asks the person to allow it)."
)
#: Said first when `probe paper find` reaches no service (exit 69; C1: a sandbox that may not write the drop
#: folder): Probe's hosted MCP searches papers with no local service. First, so `--json`'s 500-character
#: message keeps it whatever the folder's path.
PAPER_FIND_ELSEWHERE = (
    "`probe paper find` cannot reach Probe here: search papers with the `find_papers` tool of Probe's MCP"
    " server if you have it (it needs no local service), else search the web."
)


class ShimError(Exception):
    """The shim could not hand the command over: what to print, and its exit status. `cause`: one line
    saying why, set only when no program of the command can have started (`_say_never_started`)."""

    def __init__(self, message: str, status: int = ShimExit.UNAVAILABLE, *, cause: str | None = None) -> None:
        super().__init__(message)
        self.status = int(status)
        self.cause = cause


class FencedHereError(ShimError):
    """The service here will not run this command for this process, or none could be started for it, because of
    the sandbox it is in: a private service of its own can (S15, `_run_privately`)."""


class SandboxedError(FencedHereError):
    """The service's fence refused a sandboxed agent's command (D30, `RefusedReason.SANDBOXED`)."""


class RetryError(Exception):
    """The service will not run it now but the next one will (it stops or restarts)."""

    def __init__(self, message: str, service_pid: int | None) -> None:
        super().__init__(message)
        self.service_pid = service_pid


def run_command(argv: list[str], version: str) -> int:
    """Run `probe <argv>` in the Probe service; this process's exit status. `--version` is answered here,
    and help no service could print comes from a local help child (D15)."""
    if _is_version_call(argv):
        print(f"probe {version}")
        return 0
    try:
        choose_service_root(version)
        try:
            try:
                return _run_handed_over_twice(argv, version)
            except FencedShim:
                return _run_fenced(argv, version)
        except FencedHereError as fenced:
            if start.get_command_word(argv) in MACHINE_COMMANDS:
                raise
            try:
                return _run_privately(argv, version)
            except SandboxedError:
                if isinstance(fenced, SandboxedError):
                    raise fenced from None  # the fence's refusal says what to do, not the socket its sandbox blocked
                raise
    except ShimError as exc:
        status = None if exc.status == ShimExit.SERVICE_LOST else run_local_help(argv)
        if status is not None:
            return status
        if exc.cause is not None and exc.status in PRELAUNCH_EXITS and _is_launch(argv):
            return _say_never_started(exc.status, exc.cause, argv)
        message = _add_paper_find_hint(str(exc), exc.status, argv)
        print(f"probe: {message}", file=sys.stderr)
        if isinstance(exc, SandboxedError):
            return _say_sandboxed(message)
        return _say_own_exit(argv, exc.status, message)
    except OSError as exc:
        # A folder it could not make (a read-only home), a socket it could not open: never a traceback.
        # One after a program started comes as a ShimError with no cause (`_run_handed_over`).
        status = run_local_help(argv)
        if status is not None:
            return status
        if _is_launch(argv):
            return _say_never_started(ShimExit.UNAVAILABLE, f"could not reach the Probe service ({exc})", argv)
        message = _add_paper_find_hint(f"could not reach the Probe service ({exc})", ShimExit.UNAVAILABLE, argv)
        print(f"probe: {message}.\n{_get_hints()}", file=sys.stderr)
        return _say_own_exit(argv, ShimExit.UNAVAILABLE, message)
    except KeyboardInterrupt:
        # Ctrl-C before its signals went to the command (starting the service, handing it over).
        return 128 + signal.SIGINT


def _run_handed_over_twice(argv: list[str], version: str, connect=None) -> int:
    """The command handed over with this process's fds (a retry once when the service restarted). `connect`:
    how it reaches its service (`_connect`, or a private service's)."""
    for attempt in range(2):
        try:
            door, connection, command_id, service_pid = _hand_over(argv, version, connect=connect)
        except RetryError as exc:
            if attempt == 0:
                _wait_for_restart(exc.service_pid)
                continue
            raise ShimError(str(exc), cause=str(exc)) from None
        except ShimError as exc:
            # Not handed over: nothing of it ran. Its own words are the cause (a sandbox's are said apart).
            if exc.cause is None and not isinstance(exc, SandboxedError):
                exc.cause = str(exc)
            raise
        end, status, has_launched = _run_handed_over(door, connection, command_id, argv)
        if status is not None:
            return status
        if (end or {}).get("reason") == NOT_STARTED and attempt == 0:
            _wait_for_restart(service_pid)
            continue
        return _finish(end, argv, is_unlaunched=not has_launched)
    message = "the Probe service restarted twice before this command started"
    raise ShimError(message, cause=message)


def _run_fenced(argv: list[str], version: str) -> int:
    """A sandboxed agent's `probe` (D30): asked through the drop folder (`transports`, Q1 = A), its
    output captured into the answer and printed here (no fds cross a folder, so no terminal: the
    service serves a fenced caller only commands that read or ask). SandboxedError when it is refused."""
    from probe.foundation.service_api import transports

    # The answer comes when the command ends (`probe ask --wait` may take minutes): one wait for it.
    with _explain_closed_sandbox():
        channel = transports.connect(FENCED_ANSWER_WAIT_S, client=Client.CLI, client_version=version)
    parameters = {"argv": list(argv), "argv0": sys.argv[0] if sys.argv else "probe", "cwd": _get_cwd(),
                  "env": dict(os.environ), "stdio": CommandStdio.CAPTURE, "stdin": ""}
    try:
        with _explain_closed_sandbox():  # the request file is written here
            answer = channel.call(Method.CLI_RUN, parameters)
    except ServiceError as exc:
        said = exc.message if hasattr(exc, "message") else str(exc)
        if (getattr(exc, "data", None) or {}).get("reason") == RefusedReason.SANDBOXED:
            raise SandboxedError(said, status=SANDBOXED_EXIT) from None
        print(f"probe: {_add_paper_find_hint(said, ShimExit.UNAVAILABLE, argv)}", file=sys.stderr)
        return _say_own_exit(argv, ShimExit.UNAVAILABLE, _add_paper_find_hint(str(exc), ShimExit.UNAVAILABLE, argv))
    finally:
        channel.close()
    sys.stdout.write(answer.get("stdout") or "")
    sys.stderr.write(answer.get("stderr") or "")
    return _finish(answer, argv)


def _run_privately(argv: list[str], version: str) -> int:
    """A command the service here fences, run on a private service of its own (S15, audit 12-13): this process's
    child, so inside its every sandbox, serving only this process, gone when the command ends. What it runs can
    do nothing this process could not; what its sandbox blocks fails here, said plainly (SANDBOX_BLOCKED)."""
    from probe.foundation.cli_shim.private_service import BlockedError, PrivateService

    service = PrivateService()
    try:
        service.start()
    except BlockedError as exc:
        raise SandboxedError(SANDBOX_BLOCKED.format(what=exc.what), status=SANDBOXED_EXIT) from None
    except OSError as exc:
        raise ShimError(f"could not start this command's own Probe service: {exc}", cause=str(exc)) from None
    try:
        return _run_handed_over_twice(argv, version, service.connect)
    finally:
        service.stop()


@contextlib.contextmanager
def _explain_closed_sandbox():
    """A sandbox that may not write the drop folder (an agent set up before its entry existed,
    0.406.0), or no service took the request: what fixes it, never a reinstall link."""
    try:
        yield
    except ConnectionRefusedError:
        raise FencedHereError(SANDBOX_NO_SERVICE) from None
    except OSError as exc:
        if exc.errno not in (errno.EROFS, errno.EACCES, errno.EPERM):
            raise
        raise ShimError(SANDBOX_CLOSED.format(folder=paths.get_drop_dir())) from None


def choose_service_root(version: str) -> None:
    """A `probe` from another copy than the machine's install (a checkout, a project venv) runs a
    service of its own, on its own code, under its own root (D13): that service records no
    session and serves only this copy's shims. The machine's install is runtime.json's."""
    if os.environ.get(paths.SERVICE_ROOT_ENV):
        return  # named already: a copy's own command runs `probe` again, or a read-only home's root
    recorded = start.runtime_python()
    if recorded is None or is_same_install(recorded):
        return
    digest = hashlib.sha256(os.fsencode(os.path.realpath(sys.prefix))).hexdigest()[:COPY_KEY_LEN]
    os.environ[paths.SERVICE_ROOT_ENV] = str(paths.root_dir() / paths.COPIES_DIRNAME / digest)
    paths.private_dir(paths.root_dir())
    start.write_runtime(sys.executable, version)


def is_same_install(python: str) -> bool:
    """Is `python` (the machine's recorded CLI interpreter) this interpreter, or one of its
    environment? The path as run, never resolved: two venvs' `bin/python` are links to one
    base interpreter. A framework build (Homebrew's) runs from a `bin/` outside its
    `sys.prefix`, so the interpreter's own path counts too."""
    try:
        if os.path.abspath(python) == os.path.abspath(sys.executable):
            return True
        theirs = os.path.realpath(os.path.dirname(os.path.dirname(os.path.abspath(python))))
        return theirs == os.path.realpath(sys.prefix)
    except OSError:
        return False


def _hand_over(argv: list[str], version: str, *, connect=None) -> tuple[socket.socket, Connection, str, int | None]:
    """`cli.run` answered and the door connected: the door (its turn, then the exit status come
    there), the connection (signals go there), the command's id and the service's pid. One
    more try when the service went away before it answered (a restart onto an update). `connect`: `_connect`
    unless named."""
    connect = connect or _connect
    env = dict(os.environ)
    if start.get_command_word(argv) == DOCTOR_COMMAND:
        env[drop.CALLER_DROP_ACCESS_ENV] = drop.get_caller_drop_access()
    parameters = {
        "argv": list(argv), "argv0": sys.argv[0] if sys.argv else "probe", "cwd": _get_cwd(),
        "env": env, "stdio": CommandStdio.FDS,
    }
    nofile = _get_open_files_limit()
    if nofile is not None:
        parameters["nofile"] = nofile  # the command gets this process's limit back
    for attempt in range(2):
        connection = connect(version, is_finishing_uninstall=start.get_command_word(argv) in start.FINISHING_COMMANDS)
        try:
            hello, answer = _call_pipelined(connection, version, parameters)
        except ServiceError as exc:
            connection.close()
            reason = exc.data.get("reason") if isinstance(exc.data, dict) else None
            if exc.code == ErrorCode.UNKNOWN_METHOD and attempt == 0:
                # A service from before `cli.run`: replaced while it is still that one (D15).
                _replace_older_service(version, getattr(exc, "service_hello", None))
                continue
            if exc.code == ErrorCode.UNKNOWN_METHOD:
                raise ShimError("the Probe service this machine starts is older than this probe (it has no "
                                f"`cli.run`), even after a restart.\n{_get_hints()}") from None
            if reason == RefusedReason.CALLER_GONE:  # the service is stopping: the next one runs it
                raise RetryError(exc.message, getattr(exc, "service_pid", None)) from None
            if reason == RefusedReason.UNINSTALLING:
                raise ShimError(exc.message) from None
            if exc.code == ErrorCode.BUSY:  # too many commands wait already: try again, as for an update
                raise ShimError(exc.message, ShimExit.UPDATING) from None
            if reason == RefusedReason.SANDBOXED:  # D30: the same exit and line as through the drop folder
                raise SandboxedError(exc.message, status=SANDBOXED_EXIT) from None
            raise ShimError(f"the Probe service refused this command: {exc.message}") from None
        except TimeoutError as exc:
            connection.close()
            raise ShimError(_explain_silence(exc)) from None
        except OSError:
            connection.close()
            if attempt == 0:
                continue
            raise ShimError("the Probe service closed the connection before it took this command",
                            ShimExit.SERVICE_LOST) from None
        try:
            door = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            door.settimeout(5.0)
            door.connect(answer["socket"])
            door.settimeout(None)
            pid = hello.get("pid")
            return door, connection, str(answer["command"]), pid if isinstance(pid, int) else None
        except (OSError, KeyError, TypeError) as exc:
            connection.close()
            raise ShimError(f"could not pass this terminal to the Probe service: {exc}") from None
    raise ShimError("the Probe service could not be reached")


#: The command whose report records this process's drop-folder access (anthrogen 12-17 J).
DOCTOR_COMMAND = "doctor"


#: How long a sandboxed agent's command, asked through the drop folder, may take to answer.
FENCED_ANSWER_WAIT_S = 1800.0


class FencedShim(Exception):
    """A sandbox refused this process the service's socket (EPERM / EACCES): it asks through the
    drop folder instead (`_run_fenced`)."""


def _connect(version: str, *, is_finishing_uninstall: bool = False) -> Connection:
    """A connection to this machine's service, starting one when none answers (for `probe
    uninstall` / `probe repair` after an uninstall stopped halfway too: they finish it).
    FencedShim when a sandbox refuses the socket, FencedHereError when this process's confinement kept the
    machine's service from starting: it is never spawned from inside a fence (D19)."""
    try:
        connection = Connection.open(2.0)
    except PermissionError as exc:
        if exc.errno in (errno.EPERM, errno.EACCES):
            raise FencedShim from None
    except OSError:
        pass
    else:
        with contextlib.suppress(OSError):  # before its hello: what answers may be a delivery service
            _record_install(version)
        return connection
    outcome = _ensure(version, is_finishing_uninstall=is_finishing_uninstall)
    until = _get_agent_start_until()
    is_told = False
    while True:
        try:
            return Connection.open(2.0)
        except OSError as exc:
            # A socket folder that is not this user's alone never heals by waiting (`require_private`).
            if outcome == start.Ensured.UNAVAILABLE and start.is_folder_hidden():
                raise ShimError(SANDBOX_HIDDEN.format(folder=paths.service_dir())) from None
            if outcome == start.Ensured.UNAVAILABLE and not start._is_spawnable():  # noqa: SLF001
                # Confined unlike its ancestors, or no_new_privs where the units are (a Slurm job on a shared home).
                raise FencedHereError(SANDBOX_NO_SERVICE) from None
            if outcome not in _STARTING or isinstance(exc, PermissionError) or not _can_wait(until):
                why = _explain(outcome, exc)
                raise ShimError(f"the Probe service is not running and did not start ({outcome}: {why}).\n"
                                f"{_get_hints()}",
                                cause=why if outcome == start.Ensured.UNINSTALLING else NO_ANSWER) from None
        if until is None and not is_told:
            print(f"probe: {STILL_STARTING}", file=sys.stderr)
            is_told = True
        time.sleep(START_RETRY_S)
        if until is not None:  # an agent's call asks again (another start once one died), to its deadline
            outcome = _ensure(version, is_finishing_uninstall=is_finishing_uninstall,
                              wait=min(START_WAIT_S, max(0.0, until - time.monotonic())))


#: Said once when a `probe` waits past START_WAIT_S for a service still starting (not to an agent's call).
STILL_STARTING = "the Probe service is still starting (a first start on this computer can take a minute)..."


def _can_wait(until: float | None) -> bool:
    """May a call that reached no service wait on? An agent's: until its deadline (`until`). Any other: while
    the service spawned is still starting (its process runs, up to `start.SPAWN_SETTLE_S`): a fresh Mac's
    first start outlasted START_WAIT_S, and the terminal's install said no_service."""
    if until is not None:
        return time.monotonic() + START_RETRY_S < until
    return start.is_spawn_starting(start.get_last_spawn(), time.time())


#: What `ensure` said when a later try may still reach a service: one is starting, or the start
#: back-off's minute will pass (an agent's call waits for those within its deadline).
_STARTING = (start.Ensured.SPAWNED, start.Ensured.STARTING, start.Ensured.BACKOFF, start.Ensured.RUNNING)


def _get_agent_start_until() -> float | None:
    """When an agent's call stops waiting for a starting service (on `time.monotonic()`, which pauses in
    sleep: plan I-F1), or None: not an agent's call."""
    left = get_seconds_left()
    if left is None:
        return None
    return time.monotonic() + left - AGENT_START_RESERVE_S


def _ensure(version: str, *, is_finishing_uninstall: bool = False, replacing: dict | None = None,
            wait: float = START_WAIT_S) -> str:
    """`ensure` with this shim's version as the floor (D15), waiting `wait` for the service to answer: a
    service older than this shim is stopped and a current one started, else `Ensured.OLDER`.
    `replacing`: the hello of a running service that refused this shim (-32601): replaced while it
    is still that one, whatever its version or runtime.json's says; a successor is used as it is."""
    _record_install(version)
    return start.ensure(wait=wait, min_version=version, is_finishing_uninstall=is_finishing_uninstall,
                        replacing=replacing, is_command=True)


def _record_install(version: str) -> None:
    """No install recorded (a pip install, a checkout): this interpreter is the CLI's. Recorded before
    the first request, not only before a start: a delivery service the SDK started steps aside for a
    CLI only where an install is recorded, and refuses `cli.run` otherwise (H-3)."""
    if start.runtime_python() is None and start.uninstall_barrier() is None:
        start.write_runtime(sys.executable, version)


def _explain_silence(exc: TimeoutError) -> str:
    """What a service that took this command and did not answer is doing. Safe to run again: a command nobody waits
    for at its door never starts."""
    from probe.foundation.service_state import PASSING_STATES, STATE_WORDS, load_service_state

    state = load_service_state(exc, has_greeted=getattr(exc, "has_greeted", False))
    said = f"the Probe service is {STATE_WORDS[state]}: it did not answer within {ANSWER_TIMEOUT_S:.0f} s."
    # The hints either way: with no status line to keep the silence, a stuck service reads "busy" every time.
    again = "  Run this again in a minute. If it says the same:\n" if state in PASSING_STATES else ""
    return f"{said}\n{again}{_get_hints()}"


def _explain(outcome: str, exc: OSError) -> str:
    if outcome == start.Ensured.UNINSTALLING and start.is_uninstall_orphaned():
        return HALFWAY_UNINSTALL
    reasons = {
        start.Ensured.UNINSTALLING: start.UNINSTALLING_MESSAGE,
        start.Ensured.BACKOFF: "it failed to start 3 times in the last minute",
        start.Ensured.UNAVAILABLE: "no Python to start it with",
    }
    if outcome in reasons:
        return reasons[outcome]
    spawn = start.get_last_spawn() if outcome in (start.Ensured.SPAWNED, start.Ensured.STARTING) else None
    age = time.time() - float(spawn["at"]) if spawn is not None else 0.0
    if spawn is not None and start.is_spawn_running(spawn):
        return f"it started {age:.0f} s ago and has not answered"
    if spawn is not None and age < start.SPAWN_SETTLE_S:  # an older record is not this call's start
        return "it exited before it answered: its log says why"
    return f"no answer: {exc}"


def _get_hints() -> str:
    """Where the service's log is, and how to repair it (the lifeboat only when it is there)."""
    try:
        log = str(paths.log_path())
    except OSError:
        log = "?"
    lifeboat = paths.state_dir() / "lifeboat" / "lifeboat.sh"
    try:
        has_lifeboat = lifeboat.is_file()
    except OSError:  # a home this process may not read (EACCES): the hints still print
        has_lifeboat = False
    reinstall = _get_reinstall_hint()
    fix = LIFEBOAT_HINT.format(lifeboat=lifeboat, reinstall=reinstall) if has_lifeboat else reinstall
    return f"  log: {log}\n  {fix}"


def _get_reinstall_hint() -> str:
    """Where to install Probe again: our page, or the one on this computer's own server. Reads files, asks nobody."""
    try:  # the SDK holds the config rules; loaded only here, once the command has already failed
        base_url = importlib.import_module("probe.sdk.settings.settings").resolve().base_url
        if importlib.import_module("probe.foundation.machine_slot").is_our_address(base_url):
            return REINSTALL_HINT
        site = importlib.import_module("probe.sdk.reads.links").dashboard_base_url(base_url)
    except Exception:  # noqa: BLE001 -- a broken install or config must not hide the message this ends
        return REINSTALL_HINT
    return OWN_REINSTALL_HINT.format(site=site) if site else OWN_REINSTALL_ASK


def _replace_older_service(version: str, hello: dict | None) -> None:
    """A service from before `cli.run` answered (-32601; `hello` its `service.hello` answer): it
    cannot serve this shim, so while the service on the socket is still that one it is stopped and
    one started whatever its version or runtime.json's says (a container upgraded in place records
    the old version, and the floor alone would leave every command on exit 75). A successor (another
    `probe` replaced it first, or it had gone) is used as it is. One that will not stop now (an
    update or an action runs) is the person's to retry."""
    if _ensure(version, replacing=hello if isinstance(hello, dict) else {}) == start.Ensured.OLDER:
        raise ShimError("an older Probe service runs here and will not stop now; try again in a moment",
                        ShimExit.UPDATING)


def _wait_for_restart(service_pid: int | None) -> None:
    """The service stops (or restarts): until its process is gone (it holds its lock until
    then, and `ensure` would wait on it), at most RESTART_WAIT_S."""
    deadline = time.monotonic() + RESTART_WAIT_S
    while service_pid is not None and time.monotonic() < deadline:
        try:
            os.kill(service_pid, 0)
        except ProcessLookupError:
            return
        except OSError:
            break
        time.sleep(0.05)
    _wait_until_gone()


def _wait_until_gone() -> None:
    deadline = time.monotonic() + REPLACE_WAIT_S
    while time.monotonic() < deadline:
        try:
            Connection.open(0.5).close()
        except OSError:
            return
        time.sleep(0.05)


def _call_pipelined(connection: Connection, version: str, parameters: dict) -> tuple[dict, dict]:
    """`service.hello` and `cli.run` in one write; both answers (ServiceError for an error)."""
    hello = build_hello(Client.CLI, version)
    connection.sock.settimeout(ANSWER_TIMEOUT_S)
    connection.sock.sendall(encode(request(1, Method.HELLO, hello)) + encode(request(2, Method.CLI_RUN, parameters)))
    connection._next_id = 2  # noqa: SLF001 -- the next call (a signal) numbers after these
    answers: dict = {}
    while len(answers) < 2:
        try:
            message = connection._read_message()  # noqa: SLF001
        except TimeoutError as exc:
            exc.has_greeted = 1 in answers  # it runs: only late
            raise
        if message.get("id") not in (1, 2):
            continue
        if "error" in message:
            error = message["error"] or {}
            failure = ServiceError(int(error.get("code", 0)), str(error.get("message", "")), error.get("data"))
            pid = answers.get(1, {}).get("pid")
            failure.service_pid = pid if isinstance(pid, int) else None  # whose restart to wait out
            failure.service_hello = answers.get(1)  # who refused: only that service is replaced
            raise failure
        answers[message["id"]] = message.get("result") or {}
    return answers[1], answers[2]


def _run_handed_over(door: socket.socket, connection: Connection, command_id: str,
                     argv: list[str] | None = None) -> tuple[dict | None, int | None, bool]:
    """Wait for the command's turn, pass the fds, wait for its end. `(end, None, has_launched)`, or
    `(None, status, True)` when a program of it outlived its command or the service (H5): its status
    is this shim's (`_wait_without_service`). `has_launched`: the command's program started. A
    failure once it did is a ShimError with no `cause`."""
    from probe.foundation.cli_shim.launches import ProgramLauncher
    from probe.foundation.cli_shim.signals import SignalForwarder

    launcher = None
    try:
        with SignalForwarder(connection, command_id) as forwarder:
            first = _wait_for_turn(door, forwarder)
            if first is not None:
                return first, None, False
            launcher = ProgramLauncher(*_send_fds(door))
            end = _wait_for_end(door, launcher, forwarder)
            status = _wait_without_service(end, launcher, forwarder, argv)
            return (end, None, launcher.has_launched) if status is None else (None, status, True)
    except OSError as exc:
        if launcher is None or not launcher.has_launched:
            raise
        raise ShimError(f"could not reach the Probe service ({exc}).\n{_get_hints()}") from None
    except ShimError as exc:
        if launcher is not None and launcher.has_launched:
            exc.cause = None
        raise
    finally:
        door.close()
        if launcher is not None:
            launcher.close()
        connection.close()


def _wait_without_service(end: dict | None, launcher, forwarder, argv: list[str] | None) -> int | None:
    """The command's program, waited for past the service or the command (vespper U-D1): its exit
    status, or None when there is none to wait for and `end` stands. A person's run (LAUNCH_COMMANDS)
    outlives the service (U-D6): one lost before its program started still starts it, and one lost
    after it ended still has its status."""
    launcher.report_exit()  # it may have ended since the loop last looked
    if launcher.program is not None:
        forwarder.restore()
        print(f"probe: {STILL_RECORDING if launcher.is_command_alive() else RECORDER_GONE}", file=sys.stderr)
        return launcher.wait_alone()
    # Not a hung host's before a program started: it holds our channel unread, so its command would look alive.
    is_lost = end is None or (end.get("exit") is None and (
        launcher.has_launched or end.get("reason") == SERVICE_LOST))
    if not is_lost or not _is_launch(argv):
        return None
    forwarder.restore()
    if not launcher.has_launched and launcher.is_command_alive():
        print(f"probe: {STILL_LAUNCHING}", file=sys.stderr)
    return launcher.wait_alone() if launcher.wait_for_program() else None


def _wait_for_turn(door: socket.socket, forwarder) -> dict | None:
    """Until the service asks for the fds (None), or the command ended before it started (its
    end). What it waits for is printed once it has waited WAITING_NOTICE_S."""
    since = time.monotonic()
    waiting_for: str | None = None
    is_told = False
    buffer = b""
    while True:
        timeout = None
        if waiting_for is not None and not is_told:
            timeout = max(0.0, since + WAITING_NOTICE_S - time.monotonic())
        ready, _, _ = _select([door, forwarder.read_fd, forwarder.connection.sock], timeout)
        if forwarder.read_fd in ready:
            forwarder.flush()
        if forwarder.connection.sock in ready:
            forwarder.drain_answers()
        if waiting_for is not None and not is_told and time.monotonic() - since >= WAITING_NOTICE_S:
            print(f"probe: waiting for {waiting_for}...", file=sys.stderr)
            is_told = True
        if door not in ready:
            continue
        chunk = _read_chunk(door)
        if not chunk:
            return {"exit": None}
        buffer += chunk
        while b"\n" in buffer:
            line, buffer = buffer.split(b"\n", 1)
            message = _parse(line)
            if message.get("ready"):
                return None
            if "exit" in message:
                return message
            if isinstance(message.get("waiting"), str):
                waiting_for = message["waiting"]


def _send_fds(door: socket.socket) -> tuple[socket.socket, socket.socket]:
    """Pass fds 0-2 (a closed one as /dev/null) and the command's end of its launcher channel;
    `(this shim's end, our copy of the command's end)`. The copy stays open until the command
    speaks (`ProgramLauncher`): macOS can collect a unix socket whose only reference is in
    flight, and the command then read EOF before the program's pid (`commands/DESIGN.md`)."""
    launcher, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    stdio, opened = [], []
    for fd in (0, 1, 2):
        try:
            os.fstat(fd)
            stdio.append(fd)
        except OSError:
            null = os.open(os.devnull, os.O_RDWR)
            opened.append(null)
            stdio.append(null)
    try:
        socket.send_fds(door, [b"F"], [*stdio, theirs.fileno()])
    except BaseException:
        launcher.close()
        theirs.close()
        raise
    finally:
        for fd in opened:
            os.close(fd)
    return launcher, theirs


def _wait_for_end(door: socket.socket, launcher, forwarder) -> dict | None:
    """The command's end, as the service sends it through the door (None when it went away);
    meanwhile the programs it asks for are started and their ends reported."""
    buffer = b""
    while b"\n" not in buffer:
        watched = [door, forwarder.read_fd, forwarder.connection.sock] + ([launcher.channel] if launcher.is_open else [])
        ready, _, _ = _select(watched, 0.1 if launcher.program else None)
        if forwarder.read_fd in ready:
            forwarder.flush()
        if forwarder.connection.sock in ready:
            forwarder.drain_answers()
        if launcher.channel in ready:
            launcher.receive()
        launcher.report_exit()
        if door not in ready:
            continue
        chunk = _read_chunk(door)
        if not chunk:
            return None
        buffer += chunk
    end = _parse(buffer.split(b"\n", 1)[0])
    return end or None


def _select(watched: list, timeout: float | None) -> tuple[list, list, list]:
    """`select` over what is still open (a closed socket's fileno is -1; an int is an fd)."""
    try:
        return select.select([w for w in watched if _is_open(w)], [], [], timeout)
    except InterruptedError:
        return [], [], []


def _is_open(watched) -> bool:
    if isinstance(watched, int):
        return watched >= 0
    try:
        return watched.fileno() >= 0
    except (OSError, ValueError):
        return False


def _read_chunk(door: socket.socket) -> bytes:
    try:
        return door.recv(4096)
    except OSError:
        return b""


def _parse(line: bytes) -> dict:
    try:
        message = json.loads(line.decode("utf-8"))
    except ValueError:
        return {}
    return message if isinstance(message, dict) else {}


def _finish(end: dict | None, argv: list[str] | None = None, *, is_unlaunched: bool = False) -> int:
    """The shim's status for the command's `end`. `is_unlaunched`: handed over to this shim, and no
    program of it started (a launch command then says its job never started)."""
    is_prelaunch = is_unlaunched and _is_launch(argv)
    if end is None or end.get("exit") is None:
        why = (end or {}).get("message") or "the Probe service stopped while running this command"
        if is_prelaunch:
            return _say_never_started(ShimExit.SERVICE_LOST,
                                      (end or {}).get("message") or "Probe's local service stopped", argv)
        print(f"probe: {why}", file=sys.stderr)
        return _say_own_exit(argv, ShimExit.SERVICE_LOST, why)
    if end.get("reason") == NO_HOST:
        status = run_local_help(argv or [])
        if status is not None:
            return status
        if is_prelaunch:
            return _say_never_started(ShimExit.UNAVAILABLE, NO_ANSWER, argv)
        why = _add_paper_find_hint(end.get("message") or "the Probe service could not start this command",
                                   ShimExit.UNAVAILABLE, argv)
        print(f"probe: {why}\n{_get_hints()}", file=sys.stderr)
        return _say_own_exit(argv, ShimExit.UNAVAILABLE, why)
    if end.get("message"):
        print(f"probe: {end['message']}", file=sys.stderr)
    number = end.get("signal")
    if isinstance(number, int):
        names = {int(getattr(signal, name)) for name in REPEATED_DEATHS if hasattr(signal, name)}
        if number in names:
            sys.stdout.flush()
            signal.signal(number, signal.SIG_DFL)
            os.kill(os.getpid(), number)
    return int(end["exit"])


#: A sandboxed agent's refused command exits 2, as it always did (`AGENT_EXIT_CODES[SANDBOXED]`).
SANDBOXED_EXIT = 2


def _say_sandboxed(message: str) -> int:
    """The fence's refusal of a sandboxed agent's command (D30), also as one line on stdout, `--json` or
    not (an agent branches on `reason`; fixes-1107b): `sandboxed` (`AgentInstallReason`'s word too), run
    it again outside the sandbox."""
    sys.stdout.write(json.dumps({"ok": False, "reason": RefusedReason.SANDBOXED, "message": message[:500],
                                 "next": None, "retry": "after_fix", "side_effects": "none", "attempt": None,
                                 **_get_error_keys(message, RefusedReason.SANDBOXED)}) + "\n")
    sys.stdout.flush()
    return SANDBOXED_EXIT


def _say_own_exit(argv: list[str] | None, status: int, message: str) -> int:
    """The shim's own exit (`ShimExit`): under `--json` (the command's own, before any `--`) also
    one line on stdout, `{"ok": false, "reason", "message", "error", "status", "code"}`, for a program
    that reads no stderr (plan D71: install.md branches on `reason`). Returns `status`."""
    reason = ShimReason.BY_EXIT.get(status)
    if _has_own_json(argv) and reason is not None:
        sys.stdout.write(json.dumps({"ok": False, "reason": reason, "message": message[:500],
                                     **_get_error_keys(message, reason)}) + "\n")
        sys.stdout.flush()
    return status


#: Copies of `json_errors.ROOT_VALUE_OPTIONS` and `json_errors.PASS_THROUGH_COMMANDS` (stdlib only).
ROOT_VALUE_OPTIONS = frozenset({"--base-url", "--spool-dir", "--keep-secrets"})
PASS_THROUGH_COMMANDS: dict[tuple[str, ...], tuple[int, frozenset[str]]] = {
    ("exec",): (0, frozenset({
        "--authored-by", "--commit", "--config", "--config-file", "--config-input", "--cwd", "--description",
        "--experiment", "--external-id", "--git", "--input", "--intent", "--launcher", "--name", "--output",
        "--outputs", "--parent", "--path", "--project", "--relation", "--repo", "--slug", "--stage", "--tag",
        "--token-ttl", "--venv",
    })),
    ("run", "resume"): (1, frozenset({"--checkpoint", "--config", "--download-to", "--rewind-to", "--token-ttl"})),
}


def _has_own_json(argv: list[str] | None) -> bool:
    """Does `probe <argv>` ask for `--json` in its own words: before `--`, and for a pass-through command
    before the first bare word past its leading arguments, option values skipped (`json_errors.get_own_args`; stdlib only, so copied)?"""
    own = list(argv or ())
    own = own[: own.index("--")] if "--" in own else own
    words: list[str] = []
    is_value, leading = False, 0
    for index, token in enumerate(own):
        if is_value:
            is_value = False
            continue
        if token.startswith("-"):
            command = PASS_THROUGH_COMMANDS.get(tuple(words))
            is_value = token == "--keep-secrets" or (  # Probe's own, anywhere (`command_rules/keep_option.py`)
                token in (command[1] if command else () if words else ROOT_VALUE_OPTIONS))
            continue
        command = PASS_THROUGH_COMMANDS.get(tuple(words))
        if command is not None and leading == command[0]:
            own = own[:index]
            break
        if command is not None:  # one of its own arguments (`run resume RUN`)
            leading += 1
            continue
        words.append(token)
    return "--json" in own


def _get_error_keys(message: str, code: str) -> dict:
    """The keys every `--json` failure carries (cli/commands/DESIGN.md, rule 4): `error`, `status`, `code`."""
    return {"error": message[:500], "status": None, "code": str(code)}


def _add_paper_find_hint(message: str, status: int, argv: list[str] | None) -> str:
    """`message` with `PAPER_FIND_ELSEWHERE` first when `probe paper find` reached no service (exit 69):
    its own lines follow, indented."""
    if status != ShimExit.UNAVAILABLE or not _is_paper_find(argv):
        return message
    return f"{PAPER_FIND_ELSEWHERE}\n  {message}"


def _is_paper_find(argv: list[str] | None) -> bool:
    """Is `probe <argv>` `probe paper find`? Its first two words, past options and root options' values."""
    words: list[str] = []
    is_value = False
    for token in argv or ():
        if is_value:
            is_value = False
        elif token.startswith("-"):
            is_value = token in ROOT_VALUE_OPTIONS
        elif len(words) < 2:
            words.append(token)
    return words == ["paper", "find"]


#: The root flags that may come before `--version` (`probe --async --version` prints it too).
ROOT_FLAGS = frozenset({"--async", "--sync"})


def _is_version_call(argv: list[str]) -> bool:
    """Is `probe <argv>` the root `--version`, after only root options (`--base-url URL`, `--async`)? click prints
    the version there before anything runs. Anything else (a command, `--help`, a word click would refuse) is not."""
    is_value = False
    for token in argv:
        if is_value:
            is_value = False
        elif token == "--version":
            return True
        elif token in ROOT_VALUE_OPTIONS:
            is_value = True
        elif token not in ROOT_FLAGS and token.split("=", 1)[0] not in ROOT_VALUE_OPTIONS:
            return False
    return False


def _is_launch(argv: list[str] | None) -> bool:
    """Does `probe <argv>` start a program of its own (LAUNCH_COMMANDS)? `get_command_word` reads
    past root options and `--` as the service's `commands.get_verb` does (`probe -- exec -- job`)."""
    return start.get_command_word(list(argv or ())) in LAUNCH_COMMANDS


def _say_never_started(status: int, cause: str, argv: list[str] | None = None) -> int:
    """One plain stderr line for a launch that failed before its job started: the cause, and that
    the job never ran (nothing on stdout: the job's own output goes there, unless the command's own
    `--json` asks for the error object). Returns `status`."""
    lines = cause.strip().splitlines()
    said = lines[0].rstrip(". ") if lines else NO_ANSWER
    advice = "" if "probe repair" in said or "uninstall" in said else f": {RELAUNCH_ADVICE}"
    print(f"probe: {said}. Your job never started{advice}.", file=sys.stderr)
    reason = ShimReason.BY_EXIT.get(status)
    if _has_own_json(argv) and reason is not None:
        sys.stdout.write(json.dumps({"ok": False, "reason": reason, "message": f"{said}. Your job never started",
                                     **_get_error_keys(f"{said}. Your job never started", reason)}) + "\n")
        sys.stdout.flush()
    return status


def _get_open_files_limit() -> int | None:
    try:
        import resource

        soft, _hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    except (ImportError, OSError, ValueError):
        return None
    return None if soft == resource.RLIM_INFINITY else int(soft)


def _get_cwd() -> str:
    try:
        return os.getcwd()
    except OSError:
        return os.environ.get("PWD") or os.environ.get("HOME") or "/"
