"""The hardware collector: one daemon thread per elected node leader.

Fail-open at every layer: a source failure trips a breaker (one warning, family re-delegated
down-tier), an emit failure buffers bounded (drop-oldest), and nothing raises into user code.
"Emit" is the caller's: the SDK's (`integration._emit_for`) queues each batch in the run's journal
under async writes (a failure means the journal is broken) and posts directly under
`PROBE_ASYNC=0` (a failure is the network).
"""

from __future__ import annotations

import atexit
import collections
import errno
import logging
import os
import socket
import stat
import tempfile
import threading
import time
import weakref

from probe.sdk.hardware.grid import HwPoint, WindowAggregator

logger = logging.getLogger(__name__)

_RANK_VARS = ("LOCAL_RANK", "SLURM_LOCALID", "PMI_LOCAL_RANK", "OMPI_COMM_WORLD_LOCAL_RANK")

# Governor admission priority by key family: when slots run out, low-priority ones degrade first (per-process before gpu/system).
_FAMILY_PRIORITY = {"hw/net": 1, "hw/disk": 1, "hw/proc": 2}


def _priority(key: str) -> int:
    prefix = "/".join(key.split("/", 2)[:2])
    return _FAMILY_PRIORITY.get(prefix, 0)


def elect_leader(run_id: str, env=None, lock_dir: str | None = None) -> bool:
    """One collector per node per run. Rank env vars are authoritative (torchrun/SLURM/MPI); else
    first-past-the-file-lock wins. The lock is per (run, host): a crashed leader means no collector
    for the rest of the run, acceptable for a best-effort rail (backfill can fill the gap)."""
    env = os.environ if env is None else env
    for var in _RANK_VARS:
        if var in env:
            return str(env[var]).strip() == "0"
    lock_dir = lock_dir or tempfile.gettempdir()
    path = os.path.join(
        lock_dir, f"probe-hw-{run_id}-{socket.gethostname()}.lock"
    )
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    except OSError:
        return True  # unwritable lock dir: better one collector than none
    with os.fdopen(fd, "w") as f:
        f.write(str(os.getpid()))
    return True


class CollectorLock:
    """This process's hold on its machine's one collector for a run; `release` lets another process take it."""

    def __init__(self, fd: int | None = None, path: str | None = None) -> None:
        self._fd = fd
        #: The file to remove on release; None: not this process's to remove.
        self.path = path
        self._held = threading.Lock()
        if fd is not None or path is not None:
            _HELD_LOCKS.add(self)

    def release(self) -> None:
        with self._held:
            fd, self._fd = self._fd, None
            path, self.path = self.path, None
        if path is not None and (_is_file_at(path, fd) if fd is not None else _is_own_pid_file(path)):
            try:
                os.unlink(path)  # while the flock is held: whoever opened it before sees it is gone, and opens anew
            except OSError:
                pass  # another user's file in a sticky /tmp, or a read-only one
        _HELD_LOCKS.discard(self)
        if fd is None:
            return
        try:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_UN)  # unlocks every copy of the fd too (a forked worker's)
        except (ImportError, OSError):
            pass
        try:
            os.close(fd)
        except OSError:
            pass

    def __del__(self) -> None:
        try:
            self.release()  # dropped unreleased: no fd leaks into later forks
        except Exception:  # noqa: BLE001 — interpreter shutdown may have torn down os/fcntl
            pass

    def _drop_in_child(self) -> None:
        """In a forked child: close its copy of the fd; the parent keeps the lock."""
        fd, self._fd = self._fd, None
        self.path = None
        self._held = threading.Lock()  # the parent's may have been held at fork
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass


#: The locks this process holds, so a fork (DataLoader workers, multiprocessing) leaves none in the child.
_HELD_LOCKS: "weakref.WeakSet[CollectorLock]" = weakref.WeakSet()


#: Lock file paths being opened, not yet registered (a count each: two threads may open one): a fork in that gap
#: closes the child's copy by path. Linux only (/proc); elsewhere that microsecond gap stays open.
_OPENING: collections.Counter[str] = collections.Counter()


def _drop_locks_in_child() -> None:
    for lock in list(_HELD_LOCKS):
        lock._drop_in_child()
    _HELD_LOCKS.clear()
    if _OPENING:
        _close_fds_on(set(_OPENING))
        _OPENING.clear()


def _close_fds_on(paths: set[str]) -> None:
    """Close this process's fds on these files (resolved paths), via /proc."""
    try:
        fds = os.listdir("/proc/self/fd")
    except OSError:
        return
    for fd in fds:
        try:
            if os.readlink(f"/proc/self/fd/{fd}") in paths:
                os.close(int(fd))
        except (OSError, ValueError):
            pass


