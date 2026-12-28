"""POSIX pseudo-terminal and pipe ownership for the background-process server."""

import contextlib
import ctypes
import errno
import fcntl
import os
import pty
import pwd
import select
import signal
import subprocess
import sys
import threading
import time
from _thread import LockType
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from ..shell import COMMAND_MARKER_ENV, resolve_command_shell
from .backend import ProcessBackend, ProcessHandle, helper_python_command
from .protocol import (
    CLEAN_ENV_LANG,
    CLEAN_ENV_NETWORK_NAMES,
    CLEAN_ENV_PATH,
    POSIX_PIPES_BOOTSTRAP_MARKER,
    POSIX_PTY_BOOTSTRAP_MARKER,
    PROCESS_STOP_GRACE_SECONDS,
    STDERR_TAIL_BYTES,
    ProcessCommandEnvironment,
    ProcessEnvBase,
    ProcessProtocolError,
    ProcessStdio,
)

CONTROL_BYTES = {
    "ctrl_c": b"\x03",
    "ctrl_d": b"\x04",
    "ctrl_z": b"\x1a",
    "esc": b"\x1b",
    "tab": b"\x09",
    "enter": b"\r",
    "backspace": b"\x7f",
    "up": b"\x1b[A",
    "down": b"\x1b[B",
    "left": b"\x1b[D",
    "right": b"\x1b[C",
}
_WRITE_RETRY_SECONDS = 1.0
# A pipes process, such as a stdio MCP server, reads its input only between requests, so a
# write to it also waits before the first byte. The limit stays under the client's 10 s
# response timeout.
_PIPES_WRITE_SECONDS = 5.0
_PR_SET_CHILD_SUBREAPER = 36

PROCESS_ENV_DEFAULTS = {
    "TERM": "xterm-256color",
    "COLUMNS": "120",
    "LINES": "40",
    "GIT_PAGER": "cat",
    "PAGER": "cat",
    "LESS": "-FX",
    "DEBIAN_FRONTEND": "noninteractive",
}
"""What an `inherit` child gets unless the server's environment or its `env` sets it, so a
pager never waits for input and a terminal-aware program gets a terminal type on any image."""

# Locale variables the bootstrap interpreter can add or coerce at startup
# (LC_CTYPE on Linux, __CF_USER_TEXT_ENCODING on macOS). The launcher passes each
# one's wanted value, or its absence, after the command so the bootstrap restores
# what the caller set and removes only what the interpreter added.
_BOOTSTRAP_LOCALE_ENV_NAMES = ("LC_CTYPE", "__CF_USER_TEXT_ENCODING")


# Loader variables the bootstrap interpreter itself may need to start: a Python linked to a
# shared libpython outside the loader's default paths finds it only through them, and a
# `clean` child's environment has none. The launcher gives the bootstrap the server's own
# when the child's environment leaves them unset, and has the bootstrap remove them again
# before the exec, so the child still gets exactly the environment the caller asked for.
_BOOTSTRAP_LOADER_ENV_NAMES = ("LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH", "DYLD_FALLBACK_LIBRARY_PATH")


def _bootstrap_launch(env: Mapping[str, str]) -> tuple[dict[str, str], list[str]]:
    """The bootstrap's environment, and the overrides it applies before it execs a child whose
    environment is ``env``."""
    loader = {
        name: value
        for name in _BOOTSTRAP_LOADER_ENV_NAMES
        if name not in env and (value := os.environ.get(name))
    }
    overrides = [
        f"{name}={env[name]}" if name in env else name for name in _BOOTSTRAP_LOCALE_ENV_NAMES
    ]
    return {**env, **loader}, [*overrides, *loader]


# Runs in the child before exec: a Python parent leaves SIGPIPE and SIGXFSZ ignored
# and its signal mask inherited, and the exec'd shell keeps both. The bootstrap
# interpreter can also add or coerce locale variables at startup, and starts with loader
# variables the child may not get (`_bootstrap_launch`); sys.argv[3:] carries each one's
# wanted value (NAME=VALUE) or its absence (NAME), so the exec'd shell gets exactly the
# environment the caller asked for.
_SIGNAL_RESET = """\
if hasattr(signal, "pthread_sigmask"):
    signal.pthread_sigmask(signal.SIG_SETMASK, [])
for name in ("SIGPIPE", "SIGXFSZ"):
    if sig := getattr(signal, name, None):
        signal.signal(sig, signal.SIG_DFL)
for entry in sys.argv[3:]:
    name, sep, value = entry.partition("=")
    if sep:
        os.environ[name] = value
    else:
        os.environ.pop(name, None)
"""

