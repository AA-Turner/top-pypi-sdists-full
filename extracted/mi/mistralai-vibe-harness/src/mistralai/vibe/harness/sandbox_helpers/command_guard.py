"""Run a bash command under a guard fork in its own session, owning its timeout, stop and call
record across helper loss. POSIX only."""

import contextlib
import json
import os
import select
import signal
import subprocess
from collections.abc import Mapping

from . import running_calls

# macOS rejects ITIMER_REAL above 100_000_000 s (~3.17 years) with EINVAL.
_MAX_ITIMER_SECONDS = 100_000_000


class GuardedCommand:
    """A started command, read as a `subprocess.Popen`; `pid` is the shell's and its group."""

    def __init__(self, args: str, pid: int, guard: int, status: int) -> None:
        self.args = args
        self.pid = pid
        self.returncode: int | None = None
        self.timed_out = False
        self.stopped = False
        self._guard = guard
        self._status = status
        self._buffer = b""

    def poll(self) -> int | None:
        try:
            return self.wait(timeout=0)
        except subprocess.TimeoutExpired:
            return None

    def wait(self, timeout: float | None = None) -> int:
        if self.returncode is not None:
            return self.returncode
        while data := self._read(timeout):
            self._buffer += data
        for line in self._buffer.decode("ascii").splitlines():
            if line == "timed_out":
                self.timed_out = True
            elif line == "stopped":
                self.stopped = True
            elif line.startswith("exited "):
                self.returncode = int(line.removeprefix("exited "))
        if self.returncode is None:
            self.returncode = -1
            # The guard died before it reaped the shell, as when the command kills it.
            with contextlib.suppress(OSError):
                os.killpg(self.pid, signal.SIGKILL)
        with contextlib.suppress(ChildProcessError):
            os.waitpid(self._guard, 0)
        os.close(self._status)
        return self.returncode

    def _read(self, timeout: float | None) -> bytes:
        if not select.select([self._status], [], [], timeout)[0]:
            raise subprocess.TimeoutExpired(self.args, timeout or 0)
        return os.read(self._status, 4096)

    def stop(self, grace_seconds: float = running_calls.STOP_GRACE_SECONDS) -> None:
        """Ask the guard to kill the group; past `grace_seconds`, SIGKILL both. The guard is
        unreaped, so the shell's group id remains the command's while unreaped or running."""

        if self.returncode is not None:
            return
        # SIGCONT first: the command may have stopped its guard, `kill -STOP $PPID`.
        os.kill(self._guard, signal.SIGCONT)
        os.kill(self._guard, signal.SIGTERM)
        try:
            self.wait(timeout=grace_seconds)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(OSError):
                os.killpg(self.pid, signal.SIGKILL)
            os.kill(self._guard, signal.SIGKILL)
            self.wait()


def start(
    command: str,
    *,
    cwd: str,
    env: Mapping[str, str],
    stdout: int,
    stderr: int,
    timeout_seconds: float,
    call_key: str | None,
) -> GuardedCommand:
    """Start `command` under a guard; return once running and recorded, or raise `OSError`."""

    status_read, status_write = os.pipe()
    # Pending in the guard until it takes it: a stop sent before then still stops the call.
    blocked = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})
    try:
        guard = os.fork()
    except BaseException:
        signal.pthread_sigmask(signal.SIG_SETMASK, blocked)
        os.close(status_read)
        os.close(status_write)
        raise
    if guard == 0:
        try:
            _guard(command, cwd, env, stdout, stderr, timeout_seconds, call_key, status_write)
        finally:
            os._exit(0)
    signal.pthread_sigmask(signal.SIG_SETMASK, blocked)
    os.close(status_write)
    first = b""
    while not first.endswith(b"\n") and (data := os.read(status_read, 1)):
        first += data
    word, _, value = first.decode("ascii").rstrip("\n").partition(" ")
    if word == "started":
        return GuardedCommand(command, int(value), guard, status_read)
    with contextlib.suppress(ChildProcessError):
        os.waitpid(guard, 0)
    os.close(status_read)
    if word == "not_started":
        raise OSError(*json.loads(value))
    raise ChildProcessError("the command's guard ended before the command started")


def _guard(
    command: str,
    cwd: str,
    env: Mapping[str, str],
    stdout: int,
    stderr: int,
    timeout_seconds: float,
    call_key: str | None,
    status: int,
) -> None:
    signal.set_wakeup_fd(-1)
    os.setsid()
    stop_requested = []
    # Installed before spawn; macOS drops default-action blocked SIGCHLD so sigwait would miss it.
    signal.signal(signal.SIGTERM, lambda *_: stop_requested.append(True))
    signal.signal(signal.SIGCHLD, lambda *_: None)
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    try:
        _detach(status, stdout, stderr)
        process = subprocess.Popen(  # noqa: S602
            command,
            shell=True,  # nosec B602 - the model's command, in its sandbox
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            env=env,
            stdout=stdout,
            stderr=stderr,
            process_group=0,
        )
    except OSError as error:
        _send(status, "not_started", json.dumps([error.errno, error.strerror, error.filename]))
        return
    os.close(stdout)
    if stderr != stdout:
        os.close(stderr)
    waited = {signal.SIGTERM, signal.SIGALRM, signal.SIGCHLD}
    try:
        with running_calls.recorded(call_key, process.pid):
            _send(status, "started", str(process.pid))
            signal.pthread_sigmask(signal.SIG_BLOCK, waited)
            signal.setitimer(signal.ITIMER_REAL, min(timeout_seconds, _MAX_ITIMER_SECONDS))
            received = signal.SIGTERM if stop_requested else None
            while process.poll() is None:
                if received in (signal.SIGTERM, signal.SIGALRM):
                    _send(status, "stopped" if received == signal.SIGTERM else "timed_out")
                    _kill(process)
                received = signal.sigwait(waited)
    finally:
        # A guard that fails leaves no command without a time limit or unreaped child.
        if process.returncode is None:
            _kill(process)
            with contextlib.suppress(ChildProcessError):
                process.wait()
        else:
            _send(status, "exited", str(process.returncode))


def _detach(status: int, stdout: int, stderr: int) -> None:
    # The helper's descriptors close with it: the executor waits for its stdout to close.
    null = os.open(os.devnull, os.O_RDWR)
    for descriptor in (0, 1, 2):
        os.dup2(null, descriptor)
    try:
        open_descriptors = [int(name) for name in os.listdir("/dev/fd")]
    except OSError:
        open_descriptors = list(range(max(os.sysconf("SC_OPEN_MAX"), 1024)))
    for descriptor in open_descriptors:
        if descriptor > 2 and descriptor not in (status, stdout, stderr):
            with contextlib.suppress(OSError):
                os.close(descriptor)


def _kill(process: subprocess.Popen[bytes]) -> None:
    # Only before the reap: the group's number is still the shell's.
    if process.returncode is None:
        with contextlib.suppress(OSError):
            os.killpg(process.pid, signal.SIGKILL)


def _send(status: int, *words: str) -> None:
    # The helper may be gone: the command still ends.
    with contextlib.suppress(OSError):
        os.write(status, f"{' '.join(words)}\n".encode("ascii"))
