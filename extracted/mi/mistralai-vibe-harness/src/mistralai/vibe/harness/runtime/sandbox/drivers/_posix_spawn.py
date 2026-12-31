from __future__ import annotations

import asyncio
import concurrent.futures
import errno
import logging
import os
import queue
import select
import shutil
import signal
import sys
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

from ....sandbox_helpers import process_tree

logger = logging.getLogger(__name__)

_STDERR_FD = 2
_CHDIR_PRELUDE = 'cd -- "$0" || exit 126; exec "$@"'
POSIX_RESTORE_SIGNAL_NAMES: tuple[str, ...] = ("SIGPIPE", "SIGXFSZ")

type ExecutorConcern = Literal["spawn", "reap", "captured"]


@dataclass(frozen=True)
class PosixSpawnExecutorLimits:
    spawn_worker_cap: int = 16
    reap_worker_cap: int = 16
    captured_worker_cap: int = 8
    reap_overflow_worker_cap: int = 4
    queue_cap_multiplier: int = 4
    reap_hard_cap_s: float = 300.0
    teardown_discovery_timeout_s: float = 15.0
    teardown_worker_cap: int = 4


DEFAULT_POSIX_SPAWN_EXECUTOR_LIMITS = PosixSpawnExecutorLimits()

_limits_lock = threading.Lock()
_limits: PosixSpawnExecutorLimits = DEFAULT_POSIX_SPAWN_EXECUTOR_LIMITS


def executor_limits() -> PosixSpawnExecutorLimits:
    with _limits_lock:
        return _limits


def configure_executor_limits(limits: PosixSpawnExecutorLimits) -> None:
    global _limits
    with _limits_lock:
        _limits = limits
    reset_executors()


def _executor_cap(concern: ExecutorConcern, limits: PosixSpawnExecutorLimits) -> int:
    if concern == "spawn":
        return limits.spawn_worker_cap
    if concern == "reap":
        return limits.reap_worker_cap
    return limits.captured_worker_cap


class PosixSpawnBackpressureError(RuntimeError):
    def __init__(self, concern: ExecutorConcern, queued: int, max_queue: int) -> None:
        self.concern = concern
        self.queued = queued
        self.max_queue = max_queue
        super().__init__(
            f"local_host {concern} executor queue is full (queued={queued}, max_queue={max_queue})"
        )


@dataclass(frozen=True, slots=True)
class ExecutorQueueSnapshot:
    concern: ExecutorConcern
    max_workers: int
    active: int
    queued: int
    peak_queued: int
    max_queue: int = 0
    rejected: int = 0


_refused_lock = threading.Lock()
_posix_spawn_refused = False
_posix_spawn_setsid_unavailable = False

_stuck_reap_lock = threading.Lock()
_stuck_reap_count = 0


def stuck_reap_count() -> int:
    with _stuck_reap_lock:
        return _stuck_reap_count


def reset_stuck_reap_count() -> None:
    global _stuck_reap_count
    with _stuck_reap_lock:
        _stuck_reap_count = 0


class HostProcess(Protocol):
    @property
    def pid(self) -> int: ...
    @property
    def returncode(self) -> int | None: ...
    @property
    def stdout(self) -> asyncio.StreamReader | None: ...
    @property
    def stderr(self) -> asyncio.StreamReader | None: ...
    async def wait(self) -> int: ...
    def kill(self) -> None: ...


class _Poller(Protocol):
    def register(self, fd: int, eventmask: int = ..., /) -> None: ...
    def unregister(self, fd: int, /) -> None: ...
    def poll(self, timeout: float | None = ..., /) -> list[tuple[int, int]]: ...


def posix_spawn_refused() -> bool:
    return _posix_spawn_refused


def mark_posix_spawn_refused(reason: BaseException | str) -> None:
    global _posix_spawn_refused
    should_log = False
    with _refused_lock:
        if not _posix_spawn_refused:
            _posix_spawn_refused = True
            should_log = True
    if should_log:
        logger.warning(
            "os.posix_spawn refused (%s); falling back to fork-based "
            "subprocess spawning for this process",
            reason,
        )


def reset_posix_spawn_refused() -> None:
    global _posix_spawn_refused, _posix_spawn_setsid_unavailable
    with _refused_lock:
        _posix_spawn_refused = False
        _posix_spawn_setsid_unavailable = False


