"""Is an experiment running on this box now? Keeps auto-update off a live run; FAILS CLOSED (doubt = maybe live).

Per-run entries: an flock (SDK, `probe exec`) or a lease (bare `run start`/`run end`). Why: DESIGN.md (run_lock.py).
"""

from __future__ import annotations

import glob
import json
import os
import threading
import time
from pathlib import Path

from probe.foundation.version_policy import version_policy
from probe.generated.units import SECONDS_PER_HOUR, SECONDS_PER_MINUTE

RUNS_DIRNAME = "runs"
FLOCK_SUFFIX = ".flock"
LEASE_SUFFIX = ".lease"

#: A lease key: revived from expired with no answer from Probe, so its ``write_epoch`` pin may be stale
#: (`renew_lease_if_stale`). Cleared by any touch an answer backs.
UNCONFIRMED_KEY = "unconfirmed"

#: Seconds a bare-bracket lease lives unrenewed: ordinary logging renews it (free, on writes the
#: run makes); a run killed between `start` and `end` frees the box within the hour.
LEASE_SECONDS = 1800

#: "1" asserts no run is live, whatever the state: for tests, and a user clearing a stuck lease.
OVERRIDE_ENV = "PROBE_ASSUME_NO_RUNS"

#: On shared storage a holder touches its entry this often, since another host may not see its flock (F13).
TOUCH_SECONDS = 15 * SECONDS_PER_MINUTE
#: Another host's entry untouched this long is a dead run's leftover, where its flock cannot be seen from here.
FOREIGN_STALE_SECONDS = 2 * SECONDS_PER_HOUR

#: Above this many entries, report live without scanning: a big sweep is tens, so more means
#: cleanup failed, and the every-command path must not pay for it.
MAX_SCAN_ENTRIES = 512


def runs_dir() -> Path:
    return version_policy.state_dir() / RUNS_DIRNAME


def _to_safe_name(run_id: str) -> str:
    """A filesystem-safe stem for a run ref (ids or slugs, may carry `/`). Two refs sharing
    a name share an entry, which errs the safe way."""
    return "".join(char if char.isalnum() or char in "-_." else "_" for char in run_id) or "run"


def _fcntl():
    """The flock provider: `probe.foundation.os_backend.os_backend` (fcntl's flock on POSIX, msvcrt's byte
    lock on Windows), or None on a platform with neither. Reported, never swallowed (unlike
    the outbox's `_kick_drainer`): swallowing would break fail-closed exactly there."""
    try:
        from ..os_backend import os_backend as oscompat

        return oscompat
    except ImportError:
        return None


# flock tier: SDK and `probe exec`.