@atexit.register
def _release_at_exit() -> None:
    """A process that ends before its collector did: the thread dies with it, and so would the lock file's removal."""
    for lock in list(_HELD_LOCKS):
        lock.release()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_drop_locks_in_child)


#: Tries for a lock whose file each time went away with its last holder.
_MAX_LOCK_TRIES = 10


def take_collector_lock(run_id: str, env=None, lock_dir: str | None = None) -> CollectorLock | None:
    """One collector per run per machine, held while it collects. A non-zero local rank never collects; local
    rank 0 and rank-less processes race for an flock on the per-(run, host) file, so a launcher already collecting
    on this host keeps it and many joining ranks start one. The kernel drops the flock when its holder exits: a
    gone leader (a hand-off launcher, a crashed attempt) never leaves the machine dark. None: another process
    collects. No flock (Windows): `elect_leader`, whose file outlives a killed holder. A holder removes its file."""
    env = os.environ if env is None else env
    for var in _RANK_VARS:  # the first one set is the innermost launcher's (torchrun under Slurm), as elect_leader
        if var in env:
            if str(env[var]).strip() != "0":
                return None
            break
    path = os.path.join(lock_dir or tempfile.gettempdir(), f"probe-hw-{run_id}-{socket.gethostname()}.lock")
    try:
        import fcntl  # noqa: F401 -- not on Windows
    except ImportError:
        return CollectorLock(path=path) if elect_leader(run_id, env={}, lock_dir=lock_dir) else None
    for _ in range(_MAX_LOCK_TRIES):
        lock = _lock_file(path)
        if lock is None or lock._fd is None:
            return lock
        if _is_held_by_older_sdk(lock._fd):
            lock.release()
            return None
        if _is_file_at(path, lock._fd):
            lock.path = path
            return lock
        lock.release()  # its last holder removed the file between our open and our lock: it keeps nobody out
    return None


def _lock_file(path: str) -> CollectorLock | None:
    """The lock on the file at ``path``, made when missing; one with no fd: collect without a lock; None: do not
    collect."""
    import fcntl

    pending = os.path.realpath(path)
    _OPENING[pending] += 1  # never a lock held across I/O: a hung mount must not stall the job's forks
    try:
        fd = _open_lock_file(path)
        if fd is None:
            return None  # a lock file this user cannot open: another user's collector holds this machine
        if fd < 0:
            return CollectorLock()  # unwritable lock dir: better one collector than none
        lock = CollectorLock(fd)  # registered: from here a fork drops it in the child
    finally:
        _OPENING[pending] -= 1
        if _OPENING[pending] <= 0:
            del _OPENING[pending]
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.release()
        return None
    except OSError as error:
        lock.release()
        if error.errno == errno.EBADF:
            return None  # another user's file, opened read-only, on an NFS that needs write to lock it
        return CollectorLock()  # no flock on this filesystem (NFS without lockd, Lustre noflock): one, not none
    except BaseException:
        lock.release()
        raise
    return lock


def _is_file_at(path: str, fd: int) -> bool:
    """Does ``path`` still name the file ``fd`` is open on?"""
    try:
        return os.path.samestat(os.stat(path, follow_symlinks=False), os.fstat(fd))
    except OSError:
        return False


def _is_own_pid_file(path: str) -> bool:
    """Did this process's `elect_leader` write it?"""
    try:
        with open(path) as handle:
            return handle.read(32).strip() == str(os.getpid())
    except (OSError, ValueError):
        return False


def _open_lock_file(path: str) -> int | None:
    """The lock file's fd; -1: collect without a lock (unwritable dir); None: something else is in the way (another
    user's file, a planted link or FIFO). Never follows a link, never blocks, never writes. Read-write, as NFS's
    emulated flock needs; read-only when another user's launcher made the file."""
    flags = os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, os.O_RDWR | os.O_CREAT | flags, 0o644)
    except PermissionError:
        try:
            fd = os.open(path, os.O_RDONLY | flags)
        except FileNotFoundError:
            return -1  # an unwritable lock dir with no lock in it
        except OSError:
            return None
    except OSError as error:
        # A link (O_NOFOLLOW), a directory or a socket at the path is in the way; anything else, no lock to take.
        return None if error.errno in (errno.ELOOP, errno.EISDIR, errno.ENXIO) else -1
    try:
        is_file = stat.S_ISREG(os.fstat(fd).st_mode)
    except OSError:
        is_file = False
    if not is_file:
        os.close(fd)
        return None
    return fd