def posix_spawn_usable() -> bool:
    return (
        sys.platform != "win32"
        and not _posix_spawn_refused
        and hasattr(os, "posix_spawn")
        and os.access("/bin/sh", os.X_OK)
    )


def posix_restore_signals() -> list[int]:
    return [
        int(sig)
        for name in POSIX_RESTORE_SIGNAL_NAMES
        if (sig := getattr(signal, name, None)) is not None
    ]


def _default_worker_count(cap: int) -> int:
    cpus = os.cpu_count() or 4
    return max(1, min(cap, cpus * 2))


class _DaemonThreadPoolExecutor:
    def __init__(
        self,
        max_workers: int,
        thread_name_prefix: str,
        *,
        on_dequeue: Callable[[], None] | None = None,
    ) -> None:
        if max_workers < 1:
            raise ValueError("max_workers must be positive")
        self._queue: queue.SimpleQueue[
            tuple[
                concurrent.futures.Future[object],
                Callable[..., object],
                tuple[object, ...],
            ]
            | None
        ] = queue.SimpleQueue()
        self._on_dequeue = on_dequeue
        self._shutdown_lock = threading.Lock()
        self._is_shutdown = False
        self._threads: list[threading.Thread] = []
        for index in range(max_workers):
            thread = threading.Thread(
                target=self._worker, name=f"{thread_name_prefix}_{index}", daemon=True
            )
            thread.start()
            self._threads.append(thread)

    def _worker(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                return
            future, fn, args = item
            del item
            if self._on_dequeue is not None:
                self._on_dequeue()
            if not future.set_running_or_notify_cancel():
                del future, fn, args
                continue
            try:
                result = fn(*args)
            except BaseException as exc:
                future.set_exception(exc)
                del future, fn, args
            else:
                future.set_result(result)
                del future, fn, args, result

    def submit[T](self, fn: Callable[..., T], *args: object) -> concurrent.futures.Future[T]:
        with self._shutdown_lock:
            if self._is_shutdown:
                raise RuntimeError("cannot schedule new futures after shutdown")
            future: concurrent.futures.Future[T] = concurrent.futures.Future()
            self._queue.put((future, fn, args))  # type: ignore[arg-type]
        return future

    def shutdown(self, *, wait: bool = False) -> None:
        with self._shutdown_lock:
            if self._is_shutdown:
                return
            self._is_shutdown = True
        for _ in self._threads:
            self._queue.put(None)
        if wait:
            for thread in self._threads:
                thread.join()


def _default_queue_cap(
    max_workers: int,
    *,
    multiplier: int = DEFAULT_POSIX_SPAWN_EXECUTOR_LIMITS.queue_cap_multiplier,
) -> int:
    return max_workers * multiplier


class _TrackedExecutor:
    def __init__(
        self, concern: ExecutorConcern, max_workers: int, *, max_queue: int | None = None
    ) -> None:
        if max_workers < 1:
            raise ValueError("max_workers must be positive")
        self.concern: ExecutorConcern = concern
        self.max_workers = max_workers
        self.max_queue = max_queue if max_queue is not None else _default_queue_cap(max_workers)
        self._lock = threading.Lock()
        self._pending = 0
        self._active = 0
        self._peak_queued = 0
        self._rejected = 0
        self._pool = _DaemonThreadPoolExecutor(
            max_workers, f"vibe-host-{concern}", on_dequeue=self._on_dequeue
        )

    def _on_dequeue(self) -> None:
        with self._lock:
            self._pending = max(0, self._pending - 1)

    def submit[T](self, fn: Callable[..., T], *args: object) -> concurrent.futures.Future[T]:
        with self._lock:
            if self._pending >= self.max_queue:
                self._rejected += 1
                raise_error: PosixSpawnBackpressureError | None = PosixSpawnBackpressureError(
                    self.concern, self._pending, self.max_queue
                )
            else:
                raise_error = None
                self._pending += 1
                self._peak_queued = max(self._peak_queued, self._pending)
        if raise_error is not None:
            logger.warning(
                "local_host %s executor shed load: queue depth %d >= cap %d",
                self.concern,
                raise_error.queued,
                raise_error.max_queue,
            )
            raise raise_error

        def _wrapped() -> T:
            with self._lock:
                self._active += 1
            try:
                return fn(*args)
            finally:
                with self._lock:
                    self._active -= 1

        try:
            return self._pool.submit(_wrapped)
        except BaseException:
            with self._lock:
                self._pending = max(0, self._pending - 1)
            raise

    def snapshot(self) -> ExecutorQueueSnapshot:
        with self._lock:
            return ExecutorQueueSnapshot(
                concern=self.concern,
                max_workers=self.max_workers,
                active=self._active,
                queued=self._pending,
                peak_queued=self._peak_queued,
                max_queue=self.max_queue,
                rejected=self._rejected,
            )

    def shutdown(self, *, wait: bool = False) -> None:
        self._pool.shutdown(wait=wait)


_executor_lock = threading.Lock()
_executors: dict[ExecutorConcern, _TrackedExecutor] = {}
_reap_overflow_lock = threading.Lock()
_reap_overflow: _DaemonThreadPoolExecutor | None = None
_teardown_lock = threading.Lock()
_teardown: _DaemonThreadPoolExecutor | None = None


def _get_executor(concern: ExecutorConcern) -> _TrackedExecutor:
    with _executor_lock:
        executor = _executors.get(concern)
        if executor is None:
            limits = executor_limits()
            workers = _default_worker_count(_executor_cap(concern, limits))
            executor = _TrackedExecutor(
                concern,
                workers,
                max_queue=_default_queue_cap(workers, multiplier=limits.queue_cap_multiplier),
            )
            _executors[concern] = executor
        return executor


def _submit[T](
    concern: ExecutorConcern, fn: Callable[..., T], *args: object
) -> concurrent.futures.Future[T]:
    executor = _get_executor(concern)
    try:
        return executor.submit(fn, *args)
    except RuntimeError as error:
        if isinstance(error, PosixSpawnBackpressureError):
            raise
        return _get_executor(concern).submit(fn, *args)


def _get_reap_overflow() -> _DaemonThreadPoolExecutor:
    global _reap_overflow
    with _reap_overflow_lock:
        if _reap_overflow is None:
            _reap_overflow = _DaemonThreadPoolExecutor(
                _default_worker_count(executor_limits().reap_overflow_worker_cap),
                "vibe-host-reap-overflow",
            )
        return _reap_overflow


def _get_teardown_executor() -> _DaemonThreadPoolExecutor:
    global _teardown
    with _teardown_lock:
        if _teardown is None:
            _teardown = _DaemonThreadPoolExecutor(
                _default_worker_count(executor_limits().teardown_worker_cap), "vibe-host-teardown"
            )
        return _teardown


def executor_snapshots() -> dict[ExecutorConcern, ExecutorQueueSnapshot]:
    concerns: tuple[ExecutorConcern, ...] = ("spawn", "reap", "captured")
    with _executor_lock:
        created = dict(_executors)
    limits = executor_limits()
    snapshots: dict[ExecutorConcern, ExecutorQueueSnapshot] = {}
    for concern in concerns:
        executor = created.get(concern)
        if executor is not None:
            snapshots[concern] = executor.snapshot()
            continue
        workers = _default_worker_count(_executor_cap(concern, limits))
        snapshots[concern] = ExecutorQueueSnapshot(
            concern=concern,
            max_workers=workers,
            active=0,
            queued=0,
            peak_queued=0,
            max_queue=_default_queue_cap(workers, multiplier=limits.queue_cap_multiplier),
            rejected=0,
        )
    return snapshots


def submit_reap_overflow[T](fn: Callable[..., T], *args: object) -> concurrent.futures.Future[T]:
    executor = _get_reap_overflow()
    try:
        return executor.submit(fn, *args)
    except RuntimeError:
        return _get_reap_overflow().submit(fn, *args)


def submit_teardown[T](fn: Callable[..., T], *args: object) -> concurrent.futures.Future[T]:
    executor = _get_teardown_executor()
    try:
        return executor.submit(fn, *args)
    except RuntimeError:
        return _get_teardown_executor().submit(fn, *args)


def reset_executors() -> None:
    global _executors, _reap_overflow, _teardown
    with _executor_lock:
        previous = _executors
        _executors = {}
    for executor in previous.values():
        executor.shutdown(wait=False)
    with _reap_overflow_lock:
        previous_overflow = _reap_overflow
        _reap_overflow = None
    if previous_overflow is not None:
        previous_overflow.shutdown(wait=False)
    with _teardown_lock:
        previous_teardown = _teardown
        _teardown = None
    if previous_teardown is not None:
        previous_teardown.shutdown(wait=False)


async def run_in_executor[T](concern: ExecutorConcern, fn: Callable[..., T], *args: object) -> T:
    loop = asyncio.get_running_loop()
    cf_future = _submit(concern, fn, *args)
    return await asyncio.wrap_future(cf_future, loop=loop)


async def run_cancellable_in_executor[T](
    concern: ExecutorConcern,
    fn: Callable[..., T],
    *args: object,
    on_late_result: Callable[[T], None] | None = None,
) -> T:
    loop = asyncio.get_running_loop()
    cf_future = _submit(concern, fn, *args)
    aio_future = asyncio.wrap_future(cf_future, loop=loop)
    try:
        return await asyncio.shield(aio_future)
    except BaseException:
        if not cf_future.cancel() and on_late_result is not None:

            def _handle_late(done: concurrent.futures.Future[T]) -> None:
                if done.cancelled():
                    return
                try:
                    value = done.result()
                except BaseException:
                    return
                on_late_result(value)

            cf_future.add_done_callback(_handle_late)
        raise


def _resolve_spawn_folder(cwd: str) -> str:
    if ".." in Path(cwd).parts:
        return os.path.realpath(cwd)
    if os.path.isabs(cwd):
        return os.path.normpath(cwd)
    return os.path.abspath(cwd)


def _resolve_executable(name: str, folder: str, env: Mapping[str, str]) -> str:
    folder_path = Path(folder)
    if not folder_path.exists():
        raise FileNotFoundError(errno.ENOENT, "No such file or directory", folder)
    if not folder_path.is_dir():
        raise NotADirectoryError(errno.ENOTDIR, "Not a directory", folder)
    if not os.access(folder, os.X_OK):
        raise PermissionError(errno.EACCES, "Permission denied", folder)
    if os.sep in name:
        candidate = folder_path / name
        if os.access(candidate, os.X_OK) and not candidate.is_dir():
            return str(candidate)
    else:
        found = shutil.which(name, path=os.pathsep.join(os.get_exec_path(env)))
        if found is not None:
            return found
    raise FileNotFoundError(errno.ENOENT, "No such file or directory", name)


def _inheritable_descriptors() -> list[int]:
    listing = "/proc/self/fd" if Path("/proc/self/fd").is_dir() else "/dev/fd"
    descriptors: list[int] = []
    for entry in os.listdir(listing):
        if not entry.isdigit():
            continue
        descriptor = int(entry)
        if descriptor <= _STDERR_FD:
            continue
        with suppress(OSError):
            if os.get_inheritable(descriptor):
                descriptors.append(descriptor)
    return descriptors


def _dup_fd_above_stdio(descriptor: int) -> int:
    if sys.platform == "win32" or descriptor > _STDERR_FD:
        return descriptor
    import fcntl

    try:
        moved = fcntl.fcntl(descriptor, fcntl.F_DUPFD_CLOEXEC, _STDERR_FD + 1)
    except BaseException:
        os.close(descriptor)
        raise
    os.close(descriptor)
    return moved


def _pipe_above_stdio() -> tuple[int, int]:
    read_fd, write_fd = os.pipe()
    try:
        read_fd = _dup_fd_above_stdio(read_fd)
    except BaseException:
        os.close(write_fd)
        raise
    try:
        write_fd = _dup_fd_above_stdio(write_fd)
    except BaseException:
        os.close(read_fd)
        raise
    return read_fd, write_fd


def _closed_input_fd() -> int:
    reader, writer = _pipe_above_stdio()
    os.close(writer)
    return reader


def _waitpid_exitcode(pid: int, *, hard_cap_s: float | None = None) -> int:
    if sys.platform == "win32":
        return 0
    deadline = None if hard_cap_s is None else time.monotonic() + hard_cap_s
    poll_interval = 0.01
    while True:
        try:
            waited_pid, status = os.waitpid(pid, os.WNOHANG)
        except InterruptedError:
            continue
        except ChildProcessError:
            return 255
        if waited_pid == pid:
            return os.waitstatus_to_exitcode(status)
        if deadline is not None and time.monotonic() >= deadline:
            with _stuck_reap_lock:
                global _stuck_reap_count
                _stuck_reap_count += 1
            logger.error(
                "local_host reap of pid %d gave up waiting after %.1fs; the"
                " child may be stuck in uninterruptible sleep",
                pid,
                hard_cap_s,
            )
            return 255
        sleep_for = (
            poll_interval
            if deadline is None
            else min(poll_interval, max(0.0, deadline - time.monotonic()))
        )
        time.sleep(sleep_for)
        poll_interval = min(poll_interval * 2, 1.0)


def _kill_group_and_reap(pid: int) -> None:
    if sys.platform == "win32":
        return
    with suppress(ProcessLookupError, PermissionError, OSError):
        os.killpg(pid, signal.SIGKILL)
    _waitpid_exitcode(pid, hard_cap_s=executor_limits().reap_hard_cap_s)


def _cleanup_abandoned_spawn_result(spawned: tuple[int, int, int]) -> None:
    pid, out_fd, err_fd = spawned
    with suppress(OSError):
        os.close(out_fd)
    with suppress(OSError):
        os.close(err_fd)
    try:
        _submit("reap", _kill_group_and_reap, pid)
    except PosixSpawnBackpressureError:
        submit_reap_overflow(_kill_group_and_reap, pid)


def _invoke_posix_spawn(
    executable: str,
    argv: list[str],
    env: dict[str, str],
    file_actions: list[tuple[int, ...]],
    *,
    setsid: bool,
) -> int:
    global _posix_spawn_setsid_unavailable
    restore = posix_restore_signals()
    if setsid and not _posix_spawn_setsid_unavailable:
        try:
            return os.posix_spawn(
                executable,
                argv,
                env,
                file_actions=file_actions,
                setsid=True,
                setsigdef=restore,
                setsigmask=(),
            )
        except NotImplementedError as error:
            if "setsid" in str(error).lower():
                with _refused_lock:
                    _posix_spawn_setsid_unavailable = True
            else:
                mark_posix_spawn_refused(error)
                raise
    try:
        if setsid:
            return os.posix_spawn(
                executable,
                argv,
                env,
                file_actions=file_actions,
                setpgroup=0,
                setsigdef=restore,
                setsigmask=(),
            )
        return os.posix_spawn(
            executable,
            argv,
            env,
            file_actions=file_actions,
            setsigdef=restore,
            setsigmask=(),
        )
    except NotImplementedError as error:
        mark_posix_spawn_refused(error)
        raise


def _spawn_posix_direct(
    executable: str,
    argv: Sequence[str],
    env: Mapping[str, str],
    streams: Sequence[tuple[int, int]],
    *,
    setsid: bool = True,
) -> int:
    if sys.platform == "win32":
        raise NotImplementedError("posix_spawn is unavailable on Windows")
    for attempt in range(2):
        close_after = sorted(
            {
                *{source for source, _ in streams if source > _STDERR_FD},
                *_inheritable_descriptors(),
            }
        )
        file_actions: list[tuple[int, ...]] = [
            *((os.POSIX_SPAWN_DUP2, source, target) for source, target in streams),
            *((os.POSIX_SPAWN_CLOSE, descriptor) for descriptor in close_after),
        ]
        try:
            return _invoke_posix_spawn(
                executable,
                list(argv),
                dict(env),
                file_actions,
                setsid=setsid,
            )
        except OSError as error:
            if error.errno != errno.EBADF or attempt:
                raise
    raise AssertionError("unreachable")


def _reap_host_process(
    pid: int, loop: asyncio.AbstractEventLoop, exited: asyncio.Future[int]
) -> None:
    try:
        _, status = os.waitpid(pid, 0)
        code = os.waitstatus_to_exitcode(status)
    except ChildProcessError:
        code = 255
    with suppress(RuntimeError):
        loop.call_soon_threadsafe(lambda: exited.done() or exited.set_result(code))


async def _connect_pipe_reader(
    loop: asyncio.AbstractEventLoop, descriptor: int
) -> tuple[asyncio.BaseTransport, asyncio.StreamReader]:
    try:
        reader = asyncio.StreamReader(loop=loop)
        pipe = os.fdopen(descriptor, "rb", buffering=0)
    except BaseException:
        os.close(descriptor)
        raise
    try:
        transport, _ = await loop.connect_read_pipe(
            lambda: asyncio.StreamReaderProtocol(reader, loop=loop), pipe
        )
    except BaseException:
        pipe.close()
        raise
    return transport, reader


class _SpawnAbortedError(Exception):
    pass


class SpawnedHostProcess:
    def __init__(
        self,
        pid: int,
        stdout: asyncio.StreamReader,
        stderr: asyncio.StreamReader,
        exited: asyncio.Future[int],
    ) -> None:
        self.pid = pid
        self.stdout = stdout
        self.stderr = stderr
        self._exited = exited

    @classmethod
    async def start(
        cls,
        argv: Sequence[str],
        *,
        cwd: str,
        env: Mapping[str, str] | None,
    ) -> SpawnedHostProcess:
        loop = asyncio.get_running_loop()
        cancelled = threading.Event()
        state_lock = threading.Lock()
        spawn_env: Mapping[str, str] = os.environ if env is None else env

        def _do_spawn() -> tuple[int, int, int]:
            if cancelled.is_set():
                raise _SpawnAbortedError
            folder = _resolve_spawn_folder(cwd)
            executable = _resolve_executable(argv[0], folder, spawn_env)
            if cancelled.is_set():
                raise _SpawnAbortedError
            stdin_fd = _closed_input_fd()
            try:
                stdout_read, stdout_write = _pipe_above_stdio()
            except BaseException:
                os.close(stdin_fd)
                raise
            try:
                stderr_read, stderr_write = _pipe_above_stdio()
            except BaseException:
                os.close(stdin_fd)
                os.close(stdout_read)
                os.close(stdout_write)
                raise
            try:
                if cancelled.is_set():
                    raise _SpawnAbortedError
                pid = _spawn_posix_direct(
                    "/bin/sh",
                    ["/bin/sh", "-c", _CHDIR_PRELUDE, folder, executable, *argv[1:]],
                    spawn_env,
                    [(stdin_fd, 0), (stdout_write, 1), (stderr_write, 2)],
                    setsid=True,
                )
            except BaseException:
                os.close(stdout_read)
                os.close(stderr_read)
                raise
            finally:
                os.close(stdin_fd)
                os.close(stdout_write)
                os.close(stderr_write)
            with state_lock:
                if cancelled.is_set():
                    os.close(stdout_read)
                    os.close(stderr_read)
                    _kill_group_and_reap(pid)
                    raise _SpawnAbortedError
            return pid, stdout_read, stderr_read

        try:
            pid, stdout_read, stderr_read = await run_cancellable_in_executor(
                "spawn",
                _do_spawn,
                on_late_result=_cleanup_abandoned_spawn_result,
            )
        except BaseException:
            with state_lock:
                cancelled.set()
            raise
        exited: asyncio.Future[int] = loop.create_future()
        transports: list[asyncio.BaseTransport] = []
        readers: list[asyncio.StreamReader] = []
        remaining_fds = [stdout_read, stderr_read]
        reaper_started = False
        try:
            threading.Thread(
                target=_reap_host_process,
                args=(pid, loop, exited),
                name=f"reap-{pid}",
                daemon=True,
            ).start()
            reaper_started = True
            while remaining_fds:
                descriptor = remaining_fds.pop(0)
                transport, reader = await _connect_pipe_reader(loop, descriptor)
                transports.append(transport)
                readers.append(reader)
        except BaseException:
            for transport in transports:
                transport.close()
            for descriptor in remaining_fds:
                with suppress(OSError):
                    os.close(descriptor)
            if sys.platform != "win32":
                with suppress(ProcessLookupError, PermissionError):
                    os.killpg(pid, signal.SIGKILL)
            if not reaper_started:
                try:
                    cf_future = _submit("reap", _kill_group_and_reap, pid)
                except PosixSpawnBackpressureError:
                    cf_future = submit_reap_overflow(_kill_group_and_reap, pid)
                await asyncio.shield(asyncio.wrap_future(cf_future, loop=loop))
            raise
        return cls(pid, readers[0], readers[1], exited)

    @property
    def returncode(self) -> int | None:
        return self._exited.result() if self._exited.done() else None

    async def wait(self) -> int:
        return await asyncio.shield(self._exited)

    def kill(self) -> None:
        if self.returncode is None and sys.platform != "win32":
            with suppress(ProcessLookupError):
                os.kill(self.pid, signal.SIGKILL)


async def spawn_host_command(
    argv: Sequence[str], *, cwd: str, env: dict[str, str] | None
) -> HostProcess:
    if posix_spawn_usable():
        try:
            return await SpawnedHostProcess.start(argv, cwd=cwd, env=env)
        except NotImplementedError:
            pass
    return await asyncio.create_subprocess_exec(
        *argv,
        cwd=cwd,
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        start_new_session=True,
        creationflags=process_tree.windows_creation_flags() if os.name == "nt" else 0,
    )


def _child_exited_unreaped(pid: int) -> bool | None:
    if sys.platform == "win32" or (sys.platform == "darwin" and sys.version_info < (3, 13)):
        return None
    if (
        hasattr(os, "waitid")
        and hasattr(os, "P_PID")
        and hasattr(os, "WEXITED")
        and hasattr(os, "WNOHANG")
        and hasattr(os, "WNOWAIT")
    ):
        try:
            info = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        except ChildProcessError:
            return True
        except OSError:
            return None
        return info is not None and info.si_pid == pid
    return None


def _poll_waitpid_exitcode(pid: int) -> int | None:
    if sys.platform == "win32":
        return None
    try:
        waited_pid, status = os.waitpid(pid, os.WNOHANG)
    except ChildProcessError:
        return 255
    if waited_pid == pid:
        return os.waitstatus_to_exitcode(status)
    return None


def _make_poller() -> tuple[_Poller, int]:
    if sys.platform == "win32" or not hasattr(select, "poll"):
        raise NotImplementedError("select.poll is unavailable on this platform")
    poll_mask = select.POLLIN | select.POLLHUP | select.POLLERR
    return select.poll(), poll_mask


def run_posix_captured(
    argv: Sequence[str], *, env: Mapping[str, str], timeout: float
) -> tuple[int, bytes] | None:
    if sys.platform == "win32":
        raise NotImplementedError("posix_spawn is unavailable on Windows")
    executable = argv[0]
    if os.sep not in executable:
        found = shutil.which(executable, path=os.pathsep.join(os.get_exec_path(env)))
        if found is None:
            raise FileNotFoundError(errno.ENOENT, "No such file or directory", executable)
        executable = found
    stdin_fd = _closed_input_fd()
    try:
        stdout_read, stdout_write = _pipe_above_stdio()
    except BaseException:
        os.close(stdin_fd)
        raise
    try:
        stderr_read, stderr_write = _pipe_above_stdio()
    except BaseException:
        os.close(stdin_fd)
        os.close(stdout_read)
        os.close(stdout_write)
        raise
    try:
        pid = _spawn_posix_direct(
            executable,
            argv,
            env,
            [(stdin_fd, 0), (stdout_write, 1), (stderr_write, 2)],
            setsid=True,
        )
    except BaseException:
        os.close(stdout_read)
        os.close(stderr_read)
        raise
    finally:
        os.close(stdin_fd)
        os.close(stdout_write)
        os.close(stderr_write)
    reaped_code: int | None = None
    completed = False
    chunks: list[bytes] = []
    exited = False
    open_fds: set[int] = set()
    deadline = time.monotonic() + timeout
    try:
        poller, poll_mask = _make_poller()
        open_fds = {stdout_read, stderr_read}
        poller.register(stdout_read, poll_mask)
        poller.register(stderr_read, poll_mask)
        while (remaining := deadline - time.monotonic()) > 0:
            if not exited and reaped_code is None:
                probed = _child_exited_unreaped(pid)
                if probed is True:
                    exited = True
                elif probed is None and (
                    not open_fds or not (sys.platform == "darwin" and sys.version_info < (3, 13))
                ):
                    reaped_code = _poll_waitpid_exitcode(pid)
            child_done = exited or reaped_code is not None
            if not open_fds:
                if child_done:
                    completed = True
                    break
                time.sleep(min(remaining, 0.01))
                continue
            timeout_ms = 0 if child_done else max(1, int(min(remaining, 0.1) * 1000))
            try:
                events = poller.poll(timeout_ms)
            except InterruptedError:
                continue
            if not events:
                if child_done:
                    completed = True
                    break
                continue
            for descriptor, _event_mask in events:
                try:
                    chunk = os.read(descriptor, 65_536)
                except InterruptedError:
                    continue
                except OSError:
                    chunk = b""
                if not chunk:
                    open_fds.discard(descriptor)
                    poller.unregister(descriptor)
                elif descriptor == stdout_read:
                    chunks.append(chunk)
    finally:
        os.close(stdout_read)
        os.close(stderr_read)
        if reaped_code is None or open_fds:
            with suppress(ProcessLookupError, PermissionError, OSError):
                os.killpg(pid, signal.SIGKILL)
        if reaped_code is None:
            reaped_code = _waitpid_exitcode(pid, hard_cap_s=executor_limits().reap_hard_cap_s)
    if not completed or reaped_code is None:
        return None
    return reaped_code, b"".join(chunks)