class RunLock:
    """An flock held while this object is open. Keep a reference for the run's lifetime;
    dropping it, closing it or dying releases the lock (dying being the point)."""

    def __init__(self, run_id: str) -> None:
        self.run_id = run_id
        self.path = runs_dir() / f"{_to_safe_name(run_id)}{FLOCK_SUFFIX}"
        self._handle = None
        self._is_host_local = False
        self._stop_touching = None
        self._swap = threading.RLock()
        self._pid = os.getpid()

    def acquire(self) -> bool:
        """Take the lock. False when it cannot be taken, never fatal: a failed run is worse
        than an unprotected one, so callers proceed."""
        module = _fcntl()
        if module is None:
            return False
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            return False
        mount = _get_mount(self.path.parent)
        self._is_host_local = mount is not None and mount.has_host_local_locks()
        if self._is_host_local:  # every host takes the same run's lock: one entry each, or one's release drops all
            self.path = runs_dir() / f"{_to_safe_name(self.run_id)}@{_to_safe_name(_get_host())}{FLOCK_SUFFIX}"
        handle = self._open_entry(module)
        if handle is None:
            return False
        self._handle = handle
        self._pid = os.getpid()
        try:
            if _get_network_fstype(self.path.parent):
                self._start_touching()
        except Exception:  # noqa: BLE001 -- no thread to spare: the lock still holds on this host
            pass
        return True

    def _open_entry(self, module):
        """Open, flock and fill the entry: its handle, or None when the lock cannot be taken."""
        try:
            handle = open(self.path, "a+")  # noqa: SIM115 -- held on purpose
        except OSError:
            return None
        try:
            module.flock(handle.fileno(), module.LOCK_EX | module.LOCK_NB)
        except (OSError, ValueError):
            handle.close()
            return None
        try:
            handle.seek(0)
            handle.truncate()
            record = {"pid": os.getpid(), "run": self.run_id, "at": int(time.time()), "host": _get_host(),
                      "host_local": self._is_host_local}
            handle.write(json.dumps(record))
            handle.flush()
        except OSError:
            pass  # the LOCK is the signal; host and host_local tell another host whether it can judge it
        return handle

    def _start_touching(self) -> None:
        """Keep the entry's mtime fresh while held: where another host cannot see the flock, that is
        how it tells a live run from a dead one's leftover (`FOREIGN_STALE_SECONDS`). The thread ends
        with the lock (released, or dropped: it holds only a weak reference)."""
        import weakref

        stop, held = threading.Event(), weakref.ref(self)

        def touch() -> None:
            while not stop.wait(TOUCH_SECONDS):
                lock = held()
                if lock is None or lock._handle is None:
                    return
                lock._touch()
                del lock

        self._stop_touching = stop
        threading.Thread(target=touch, name="probe-run-lock-touch", daemon=True).start()

    def _touch(self) -> None:
        try:
            os.utime(self.path)
        except FileNotFoundError:
            # Swept by a host that could not see the flock (an older release): put it back.
            module = _fcntl()
            handle = self._open_entry(module) if module is not None else None
            if handle is None:
                return
            with self._swap:
                if self._handle is None:  # released meanwhile: leave no entry of ours behind
                    try:
                        here, mine = os.stat(self.path), os.fstat(handle.fileno())
                        if (here.st_dev, here.st_ino) == (mine.st_dev, mine.st_ino):  # not a restarted run's
                            self.path.unlink()
                    except OSError:
                        pass
                    handle.close()
                    return
                handle, self._handle = self._handle, handle
            handle.close()
        except OSError:
            pass

    def release(self) -> None:
        """Drop the lock and remove the entry. Idempotent, never raises."""
        if os.getpid() != self._pid:  # a forked child: the touch thread and its locks are the parent's
            handle, self._handle = self._handle, None
            self._drop_entry(handle)
            return
        if self._stop_touching is not None:
            self._stop_touching.set()
        with self._swap:  # one step against a put-back (`_touch`), so neither removes the other's file
            handle, self._handle = self._handle, None
            self._drop_entry(handle)

    def _drop_entry(self, handle) -> None:
        if handle is None:
            return
        try:
            handle.close()  # closing the fd releases the flock
        except OSError:
            pass
        try:
            self.path.unlink(missing_ok=True)
        except OSError:
            pass

    def __del__(self) -> None:
        """Dropped while held (a run never finished, collected later): close the entry as a process's death
        does, so the flock is free and its file is a dead run's leftover. Closed here, not by the file
        object's own finalizer, which warns `unclosed file` into whatever code the collection lands in.
        Never `release`: a forked child's copy must not remove the parent's entry, and closing its
        inherited fd leaves the parent's flock held."""
        handle, self._handle = getattr(self, "_handle", None), None
        if handle is not None:
            try:
                handle.close()
            except Exception:  # noqa: BLE001,S110 -- a finalizer never raises
                pass

    def __enter__(self) -> RunLock:
        self.acquire()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.release()


def acquire(run_id: str) -> RunLock | None:
    """Take a process-held lock for `run_id`, or None if it could not be taken.

    Never raises: instrumentation must not be able to break the run it measures.
    """
    try:
        lock = RunLock(run_id)
        return lock if lock.acquire() else None
    except Exception:  # noqa: BLE001 -- see docstring
        return None


# Lease tier: the bare `run start` / `run end` bracket.