_CHILD_BOOTSTRAP = (
    """\
import fcntl
import os
import signal
import sys
import termios

signal.signal(signal.SIGHUP, signal.SIG_IGN)
fcntl.ioctl(0, termios.TIOCSCTTY, 0)
"""
    + _SIGNAL_RESET
    + """os.execve(sys.argv[1], [sys.argv[1], "-c", sys.argv[2]], os.environ)
"""
)

_PIPES_CHILD_BOOTSTRAP = (
    """\
import os
import signal
import sys

"""
    + _SIGNAL_RESET
    + """os.execve(sys.argv[1], [sys.argv[1], "-c", sys.argv[2]], os.environ)
"""
)


@dataclass(slots=True)
class PosixProcessHandle(ProcessHandle):
    process: subprocess.Popen[bytes]
    # Both are the terminal's master descriptor unless the process uses pipes.
    input_fd: int
    output_fd: int
    stdio: ProcessStdio = "terminal"
    # A pipes process only: its stderr pipe, -1 once closed.
    stderr_fd: int = -1
    stderr_tail: bytearray | None = None
    stopping: bool = False
    terminal_closed: bool = False
    _terminal_lock: LockType = field(default_factory=threading.Lock, repr=False)
    _reap_lock: LockType = field(default_factory=threading.Lock, repr=False)

    def poll(self) -> int | None:
        return self.process.poll()

    def wait(self) -> int:
        return self.process.wait()

    def write(self, value: bytes) -> int:
        with self._terminal_lock:
            if self.terminal_closed:
                raise OSError(errno.EBADF, "terminal input is closed")
            pipes = self.stdio == "pipes"
            total = 0
            deadline = time.monotonic() + (_PIPES_WRITE_SECONDS if pipes else _WRITE_RETRY_SECONDS)
            while total < len(value):
                blocked: BlockingIOError | None = None
                try:
                    written = os.write(self.input_fd, value[total:])
                except BlockingIOError as error:
                    blocked = error
                    written = 0
                if written:
                    total += written
                    continue
                if total == 0 and not pipes:
                    return 0
                remaining = deadline - time.monotonic()
                if remaining > 0:
                    _, writable, _ = select.select([], [self.input_fd], [], remaining)
                    if writable:
                        continue
                if total == 0:
                    return 0
                raise blocked or BlockingIOError(errno.EAGAIN, "terminal write would block")
            return total

    def read(self, max_bytes: int = 65_536) -> bytes | None:
        self._reap_adopted_descendants()
        descriptors = [self.output_fd] if self.stderr_fd < 0 else [self.output_fd, self.stderr_fd]
        readable, _, _ = select.select(descriptors, [], [], 0.1)
        if self.stderr_fd in readable:
            self.read_stderr()
        if self.output_fd not in readable:
            return None
        try:
            output = os.read(self.output_fd, max_bytes)
        except BlockingIOError:
            return None
        except OSError as error:
            if error.errno != errno.EIO:
                raise
            output = b""
        return output

    def read_stderr(self) -> None:
        if self.stderr_fd < 0:
            return
        assert self.stderr_tail is not None
        try:
            chunk = os.read(self.stderr_fd, 65_536)
        except BlockingIOError:
            return
        if not chunk:
            os.close(self.stderr_fd)
            self.stderr_fd = -1
            return
        self.stderr_tail += chunk
        del self.stderr_tail[:-STDERR_TAIL_BYTES]

    def group_is_alive(self) -> bool:
        self._reap_adopted_descendants()
        try:
            os.killpg(self.process.pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True

    def _reap_adopted_descendants(self) -> None:
        if sys.platform != "linux":
            return
        with self._reap_lock:
            while True:
                try:
                    child = os.waitid(
                        os.P_PGID,
                        self.process.pid,
                        os.WEXITED | os.WNOHANG | os.WNOWAIT,
                    )
                except ChildProcessError:
                    return
                if child is None:
                    return
                if child.si_pid == self.process.pid:
                    self.process.poll()
                    continue
                with contextlib.suppress(ChildProcessError):
                    os.waitid(os.P_PID, child.si_pid, os.WEXITED | os.WNOHANG)

    def wait_for_group_exit(self, timeout: float | None = None) -> bool:
        deadline = None if timeout is None else time.monotonic() + timeout
        while self.group_is_alive():
            self.process.poll()
            if deadline is not None and time.monotonic() >= deadline:
                return False
            time.sleep(0.02)
        return True

    def stop(self, grace_seconds: float = PROCESS_STOP_GRACE_SECONDS) -> None:
        with self._terminal_lock:
            self.stopping = True
            if not self.group_is_alive():
                self.process.wait()
                return
            # EPERM: on macOS, a group of only exited processes, which the wait below reaps;
            # otherwise a process this server may not signal, and the stop times out
            # (TimeoutExpired: its callers record the stop as unresolved).
            try:
                os.killpg(self.process.pid, signal.SIGTERM)
            except ProcessLookupError:
                self.process.wait()
                return
            except PermissionError:
                pass
            if self.wait_for_group_exit(grace_seconds):
                self.process.wait()
                return
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                self.process.wait()
                return
            except PermissionError:
                pass
            if not self.wait_for_group_exit(grace_seconds):
                raise subprocess.TimeoutExpired(self.process.args, grace_seconds)
            self.process.wait()

    def close_terminal(self) -> None:
        with self._terminal_lock:
            if self.terminal_closed:
                return
            self.terminal_closed = True
            descriptors = {self.input_fd, self.output_fd, self.stderr_fd} - {-1}
            self.input_fd = -1
            self.output_fd = -1
            self.stderr_fd = -1
            for descriptor in descriptors:
                try:
                    os.close(descriptor)
                except OSError as error:
                    if error.errno != errno.EBADF:
                        raise


def clean_environment() -> dict[str, str]:
    """The base of a `clean` child: none of the server's variables but these.

    The sandbox's CA bundle and proxy settings come from the server's own environment, never
    from the request, so a server can reach the network the way the sandbox does and they never
    travel in Workflow history.
    """
    environment = {
        "PATH": CLEAN_ENV_PATH,
        "LANG": CLEAN_ENV_LANG,
        "HOME": os.environ.get("HOME") or pwd.getpwuid(os.getuid()).pw_dir,
    }
    for name in ("TMPDIR", *CLEAN_ENV_NETWORK_NAMES):
        if value := os.environ.get(name):
            environment[name] = value
    return environment


class PosixProcessBackend(ProcessBackend):
    command_environments: frozenset[ProcessCommandEnvironment] = frozenset({"unix"})
    env_bases: frozenset[ProcessEnvBase] = frozenset({"inherit", "clean"})

    def __init__(self) -> None:
        # reap_orphans defers to its next call while a start runs: from fork to
        # registration, the new command is a child it would mistake for an
        # orphan. Starts do not wait for each other.
        self._registry_lock = threading.Lock()
        self._starting = 0
        self._started: dict[int, subprocess.Popen[bytes]] = {}
        self._is_subreaper = False

    def configure_process_server(self) -> None:
        if sys.platform != "linux":
            return
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.prctl(_PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0:
            error_number = ctypes.get_errno()
            raise OSError(error_number, os.strerror(error_number))
        self._is_subreaper = True

    def reap_orphans(self) -> None:
        # As a subreaper, the server adopts every orphaned descendant, including
        # those that left their command's group with setsid, which no handle
        # waits for: each stays a zombie for as long as the server lives unless
        # reaped here. A command the server started keeps its exit status for
        # its handle: Popen.poll collects it into the handle's process.
        if sys.platform != "linux":
            return
        if not self._is_subreaper:
            return
        while True:
            try:
                child = os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
            except ChildProcessError:
                return
            if child is None:
                return
            with self._registry_lock:
                if self._starting:
                    return
                process = self._started.pop(child.si_pid, None)
                if process is not None and process.returncode is None:
                    self._started[child.si_pid] = process
                    if process.poll() is None:
                        # Another thread is collecting the command's exit status.
                        # waitid would report this child again, so stop here.
                        return
                    continue
                with contextlib.suppress(ChildProcessError):
                    os.waitid(os.P_PID, child.si_pid, os.WEXITED | os.WNOHANG)

    def lock_file(self, descriptor: int, *, blocking: bool) -> None:
        flags = fcntl.LOCK_EX if blocking else fcntl.LOCK_EX | fcntl.LOCK_NB
        fcntl.flock(descriptor, flags)

    def watch_parent(self, parent_pid: int) -> Callable[[], bool]:
        # An orphan is adopted by init or a subreaper, so its parent ID changes when its parent
        # ends. Comparing with `parent_pid` also covers a parent that ended before this call.
        return lambda: os.getppid() != parent_pid

    def start_process(
        self,
        command: str,
        *,
        command_environment: ProcessCommandEnvironment,
        cwd: str,
        env: dict[str, str],
        base_env: Mapping[str, str] | None = None,
        env_base: ProcessEnvBase = "inherit",
        stdio: ProcessStdio = "terminal",
    ) -> PosixProcessHandle:
        if command_environment != "unix":
            raise ProcessProtocolError(
                "unsupported_command_environment",
                f"POSIX does not support the {command_environment} command environment",
            )
        if env_base == "clean":
            child_env = clean_environment()
        else:
            child_env = {**PROCESS_ENV_DEFAULTS, **(os.environ if base_env is None else base_env)}
        child_env.update(env)
        child_env[COMMAND_MARKER_ENV] = "1"
        shell = resolve_command_shell(env=None if env_base == "clean" else base_env)
        if stdio == "pipes":
            return self._start_with_pipes(command, cwd=cwd, env=child_env, shell=shell)
        master_fd, slave_fd = pty.openpty()
        process: subprocess.Popen[bytes] | None = None
        try:
            with self._registry_lock:
                self._starting += 1
            try:
                launch_env, overrides = _bootstrap_launch(child_env)
                if getattr(sys, "frozen", False):
                    launch_command = [
                        sys.executable,
                        POSIX_PTY_BOOTSTRAP_MARKER,
                        shell,
                        command,
                        *overrides,
                    ]
                else:
                    launch_command = helper_python_command(
                        "-c", _CHILD_BOOTSTRAP, shell, command, *overrides
                    )
                process = subprocess.Popen(
                    launch_command,
                    cwd=cwd or None,
                    env=launch_env,
                    stdin=slave_fd,
                    stdout=slave_fd,
                    stderr=slave_fd,
                    close_fds=True,
                    start_new_session=True,
                )
            finally:
                self._register_start(process)
            os.close(slave_fd)
            slave_fd = -1
            os.set_blocking(master_fd, False)
        except BaseException:
            if process is not None:
                with contextlib.suppress(OSError):
                    os.killpg(process.pid, signal.SIGKILL)
                with contextlib.suppress(OSError):
                    process.kill()
                with contextlib.suppress(BaseException):
                    process.wait(timeout=PROCESS_STOP_GRACE_SECONDS)
            with contextlib.suppress(OSError):
                os.close(master_fd)
            if slave_fd >= 0:
                with contextlib.suppress(OSError):
                    os.close(slave_fd)
            raise
        assert process is not None
        return PosixProcessHandle(process=process, input_fd=master_fd, output_fd=master_fd)

    def _register_start(self, process: subprocess.Popen[bytes] | None) -> None:
        with self._registry_lock:
            self._starting -= 1
            self._started = {
                pid: started for pid, started in self._started.items() if started.returncode is None
            }
            if process is not None:
                self._started[process.pid] = process

    def _start_with_pipes(
        self, command: str, *, cwd: str, env: dict[str, str], shell: str
    ) -> PosixProcessHandle:
        input_read, input_write = os.pipe()
        output_read, output_write = os.pipe()
        stderr_read, stderr_write = os.pipe()
        child_descriptors = [input_read, output_write, stderr_write]
        process: subprocess.Popen[bytes] | None = None
        try:
            with self._registry_lock:
                self._starting += 1
            try:
                launch_env, overrides = _bootstrap_launch(env)
                if getattr(sys, "frozen", False):
                    launch_command = [
                        sys.executable,
                        POSIX_PIPES_BOOTSTRAP_MARKER,
                        shell,
                        command,
                        *overrides,
                    ]
                else:
                    launch_command = helper_python_command(
                        "-c", _PIPES_CHILD_BOOTSTRAP, shell, command, *overrides
                    )
                process = subprocess.Popen(
                    launch_command,
                    cwd=cwd or None,
                    env=launch_env,
                    stdin=input_read,
                    stdout=output_write,
                    stderr=stderr_write,
                    close_fds=True,
                    start_new_session=True,
                )
            finally:
                self._register_start(process)
            while child_descriptors:
                os.close(child_descriptors.pop())
            os.set_blocking(input_write, False)
            os.set_blocking(output_read, False)
            os.set_blocking(stderr_read, False)
        except BaseException:
            if process is not None:
                with contextlib.suppress(OSError):
                    os.killpg(process.pid, signal.SIGKILL)
                with contextlib.suppress(OSError):
                    process.kill()
                with contextlib.suppress(BaseException):
                    process.wait(timeout=PROCESS_STOP_GRACE_SECONDS)
            for descriptor in (*child_descriptors, input_write, output_read, stderr_read):
                with contextlib.suppress(OSError):
                    os.close(descriptor)
            raise
        assert process is not None
        return PosixProcessHandle(
            process=process,
            input_fd=input_write,
            output_fd=output_read,
            stdio="pipes",
            stderr_fd=stderr_read,
            stderr_tail=bytearray(),
        )

    def encode_controls(self, controls: list[str]) -> bytes:
        try:
            return b"".join(CONTROL_BYTES[control] for control in controls)
        except KeyError as error:
            raise ValueError(f"unsupported control key: {error.args[0]}") from error
