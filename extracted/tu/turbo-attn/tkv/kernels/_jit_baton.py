# SPDX-License-Identifier: Apache-2.0
"Patch torch's JIT build locks with bounded, self-healing behavior."

from __future__ import annotations

import contextlib
import logging
import os
import threading
import time

from tkv.config import tkv_flags
from tkv.errors import TkvKernelError

logger = logging.getLogger(__name__)

_installed = False

_TORCH_BATON_MODULE = "torch.utils.file_baton"


class TkvJitLockTimeout(TkvKernelError, RuntimeError):
    """A torch cpp-extension build lock was never released."""


class TkvJitLockAbandoned(RuntimeError):
    """A torch cpp-extension build lock's holder died while we waited on it."""


def _timeout_message(lock_path: str, waited: float, timeout: float) -> str:
    return (
        f"TKV JIT build lock never released: waited {waited:.0f}s "
        f"(limit {timeout:.0f}s) on {lock_path!r}.\n"
        f"This is torch's FileBaton: the process that was building this "
        f"extension stamped that file and is expected to delete it. A build "
        f"killed by SIGKILL/OOM/host-reset leaves it behind forever, and the "
        f"lock lives in a cache dir deployments persist across restarts "
        f"(TORCH_EXTENSIONS_DIR="
        f"{os.environ.get('TORCH_EXTENSIONS_DIR') or '~/.cache/torch_extensions'}).\n"
        f"To clear an abandoned lock:  rm -f {lock_path}\n"
        f"  (also remove the containing dir if it holds no built .so — that is "
        f"a half-finished build)\n"
        f"To change the limit:  TKV_JIT_LOCK_TIMEOUT_S=<seconds>  (0 = wait "
        f"forever, torch's original behaviour)."
    )


def _abandoned_message(lock_path: str) -> str:
    return (
        f"TKV JIT build lock was abandoned mid-build: {lock_path!r}.\n"
        f"The process holding it died before it finished compiling, so no "
        f".so was produced and this process cannot take the build over — "
        f"torch only compiles on the acquire branch, never after a wait.\n"
        f"The lock has been removed; re-running the load rebuilds the "
        f"extension."
    )


#: Key of the heartbeat declaration on the lock file's second line. Its
#: presence is what tells a reader which liveness rule the lock was written
#: under, so a lock stamped by a build that predates heartbeats is still
#: judged by the PID/age rule that wrote it.
_HEARTBEAT_KEY = "heartbeat="

#: Missed beats tolerated before a lock counts as silent, and the floor under
#: the resulting grace period. The builder's beat runs on a thread that is
#: free while nvcc runs in a subprocess, so a miss means the holder is gone,
#: not busy; the floor keeps a very short configured interval from turning
#: scheduler jitter into a stolen lock.
_HEARTBEAT_MISS_FACTOR = 4
_HEARTBEAT_MIN_GRACE_S = 30.0

#: Stop events for the locks this process is holding, keyed by lock path. A
#: daemon thread dies with the process, which is the point: a builder killed
#: mid-compile stops beating and its lock goes silent with no cleanup path to
#: run.
_beats: dict[str, threading.Event] = {}
_beats_lock = threading.Lock()


def _stamp(heartbeat: float) -> bytes:
    """The lock file's contents: holder PID, then its heartbeat contract."""
    if heartbeat <= 0:
        return str(os.getpid()).encode("ascii")
    return f"{os.getpid()}\n{_HEARTBEAT_KEY}{heartbeat:g}\n".encode("ascii")


def _start_heartbeat(lock_path: str, heartbeat: float) -> None:
    """Advance ``lock_path``'s mtime every ``heartbeat`` seconds until stopped."""
    if heartbeat <= 0:
        return
    stop = threading.Event()

    def beat() -> None:
        while not stop.wait(heartbeat):
            try:
                os.utime(lock_path, None)
            except OSError:
                return

    with _beats_lock:
        _beats[lock_path] = stop
    threading.Thread(target=beat, name="tkv-jit-lock-heartbeat", daemon=True).start()


def _stop_heartbeat(lock_path: str) -> None:
    with _beats_lock:
        stop = _beats.pop(lock_path, None)
    if stop is not None:
        stop.set()


def _pid_alive(pid: int) -> bool:
    """True if ``pid`` names a live process."""
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _holder_pid(lock_path: str) -> int:
    """The PID stamped in the lock file, or 0 if absent/unreadable."""
    try:
        with open(lock_path, encoding="ascii") as fh:
            return int(fh.readline().strip() or "0")
    except (OSError, ValueError):
        return 0


def _lock_heartbeat(lock_path: str) -> float | None:
    """The heartbeat interval the lock's holder declared, or None if it
    declared none and must be judged by the PID/age rule instead."""
    try:
        with open(lock_path, encoding="ascii") as fh:
            for line in fh:
                line = line.strip()
                if line.startswith(_HEARTBEAT_KEY):
                    value = float(line[len(_HEARTBEAT_KEY) :])
                    return value if value > 0 else None
    except (OSError, ValueError):
        return None
    return None