def touch_lease(
    run_id: str,
    *,
    seconds: int = LEASE_SECONDS,
    write_epoch: int | None = None,
    is_unconfirmed: bool = False,
    answered_epoch: int | None = None,
) -> None:
    """Start or renew the lease for `run_id` (`probe run start`, then every run-scoped write).
    Never raises.

    ``write_epoch`` (0185) pins the writer generation `run start` opened the bracket under, so
    later CLI writes stamp THAT epoch and a bracket superseded by a reopen elsewhere is refused
    instead of splicing. Renewals pass ``None``; the pin survives them.

    ``is_unconfirmed``: an expired lease brought back with no answer from Probe
    (`renew_lease_if_stale`), so its pin may name an attempt reopened elsewhere since. Every other
    touch writes the lease without the mark, which clears it. ``answered_epoch``: the run's current
    attempt as Probe answered it; when it is newer than a kept pin (a reopen elsewhere), the lease
    is marked instead.
    """
    try:
        path = runs_dir() / f"{_to_safe_name(run_id)}{LEASE_SUFFIX}"
        payload: dict = {"run": run_id, "expires_at": int(time.time()) + int(seconds)}
        if write_epoch is None:
            try:
                prior = json.loads(path.read_text())
                if isinstance(prior, dict) and prior.get("write_epoch") is not None:
                    payload["write_epoch"] = int(prior["write_epoch"])
            except (OSError, ValueError):
                pass
        else:
            payload["write_epoch"] = int(write_epoch)
        pin = payload.get("write_epoch")
        if answered_epoch is not None and pin is not None and int(answered_epoch) > int(pin):
            is_unconfirmed = True  # a reopen elsewhere since the pin: the answer confirms nothing
        if is_unconfirmed:
            payload[UNCONFIRMED_KEY] = True
        version_policy.atomic_write_json(path, payload)
    except Exception:  # noqa: BLE001
        pass


def lease_write_epoch(run_id: str, *, must_be_confirmed: bool = False) -> int | None:
    """The epoch `run start` pinned for this run's bracket, if a LIVE lease
    carries one. Never raises; an expired or absent lease answers None and the
    caller falls back to the row's current epoch (best-effort, like the lease
    tier itself).

    ``must_be_confirmed``: None too for a lease revived with no answer from Probe
    (``is_unconfirmed``). A write the server fences (metrics, logs, timeline events) can
    carry a revived pin: a reopen elsewhere refuses it. A sample is filed under
    its epoch unfenced, so an offline `trial add` asks for this."""
    try:
        path = runs_dir() / f"{_to_safe_name(run_id)}{LEASE_SUFFIX}"
        data = json.loads(path.read_text())
        if not isinstance(data, dict):
            return None
        if float(data.get("expires_at", 0)) < time.time():
            return None
        if must_be_confirmed and data.get(UNCONFIRMED_KEY):
            return None
        epoch = data.get("write_epoch")
        return int(epoch) if epoch is not None else None
    except Exception:  # noqa: BLE001
        return None


def renew_lease_if_stale(
    run_id: str, *, seconds: int = LEASE_SECONDS, did_probe_answer: bool = False, answered_epoch: int | None = None
) -> None:
    """Extend an EXISTING lease once it is half spent (the CLI's run-handle path). Never raises.

    Only an existing lease: an flock-tier run (SDK, `probe exec`) must not sprout a lease it
    never clears. Only past halfway: `probe log` in a tight loop would write on every call, on
    the every-command path a perf review held to O(1).

    An expired lease is revived, pin and all: a quiet bracket's next write keeps its epoch (a
    reopen elsewhere fences it, 0185) and its auto-update hold. ``did_probe_answer``: the caller
    read the run (`_run_handle`). Without that answer the revival is marked unconfirmed, and the
    mark stays on later renewals until one with an answer clears it (`lease_write_epoch`'s
    ``must_be_confirmed``, outbox T9.10 review). ``answered_epoch``: the run's current attempt as
    Probe answered it. An answer naming a newer attempt than the pin (a reopen elsewhere) confirms
    nothing: it marks the lease, live or expired, so an offline `trial add` never files under the
    superseded pin.
    """
    try:
        path = runs_dir() / f"{_to_safe_name(run_id)}{LEASE_SUFFIX}"
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            return  # no lease here: an flock-tier run, or none at all
        if not isinstance(data, dict):
            return
        expires_at = float(data.get("expires_at", 0))
        now = time.time()
        is_marked = bool(data.get(UNCONFIRMED_KEY))
        pin = data.get("write_epoch")
        is_superseded = answered_epoch is not None and pin is not None and int(answered_epoch) > int(pin)
        is_confirmed = did_probe_answer and not is_superseded
        is_unconfirmed = is_superseded or (not is_confirmed and (is_marked or expires_at < now))
        if expires_at - now > (seconds / 2) and is_unconfirmed == is_marked:
            return  # still comfortably valid, and the mark is already right; skip the write
        touch_lease(run_id, seconds=seconds, is_unconfirmed=is_unconfirmed)
    except Exception:  # noqa: BLE001
        pass


