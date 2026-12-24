"""Start the program a run wraps: here, or by the `probe` shim when this command runs in the service (T42).

A `probe exec` runs as a child of the Probe service (`cli.run`), but its program must start where
the person launched `probe exec`: their terminal, cgroup, Slurm allocation, GPUs. So the shim
stays a minimal waiting parent: the command hands it the program over the launcher channel
(LAUNCHER_FD_ENV, set by the service on every command), and `ShimProcess` stands in for the
`subprocess.Popen` it would have been. Wire, one program at a time:

    command -> shim   {"argv", "cwd", "env", "fds": ["stdout", "stderr"]}\\n  + those fds (SCM_RIGHTS)
    shim -> command   {"pid": N}\\n  (or {"error": "..."}\\n), later {"exit": returncode, "cgroup": "..."}\\n
    command -> shim   {"signal": N}\\n
"""

from __future__ import annotations

import contextlib
import json
import os
import select
import shutil
import socket
import struct
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ....foundation.os_backend.ended_child import has_child_ended, load_cgroup
from ....foundation.service_api.env import SERVICE_OWNED_ENV

#: The fd of this command's launcher channel to its shim (set by the service, never the caller).
LAUNCHER_FD_ENV = "PROBE_LAUNCHER_FD"


class ProgramRefused(OSError):
    """The program never started: the shim answered `{"error": ...}`, or starting it here raised (a confirmed
    refusal, never a lost reply). Raised only where the program is started, never by what runs after it."""


class ProgramNotFound(ProgramRefused, FileNotFoundError):
    """Starting the program here found no such file (`FileNotFoundError` to every caller that catches one)."""


class ProgramNotPermitted(ProgramRefused, PermissionError):
    """Starting the program here was not permitted (`PermissionError` to every caller that catches one)."""


def is_refused_start(error: BaseException) -> bool:
    """Whether ``error`` proves the program never started (`ProgramRefused`). A missing shim reply is not one: the
    program may be running (R33); nor is an error after the program ran (a removed folder at the close)."""
    return isinstance(error, ProgramRefused)


@contextlib.contextmanager
def _mark_refused_start():
    """Re-raise a local start's `FileNotFoundError` / `PermissionError` as the `ProgramRefused` it proves."""
    try:
        yield
    except FileNotFoundError as exc:
        raise ProgramNotFound(*_get_oserror_args(exc)) from exc
    except PermissionError as exc:
        raise ProgramNotPermitted(*_get_oserror_args(exc)) from exc


def _get_oserror_args(error: OSError) -> tuple:
    """``error``'s constructor arguments, its file name included (`args` drops it)."""
    return (error.errno, error.strerror, error.filename) if error.errno is not None else error.args


@dataclass(frozen=True)
class MissingProgram:
    """Why a program cannot start here, and the exit code a shell gives for it (127 not found, 126 not runnable)."""

    reason: str
    exit_code: int


def get_absolute_folder(folder: str) -> str:
    """``folder`` in full, as the kernel finds it: a `..` after a link leaves the folder the link names, which
    `os.path.abspath` and a shell's `cd` get wrong. One with a `..` that is no folder (`gone/..`) stays as given, so
    starting a program there still fails: resolved, it would name a folder that is there."""
    if ".." not in Path(folder).parts:
        return os.path.abspath(folder)
    return os.path.realpath(folder) if os.path.isdir(folder) else folder


