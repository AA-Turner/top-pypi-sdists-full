"""One private Probe service for one command the machine service fences (S15, audit 12-13): this `probe`'s own
child, so inside every sandbox it is in; it serves only this process and goes when the command ends. Stdlib only."""

from __future__ import annotations

import contextlib
import errno
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time
from pathlib import Path

from probe.foundation import own_python
from probe.foundation.service_api import paths, start
from probe.foundation.service_api.service_api import Connection, ServiceError
from probe.foundation.service_api.vocabularies import Client
from probe.foundation.service_api.wire import Method

#: A private root's folder name starts so: its service removes only such a folder at its end (`paths.is_private_root`).
ROOT_PREFIX = paths.PRIVATE_ROOT_PREFIX
#: How long a private service may take to answer (a cold start is 1-3 s; a node under load takes longer).
START_WAIT_S = 60.0
#: How long it gets to stop once its command ended, before it is killed.
STOP_WAIT_S = 5.0
#: Errors that mean the caller's own sandbox (or a read-only folder) refused the step.
BLOCKED_ERRNOS = (errno.EPERM, errno.EACCES, errno.EROFS)


class BlockedError(OSError):
    """The caller's own sandbox blocked what a private service needs: `what` says which, in plain words."""

    def __init__(self, what: str) -> None:
        super().__init__(what)
        self.what = what


def _make_root() -> Path:
    """A fresh private root whose socket path fits (`paths.MAX_SOCKET_PATH`), else (a long TMPDIR: Claude Code's
    sandbox) /tmp; `paths.ensure_dirs` moves a socket that still does not fit. BlockedError when none can be made."""
    folders = paths.get_private_root_folders()
    tail = os.path.join(ROOT_PREFIX + "x" * 8, paths.machine_key(), paths.SOCKET_NAME)
    fitting = [folder for folder in folders if len(os.fsencode(os.path.join(folder, tail))) <= paths.MAX_SOCKET_PATH]
    refused: OSError | None = None
    for folder in [*fitting, *(folder for folder in folders if folder not in fitting)]:
        try:
            return Path(tempfile.mkdtemp(prefix=ROOT_PREFIX, dir=folder))
        except OSError as exc:
            refused = refused or exc
    if refused is not None and refused.errno not in BLOCKED_ERRNOS:
        raise refused
    raise BlockedError(f"writing a folder for it in {' or '.join(folders)} ({refused.strerror if refused else '?'})")