def clear_lease(run_id: str) -> None:
    """Drop the lease at `probe run end`. Never raises."""
    try:
        (runs_dir() / f"{_to_safe_name(run_id)}{LEASE_SUFFIX}").unlink(missing_ok=True)
    except OSError:
        pass


def _lease_is_live(path: Path, now: float) -> bool:
    """An unreadable or malformed lease counts as LIVE: fail-closed per entry, since
    guessing "dead" is guessing the expensive way."""
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return True
    if not isinstance(data, dict):
        return True
    try:
        return float(data.get("expires_at", 0)) > now
    except (TypeError, ValueError):
        return True


def _flock_is_held(path: Path) -> bool:
    """Probe without disturbing the holder: a non-blocking take that succeeds means nobody
    had it (release, report dead). A fresh `open()` reads right even when the holder is
    THIS process. `outbox_worker._lease_is_free`, inverted."""
    module = _fcntl()
    if module is None:
        return True  # cannot prove absence -> assume presence
    try:
        handle = open(path, "a+")  # noqa: SIM115 -- closed below
    except OSError:
        return True
    try:
        module.flock(handle.fileno(), module.LOCK_EX | module.LOCK_NB)
    except BlockingIOError:
        return True  # somebody holds it: a live run
    except (OSError, ValueError):
        return True  # unknown -> fail closed
    else:
        try:
            module.flock(handle.fileno(), module.LOCK_UN)
        except (OSError, ValueError):
            pass
        if _is_another_hosts(path) and _is_fresh(path):
            # Its host's flock does not reach here (F13): a free lock says nothing, so it stays and
            # counts as live while its holder keeps touching it.
            return True
        # A dead process's leftover: drop it. Windows cannot delete an open file, so close first;
        # the delete then fails if another process opened it meanwhile (the safe side).
        if os.name == "nt":
            handle.close()
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
        return False
    finally:
        handle.close()


def _get_host() -> str:
    import socket

    return socket.gethostname() or "localhost"


def _get_mount(folder: Path):
    from ..os_backend.filesystems import get_mount

    return get_mount(folder)


def _get_network_fstype(folder: Path) -> str | None:
    from ..os_backend.filesystems import get_network_fstype

    return get_network_fstype(folder)


def _is_another_hosts(path: Path) -> bool:
    """Is `path` an entry whose flock this host cannot see: written by another host (or by an older
    release, naming none) where its writer's or this host's flocks stop at their own host?"""
    try:
        record = json.loads(path.read_text())
    except (OSError, ValueError):
        record = None
    if not isinstance(record, dict):
        record = {}
    if record.get("host") == _get_host():
        return False
    if record.get("host_local") is True or "@" in path.name:  # the name says so before the record is written
        return True
    mount = _get_mount(path.parent)
    return mount is not None and mount.has_host_local_locks()


def _is_fresh(path: Path) -> bool:
    try:
        return time.time() - path.stat().st_mtime < FOREIGN_STALE_SECONDS
    except OSError:
        return True  # unknown -> fail closed


def _drop_stale_foreign_entries(entries: list[Path], now: float) -> list[Path]:
    """Past the scan cap, sweep other hosts' per-host entries (`<run>@<host>.flock`) untouched for
    FOREIGN_STALE_SECONDS, by a stat each: a cluster's crashed jobs must not wedge the gate for good."""
    own = f"@{_to_safe_name(_get_host())}{FLOCK_SUFFIX}"
    kept = []
    for entry in entries:
        name = entry.name
        if "@" in name and name.endswith(FLOCK_SUFFIX) and not name.endswith(own):
            try:
                if now - entry.stat().st_mtime >= FOREIGN_STALE_SECONDS:
                    entry.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
        kept.append(entry)
    return kept