def find_missing_program(program: str, *, cwd: str | None = None, env: dict | None = None) -> MissingProgram | None:
    """None when ``program`` starts as the child would find it, else why not. A name is looked up on ``env``'s PATH
    (this process's by default) with relative entries taken from ``cwd`` (the child's folder, R36); a path is
    checked from ``cwd``."""
    folder = get_absolute_folder(cwd) if cwd else os.getcwd()
    if os.sep in program or (os.altsep and os.altsep in program):
        candidates = [os.path.join(folder, program)]
        where = "no such file"
    else:
        path = (os.environ if env is None else env).get("PATH", os.defpath)
        folders = [os.path.join(folder, entry) for entry in path.split(os.pathsep)]
        if shutil.which(program, path=os.pathsep.join(folders)) is not None:
            return None
        candidates = [os.path.join(entry, program) for entry in folders]
        where = "not on PATH"
    for candidate in candidates:
        if os.path.isfile(candidate):
            if os.access(candidate, os.X_OK):
                return None
            return MissingProgram(f"{program!r} is not executable (chmod +x it, or name its interpreter)", 126)
        if os.path.isdir(candidate) and len(candidates) == 1:
            return MissingProgram(f"{program!r} is a folder, not a program", 126)
    return MissingProgram(f"no program {program!r} here ({where})", 127)


def get_program_env(env: dict | None) -> dict:
    """The program's environment: `env` (else this process's), less what the service set on this
    command (`env.SERVICE_OWNED_ENV`, M6): the program, the shim's own child, finds its caller
    as its parent anyway."""
    source = os.environ if env is None else env
    return {name: value for name, value in source.items() if name not in SERVICE_OWNED_ENV}


def start_program(argv: list[str], *, cwd: str | None = None, env: dict | None = None, stdout=None,
                  stderr=None) -> LocalProcess | ShimProcess:
    """`subprocess.Popen(argv, ...)`, by the shim when this command has one (its stdin is the shim's)."""
    channel = _get_channel()
    env = get_program_env(env)
    if channel is None:
        with _mark_refused_start():
            return LocalProcess(argv, cwd=cwd, env=env, stdout=stdout, stderr=stderr)  # noqa: S603 -- the run's own program
    return ShimProcess(channel, argv, cwd=cwd, env=env, stdout=stdout, stderr=stderr)


def run_program(argv: list[str], *, cwd: str | None = None, env: dict | None = None,
                on_start: Callable[[int], None] | None = None,
                on_end: Callable[[str | None], None] | None = None) -> subprocess.CompletedProcess:
    """`subprocess.run(argv, cwd=..., env=..., check=False)`, through `start_program`: on Ctrl-C the
    program gets a moment to end on its own (it took the same Ctrl-C), then is killed. ``on_start`` learns its pid,
    ``on_end`` the cgroup it died in (`ended_cgroup`)."""
    channel = _get_channel()
    env = get_program_env(env)
    if channel is None:
        with _mark_refused_start():  # the start only: an error while waiting or killing proves nothing
            process = LocalProcess(argv, cwd=cwd, env=env)  # noqa: S603 -- the run's own program
        if on_start is not None:
            on_start(process.pid)
        with process:  # what `subprocess.run` does: Ctrl-C waits a moment in `communicate`, then kills
            try:
                process.communicate()
            except BaseException:
                process.kill()
                raise
        if on_end is not None:
            on_end(process.ended_cgroup)
        return subprocess.CompletedProcess(argv, process.returncode)
    process = ShimProcess(channel, argv, cwd=cwd, env=env)
    if on_start is not None:
        on_start(process.pid)
    try:
        returncode = process.wait()
        if on_end is not None:
            on_end(process.ended_cgroup)
        return subprocess.CompletedProcess(argv, returncode)
    except KeyboardInterrupt:
        with contextlib.suppress(subprocess.TimeoutExpired):
            process.wait(timeout=0.25)
        process.kill()
        process.wait()
        raise


def _get_channel() -> socket.socket | None:
    raw = os.environ.get(LAUNCHER_FD_ENV, "")
    if not raw.isdigit():
        return None
    try:
        channel = socket.socket(fileno=os.dup(int(raw)))
    except OSError:
        return None
    if channel.family != socket.AF_UNIX:
        channel.close()
        return None
    return channel


def get_starter_pid() -> int | None:
    """The process whose child the next program is, and in whose cgroup it starts: the shim, else this one. None when
    the system does not say who the shim is."""
    channel = _get_channel()
    if channel is None:
        return os.getpid()
    with channel:
        option = getattr(socket, "SO_PEERCRED", None)  # who made the pair: `cli_shim._send_fds`
        if option is None:
            return None
        try:
            pid, _uid, _gid = struct.unpack("3i", channel.getsockopt(socket.SOL_SOCKET, option, struct.calcsize("3i")))
        except OSError:
            return None
    return pid or None  # 0: a process outside this pid namespace