class PrivateService:
    """A service only this process reaches, at this process's own state root (`paths.set_root`) while it runs:
    `start` it (BlockedError when the caller's sandbox blocks a step, OSError for anything else; nothing is left
    behind), reach it with `connect`, `stop` it (its folder goes too)."""

    def __init__(self) -> None:
        self.root: Path | None = None
        self.process: subprocess.Popen | None = None
        self._previous_root: str | None = None
        #: The short socket folder `ensure_dirs` made in /tmp for a root too long for a socket path, and its
        #: (device, inode): kept from the start, never read back from a link the command could rewrite.
        self._socket_dir: Path | None = None
        self._socket_dir_id: tuple[int, int] | None = None

    def start(self) -> None:
        """Make its root, check this sandbox lets it serve a socket there, spawn it, wait for its answer."""
        self._previous_root = paths.get_root_override()
        try:
            self._start()
        except BaseException:
            self.stop()
            raise

    def _start(self) -> None:
        python = own_python.get_own_python()  # the machine's, asked before the root is this service's own
        is_ready, is_there = own_python.is_own_python_current(), os.path.exists(python)
        self.root = _make_root()
        paths.set_root(str(self.root))
        with _report_blocked("writing", self.root):
            sock = paths.ensure_dirs()
        if not _is_inside(sock.parent, self.root):
            self._socket_dir, self._socket_dir_id = sock.parent, _get_file_id(sock.parent)
        _check_local_socket(sock.parent)
        with _report_blocked("writing", self.root):
            log_fd = os.open(paths.log_path(), os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0),
                             0o600)
        try:
            if not is_ready:  # none made yet, this sandbox hides it, or this shell has packages that it lacks
                with _report_blocked("writing", self.root):
                    python = own_python.make_own_python(python if is_there else None)  # its children run on it with `-I`
            argv = start.build_module_argv(python, start.MACHINE_MODULE, [], start.get_package_dir())
            # Its own session: a Ctrl-C reaches the command through it (`SignalForwarder`), never the service.
            with _report_blocked("starting", argv[0]):
                self.process = subprocess.Popen(  # noqa: S603 -- this probe's own interpreter and module
                    argv, stdin=subprocess.DEVNULL, stdout=log_fd, stderr=log_fd, cwd=str(paths.service_dir()),
                    env={**start._clean_env(), paths.SERVICE_PARENT_ENV: str(os.getpid())},  # noqa: SLF001
                    close_fds=True, start_new_session=True)
        finally:
            os.close(log_fd)
        self._wait_for_answer()

    def _wait_for_answer(self) -> None:
        asked = time.monotonic()
        while time.monotonic() < asked + START_WAIT_S:
            try:
                self._open(0.5).close()
                return
            except PermissionError as exc:
                if exc.errno in BLOCKED_ERRNOS:
                    raise BlockedError(f"connecting to a local socket ({exc.strerror})") from None
            except OSError:
                pass
            if self.process.poll() is not None:
                raise OSError(f"its own Probe service stopped as it started: {self.read_last_log_line()}")
            time.sleep(start.get_poll_s(asked))
        raise OSError(f"its own Probe service did not answer within {START_WAIT_S:.0f} s")

    def connect(self, _version: str, **_kwargs) -> Connection:
        """A connection to it (`cli_shim._connect`'s stand-in): never another service, never a start."""
        return self._open(2.0)

    def _open(self, timeout: float) -> Connection:
        """A connection to its socket, answered by the service this process started (the kernel's peer pid, on
        Linux; unread or another pid: refused): never by another process of this user that put a socket there."""
        connection = Connection.open(timeout)
        if self.process is not None and hasattr(socket, "SO_PEERCRED"):
            peer = _get_peer_pid(connection.sock)
            if peer != self.process.pid:
                connection.close()
                raise ConnectionRefusedError(f"its socket is served by pid {peer}, not by the service it started")
        return connection

    def read_last_log_line(self) -> str:
        with contextlib.suppress(OSError, IndexError):
            return paths.log_path().read_text(encoding="utf-8", errors="replace").strip().splitlines()[-1]
        return "its log is empty"

    def stop(self) -> None:
        """Stop it (asked on its socket: it ignores a job's SIGTERM, which reaches every process of a Slurm step;
        SIGKILL past STOP_WAIT_S), remove its folders, and use the previous root again."""
        if self.process is not None and self.process.poll() is None:
            with contextlib.suppress(OSError, ServiceError), self._open(2.0) as connection:
                connection.hello(Client.CLI, "private")
                connection.call(Method.STOP)
            try:
                self.process.wait(STOP_WAIT_S)
            except subprocess.TimeoutExpired:
                with contextlib.suppress(OSError):
                    self.process.kill()
                with contextlib.suppress(subprocess.TimeoutExpired):
                    self.process.wait(STOP_WAIT_S)
        if self._socket_dir is not None and _get_file_id(self._socket_dir) == self._socket_dir_id:
            shutil.rmtree(self._socket_dir, ignore_errors=True)  # the folder it made, not one put there since
        if self.root is not None:
            shutil.rmtree(self.root, ignore_errors=True)
        paths.set_root(self._previous_root)


def _check_local_socket(folder: Path) -> None:
    """Can this process serve and reach a unix socket in `folder`? A sandbox that blocks local sockets (Codex
    with no network, Claude Code's on Linux) refuses it at once here, not after a service start."""
    path = folder / f"check-{os.getpid()}.sock"
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
            listener.bind(str(path))
            listener.listen(1)
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(2.0)
                client.connect(str(path))
    except OSError as exc:
        if exc.errno in BLOCKED_ERRNOS:
            raise BlockedError(f"local sockets ({exc.strerror})") from None
        raise
    finally:
        with contextlib.suppress(OSError):
            path.unlink()


@contextlib.contextmanager
def _report_blocked(step: str, target: object):
    """An OSError the caller's sandbox (or a read-only folder) gives `step` becomes a BlockedError naming the file it
    names, else `target`."""
    try:
        yield
    except OSError as exc:
        if exc.errno in BLOCKED_ERRNOS:
            raise BlockedError(f"{step} {exc.filename or target} ({exc.strerror})") from None
        raise


def _is_inside(path: Path, folder: Path) -> bool:
    return os.path.realpath(path).startswith(os.path.realpath(folder) + os.sep)


def _get_file_id(path: Path) -> tuple[int, int] | None:
    """A real folder's (device, inode), never a link's; None for anything else."""
    import stat

    try:
        found = os.lstat(path)
    except OSError:
        return None
    return (found.st_dev, found.st_ino) if stat.S_ISDIR(found.st_mode) else None


def _get_peer_pid(sock: socket.socket) -> int | None:
    """The pid serving `sock`'s other end (Linux SO_PEERCRED); None elsewhere."""
    if not hasattr(socket, "SO_PEERCRED"):
        return None
    try:
        raw = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
    except OSError:
        return None
    pid = struct.unpack("3i", raw)[0]
    return pid if pid > 0 else None