# The question the apply gate asks.


def any_live(directory: Path | None = None) -> bool:
    """True when a run may be in flight. FAILS CLOSED: an unreadable directory, an error, a
    malformed lease or no fcntl all read True; False only for a directory read cleanly with
    nothing held or unexpired. `directory`: another state folder's runs (the Probe service
    checks every registered session's, plan D13); default `runs_dir()`.
    """
    if os.environ.get(OVERRIDE_ENV) == "1":
        return False
    try:
        directory = runs_dir() if directory is None else directory
        if not directory.is_dir():
            return False  # never any runs here: the one confident False
        if _fcntl() is None:
            # No lock on this platform: SDK and `exec` runs (flock tier) are invisible, so
            # unprovable reads as live.
            return True
        now = time.time()
        entries = sorted(directory.iterdir())
    except OSError:
        return True
    if len(entries) > MAX_SCAN_ENTRIES:
        entries = _drop_stale_foreign_entries(entries, now)
    if len(entries) > MAX_SCAN_ENTRIES:
        # Every-command path: past any plausible run count, cleanup is broken and a scan would
        # slow every command; refuse, and unknown reads as live.
        return True
    for entry in entries:
        try:
            if entry.name.endswith(FLOCK_SUFFIX):
                if _flock_is_held(entry):
                    return True
            elif entry.name.endswith(LEASE_SUFFIX):
                if _lease_is_live(entry, now):
                    return True
                try:
                    entry.unlink(missing_ok=True)
                except OSError:
                    pass
        except Exception:  # noqa: BLE001 -- one bad entry must not read as "all clear"
            return True
    return False


def is_run_held(run_id: str) -> bool:
    """Whether a process holds the run now (the flock tier: SDK, `probe exec`), so the run is still going. A lease says
    nothing: it outlives the process that made it. Never raises."""
    try:
        directory, name = runs_dir(), _to_safe_name(run_id)
        entries = [directory / f"{name}{FLOCK_SUFFIX}", *directory.glob(f"{glob.escape(name)}@*{FLOCK_SUFFIX}")]
        return any(entry.exists() and _flock_is_held(entry) for entry in entries)
    except Exception:  # noqa: BLE001
        return False


def ask_run_lock(run_id: str) -> bool | None:
    """`is_run_held` for a run of another machine: it removes nothing, and says None where that machine's lock may not
    show here. False: nobody has it, or nobody left one on a disk that only one machine can have."""
    try:
        directory, name = runs_dir(), _to_safe_name(run_id)
        entry = directory / f"{name}{FLOCK_SUFFIX}"
        if entry.exists():
            try:
                record = json.loads(entry.read_text())
            except ValueError:
                record = {}
            is_host_local = record.get("host_local") is not False
            with open(entry, "r+") as handle:
                _fcntl().flock(handle.fileno(), _fcntl().LOCK_SH | _fcntl().LOCK_NB)
            return None if is_host_local or _get_lock_reach(directory) is None else False
        return False if _get_lock_reach(directory) == "machine" else None
    except BlockingIOError:
        return True
    except Exception:  # noqa: BLE001 -- not known
        return None


def _get_lock_reach(folder: Path):
    from ..os_backend.filesystems import get_lock_reach

    return get_lock_reach(folder)


def live_runs() -> list[str]:
    """Names of the runs holding the box, for `probe doctor` (diagnostic; `any_live()` is the
    gate): shows WHY a box has not updated in six days."""
    found: list[str] = []
    try:
        directory = runs_dir()
        if not directory.is_dir():
            return found
        now = time.time()
        for entry in sorted(directory.iterdir()):
            if entry.name.endswith(FLOCK_SUFFIX) and _flock_is_held(entry):
                found.append(entry.name[: -len(FLOCK_SUFFIX)])
            elif entry.name.endswith(LEASE_SUFFIX) and _lease_is_live(entry, now):
                found.append(entry.name[: -len(LEASE_SUFFIX)])
    except OSError:
        pass
    return found