def _lock_age(lock_path: str) -> float | None:
    """Seconds since the lock was stamped, or None if it is gone."""
    try:
        return time.time() - os.path.getmtime(lock_path)
    except OSError:
        return None


def _lock_generation(lock_path: str) -> tuple[int, int, int] | None:
    """``(st_ino, st_mtime_ns, st_size)`` of the lock, or None if it is gone."""
    try:
        st = os.stat(lock_path)
    except OSError:
        return None
    return (st.st_ino, st.st_mtime_ns, st.st_size)


def _is_abandoned(
    pid: int, age: float | None, stale_s: float, heartbeat: float | None = None
) -> bool:
    "Whether a lock may be considered abandoned."
    if age is None:
        return False
    if heartbeat is not None:
        return age > max(_HEARTBEAT_MISS_FACTOR * heartbeat, _HEARTBEAT_MIN_GRACE_S)
    if pid and not _pid_alive(pid):
        return True
    return stale_s > 0 and age > stale_s


def _break_if_abandoned(lock_path: str, stale_s: float) -> bool:
    """Remove ``lock_path`` if its holder is dead or it is older than
    ``stale_s``. True only if this call removed it."""
    pid = _holder_pid(lock_path)
    heartbeat = _lock_heartbeat(lock_path)
    age = _lock_age(lock_path)
    generation = _lock_generation(lock_path)
    if generation is None or not _is_abandoned(pid, age, stale_s, heartbeat):
        return False
    if _lock_generation(lock_path) != generation:
        return False
    try:
        os.remove(lock_path)
    except OSError:
        return False
    logger.warning(
        "broke an abandoned kernel build lock: %s (holder pid %s, silent for "
        "%.0fs, %s). Rebuilding.",
        lock_path,
        pid or "unstamped",
        age if age is not None else -1.0,
        f"heartbeat {heartbeat:g}s" if heartbeat is not None else f"stale limit {stale_s:.0f}s",
    )
    return True


def install_bounded_jit_baton() -> None:
    """Patch ``FileBaton.try_acquire`` (self-healing) and ``FileBaton.wait``
    (bounded, loud). Idempotent; an embedder's ``try_acquire`` is left in
    place."""
    global _installed
    if _installed:
        return
    try:
        from torch.utils.file_baton import FileBaton
    except Exception:  # noqa: BLE001 — torch absent / layout changed: leave as-is
        _installed = True
        return

    def try_acquire(self) -> bool:
        flags = tkv_flags()
        stale_s = max(0.0, flags.jit_lock_stale_s)
        heartbeat = max(0.0, flags.jit_lock_heartbeat_s)
        while True:
            try:
                self.fd = os.open(self.lock_file_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                if _break_if_abandoned(self.lock_file_path, stale_s):
                    continue
                # Losing the removal race is not grounds to wait. When several
                # processes meet the SAME abandoned lock, exactly one `remove`
                # wins and the rest get an OSError here; returning False sends
                # them into `wait()`, which — if the winner has not re-created
                # the lock yet — sees no lock, returns at once, and imports a
                # `.so` nobody has built. Retry while the lock is gone, so the
                # only False is a lock that really exists and is really held.
                if _lock_generation(self.lock_file_path) is None:
                    continue
                return False
            with contextlib.suppress(OSError):
                os.write(self.fd, _stamp(heartbeat))
            _start_heartbeat(self.lock_file_path, heartbeat)
            return True

    def wait(self) -> None:
        flags = tkv_flags()
        timeout = max(0.0, flags.jit_lock_timeout_s)
        progress = max(0.0, flags.jit_lock_progress_s)
        stale_s = max(0.0, flags.jit_lock_stale_s)
        started = time.monotonic()
        last_log = started
        while os.path.exists(self.lock_file_path):
            if _break_if_abandoned(self.lock_file_path, stale_s):
                raise TkvJitLockAbandoned(_abandoned_message(self.lock_file_path))
            now = time.monotonic()
            waited = now - started
            if timeout > 0 and waited >= timeout:
                raise TkvJitLockTimeout(_timeout_message(self.lock_file_path, waited, timeout))
            if progress > 0 and now - last_log >= progress:
                last_log = now
                logger.warning(
                    "waiting %.0fs for another process's kernel build (lock=%s, limit=%.0fs)",
                    waited,
                    self.lock_file_path,
                    timeout,
                )
            time.sleep(self.wait_seconds)

    released = FileBaton.release

    def release(self) -> None:
        # Before the file goes, so the beat cannot resurrect a lock the next
        # builder has already created at the same path.
        _stop_heartbeat(self.lock_file_path)
        released(self)

    if getattr(FileBaton.try_acquire, "__module__", "") == _TORCH_BATON_MODULE:
        FileBaton.try_acquire = try_acquire
        FileBaton.release = release
    FileBaton.wait = wait
    _installed = True