def _is_held_by_older_sdk(fd: int) -> bool:
    """`elect_leader`'s file (an SDK before the flock) holds its leader's pid: a live one still collects. A pid
    that started after the file was written is another process reusing it, not that leader."""
    try:
        text = os.read(fd, 32).decode().strip()
        pid = int(text) if text.isdigit() and len(text) <= 10 else 0
        if pid <= 0 or pid == os.getpid():
            return False
        if _has_started_after(pid, os.fstat(fd).st_mtime):
            return False
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # alive, another user's
    except (OSError, ValueError, OverflowError):
        return False
    return True


def _has_started_after(pid: int, when: float) -> bool:
    """Whether `pid` started after `when` (epoch seconds), from /proc; False when it cannot tell (not Linux)."""
    try:
        with open(f"/proc/{pid}/stat") as handle:
            ticks = int(handle.read().rsplit(")", 1)[1].split()[19])  # field 22: start time since boot
        with open("/proc/stat") as handle:
            boot = next(int(line.split()[1]) for line in handle if line.startswith("btime "))
        return boot + ticks / os.sysconf("SC_CLK_TCK") > when + 1.0
    except (OSError, ValueError, IndexError, StopIteration):
        return False


class HwMonitor:
    def __init__(
        self,
        sources,
        emit,
        *,
        identity: dict | None = None,
        clock=time.time,
        interval: float = 15.0,
        governor_max_series: int = 2500,
        breaker_threshold: int = 5,
        buffer_max_points: int = 10_000,
        on_start=None,
        on_start_wait: float = 0.5,
        on_stop=None,
    ) -> None:
        self._sources = list(sources)
        self._emit = emit
        # One-off job (inventory publication) on its own daemon thread at start(), off the run() path;
        # `finish()` waits at most `on_start_wait` s, so its write is normally queued before the close
        # drains and a slow API never holds it.
        self._on_start = on_start
        self._on_start_wait = on_start_wait
        #: Called once the collector thread ends (its machine's lock goes with it).
        self._on_stop = on_stop
        self._hook_thread: threading.Thread | None = None
        self._identity = dict(identity or {})  # captured ONCE: contextvars never reach this daemon thread.
        self._clock = clock
        self._interval = interval
        self._governor_max = governor_max_series
        self._breaker_threshold = breaker_threshold
        self._buffer_max = buffer_max_points

        self._agg = WindowAggregator()
        self._series_seen: set = set()
        self._fail_counts: dict[int, int] = {}
        self._disabled: set[int] = set()
        self._warned: set[str] = set()
        self._buffer: list[HwPoint] = []
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        #: Set by a finish() that timed out on the collector thread: the tick it
        #: is stuck in must not emit into the run closed without it.
        self._abandoned = False
        #: Set by finish(): the collector's last pass samples once more and
        #: flushes every window, the open one included (`_last_pass`).
        self._final = False

    # -- tier claims --------------------------------------------------------
    def _enabled_sources(self):
        claimed: dict[str, int] = {}
        enabled = []
        for idx, src in enumerate(self._sources):
            if idx in self._disabled:
                continue
            families = getattr(src, "families", frozenset())
            if families and all(f in claimed for f in families):
                continue  # a live higher tier claimed everything this one has
            for family in families:
                claimed.setdefault(family, idx)
            enabled.append((idx, src))
        return enabled

    # -- one tick -----------------------------------------------------------
    def tick(self) -> None:
        now = self._clock()
        self._sample_all(now)
        self._flush(now)

    def _sample_all(self, now: float) -> None:
        for idx, src in self._enabled_sources():
            try:
                samples = src.sample(now)
            except Exception as exc:  # noqa: BLE001 — fail-open by contract
                self._fail_counts[idx] = self._fail_counts.get(idx, 0) + 1
                if self._fail_counts[idx] >= self._breaker_threshold:
                    self._disabled.add(idx)
                    self._warn(
                        f"breaker:{idx}",
                        "hw: source %r disabled after %d consecutive failures "
                        "(last: %s); family re-delegates down-tier",
                        type(src).__name__,
                        self._fail_counts[idx],
                        exc,
                    )
                continue
            self._fail_counts[idx] = 0
            self._admit(samples, now)

    def _flush(self, now: float, *, final: bool = False) -> None:
        if self._abandoned:
            return  # finish() gave up on this collector: its run is closed
        flushed = self._agg.flush_all() if final else self._agg.flush_completed(now)
        pending = self._buffer + flushed
        if not pending:
            return
        try:
            self._emit(pending)
            self._buffer = []
        except Exception:  # noqa: BLE001 — bounded drop-oldest, never raise
            self._buffer = pending[-self._buffer_max :]

    def _admit(self, samples, now: float) -> None:
        # Higher-priority families claim remaining governor slots first.
        for sample in sorted(samples, key=lambda s: _priority(s.key)):
            sid = (sample.key, tuple(sorted(sample.coords.items())))
            if sid not in self._series_seen:
                if len(self._series_seen) >= self._governor_max:
                    self._warn(
                        "governor",
                        "hw: series governor cap (%d) reached — new hardware "
                        "series are being dropped (runaway-mapping guard)",
                        self._governor_max,
                    )
                    continue
                self._series_seen.add(sid)
            coords = {**self._identity, **sample.coords}
            self._agg.add(
                sample.key,
                coords,
                sample.value,
                now,
                agg=sample.agg,
                companions=sample.companions,
            )

    def _warn(self, once_key: str, msg: str, *args) -> None:
        if once_key not in self._warned:
            self._warned.add(once_key)
            logger.warning(msg, *args)

    # -- lifecycle ----------------------------------------------------------
    def start(self) -> None:
        if self._thread is not None:
            return
        self._stop.clear()
        if self._on_start is not None:
            self._hook_thread = threading.Thread(
                target=self._run_start_hook, name="probe-hw-inventory", daemon=True
            )
            self._hook_thread.start()
        self._thread = threading.Thread(
            target=self._loop, name="probe-hw-monitor", daemon=True
        )
        self._thread.start()

    def _run_start_hook(self) -> None:
        try:
            self._on_start()
        except Exception:  # noqa: BLE001 -- a failed hook never touches the run
            logger.debug("hw: start hook failed", exc_info=True)

    def _loop(self) -> None:
        try:
            while not self._stop.wait(self._interval):
                try:
                    self.tick()
                except Exception:  # noqa: BLE001 — the loop must survive anything
                    logger.debug("hw: tick failed", exc_info=True)
            if self._final:
                try:
                    self._last_pass()
                except Exception:  # noqa: BLE001
                    logger.debug("hw: last pass failed", exc_info=True)
        finally:
            if self._on_stop is not None:  # even when the thread dies (a bad interval): the machine's lock goes
                try:
                    self._on_stop()
                except Exception:  # noqa: BLE001
                    logger.debug("hw: stop hook failed", exc_info=True)

    def _last_pass(self) -> None:
        """At run close, on the collector thread: one more sample, then every window, the open one
        included (60 s windows sent only once closed left runs under a minute with no hardware and
        lost every run's last partial minute; environment suite, lane E3). Never on the caller's
        thread: finish() waits within the close's time and abandons it past that, like a stuck tick."""
        if self._abandoned:
            return
        now = self._clock()
        self._sample_all(now)
        self._flush(now, final=True)

    def request_stop(self) -> None:
        """Stop sampling without waiting; safe from any thread, even a GC finalizer on the collector thread."""
        self._stop.set()

    def finish(self, timeout: float | None = None) -> None:
        """Stop the collector and emit its windows, the open one included. Waits at most ``timeout``
        seconds in all (a run's close passes its remaining deadline), never more than 5 s for the thread.

        The collector thread takes the last sample and flushes (`_last_pass`); this thread never
        samples (it used to, and a source hung in a driver call, e.g. NVML on a failing GPU, hung the
        close after the 5 s join: review of #2016, a reinit took 13 s against its 10 s bound). If the
        collector does not stop in time it is still inside a source call, so nothing of its state is
        touched here: unsent windows are dropped with a warning, and the stuck tick emits nothing
        when it returns (the run has closed)."""
        end = None if timeout is None else time.monotonic() + max(0.0, timeout)

        def left(cap: float) -> float:
            return cap if end is None else max(0.0, min(cap, end - time.monotonic()))

        if self._hook_thread is not None:
            self._hook_thread.join(timeout=left(self._on_start_wait))
        if self._thread is None:
            return
        self._final = True
        self._stop.set()
        self._thread.join(timeout=left(5.0))
        if self._thread.is_alive():
            self._abandoned = True
            self._warn(
                "stuck",
                "hw: the collector did not stop within the close's time (a hardware "
                "query is hung); hardware windows not yet sent for this run are dropped",
            )
            return
        try:
            # Whatever the last pass left (its loop had ended via `request_stop`, or it raised).
            self._flush(self._clock(), final=True)
        except Exception:  # noqa: BLE001
            pass