class LocalProcess(subprocess.Popen):
    """A program this process started. ``ended_cgroup``: the cgroup it died in, read before it is reaped."""

    ended_cgroup: str | None = None

    def wait(self, timeout: float | None = None) -> int:
        if timeout is None and self.returncode is None:
            try:
                if has_child_ended(self.pid, should_wait=True):
                    self.ended_cgroup = load_cgroup(self.pid)
            except KeyboardInterrupt:  # as `Popen.wait`: it took the same Ctrl-C, and gets a moment to end
                with contextlib.suppress(subprocess.TimeoutExpired):
                    super().wait(timeout=0.25)
                raise
        return super().wait(timeout)


class ShimProcess:
    """A program the shim started (its own child): what `subprocess.Popen` offers of one."""

    #: The cgroup it died in, as the shim read it; None from a shim that is gone or older.
    ended_cgroup: str | None = None

    def __init__(self, channel: socket.socket, argv: list[str], *, cwd: str | None, env: dict | None,
                 stdout=None, stderr=None) -> None:
        self.args = list(argv)
        self.channel = channel
        self.returncode: int | None = None
        self._buffer = b""
        named, fds = [], []
        for name, stream in (("stdout", stdout), ("stderr", stderr)):
            if stream is not None:
                named.append(name)
                fds.append(stream if isinstance(stream, int) else stream.fileno())
        request = {"argv": self.args, "cwd": get_absolute_folder(cwd) if cwd else os.getcwd(),
                   "env": dict(os.environ if env is None else env), "fds": named}
        data = json.dumps(request).encode("utf-8") + b"\n"
        sent = socket.send_fds(channel, [data[:65536]], fds) if fds else channel.send(data[:65536])
        if sent < len(data):
            channel.sendall(data[sent:])
        answer = self._read(None)
        if answer is None or not isinstance(answer.get("pid"), int):
            channel.close()
            if answer is not None and answer.get("error"):
                raise ProgramRefused(answer["error"])
            raise OSError("the probe shim did not start the program")
        self.pid = answer["pid"]

    def _read(self, timeout: float | None) -> dict | None:
        deadline = None if timeout is None else time.monotonic() + timeout
        while b"\n" not in self._buffer:
            left = None if deadline is None else max(0.0, deadline - time.monotonic())
            ready, _, _ = select.select([self.channel], [], [], left)
            if not ready:
                raise subprocess.TimeoutExpired(self.args, timeout)
            chunk = self.channel.recv(65536)
            if not chunk:
                return None
            self._buffer += chunk
        line, self._buffer = self._buffer.split(b"\n", 1)
        message = json.loads(line.decode("utf-8"))
        return message if isinstance(message, dict) else None

    def poll(self) -> int | None:
        if self.returncode is None:
            with contextlib.suppress(subprocess.TimeoutExpired):
                self.wait(timeout=0)
        return self.returncode

    def wait(self, timeout: float | None = None) -> int:
        while self.returncode is None:
            message = self._read(timeout)
            if message is None:
                self.returncode = -9  # the shim is gone, and its program with it: as a kill
            elif isinstance(message.get("exit"), int):
                self.returncode = message["exit"]
                cgroup = message.get("cgroup")
                self.ended_cgroup = cgroup if isinstance(cgroup, str) else None
        return self.returncode

    def send_signal(self, number: int) -> None:
        if self.returncode is None:
            with contextlib.suppress(OSError):
                self.channel.sendall(json.dumps({"signal": int(number)}).encode("utf-8") + b"\n")

    def kill(self) -> None:
        import signal

        self.send_signal(signal.SIGKILL)

    def __enter__(self) -> ShimProcess:
        return self

    def __exit__(self, *exc: object) -> None:
        with contextlib.suppress(Exception):
            self.wait()
        self.channel.close()
