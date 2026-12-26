"""CaptureRegistry: this host's registry of open capture windows -- overlap, ownership, and ignore rules shared by a run's processes."""

from __future__ import annotations
import contextlib
import json
import os
import socket
import time
from pathlib import Path
from typing import Any

from ....foundation.identity import get_mount_namespace, get_pid_namespace
from ....foundation.os_backend import os_backend as oscompat
from ....foundation.os_backend.boot import get_boot_id, is_same_boot
from ....foundation.outbox_root import ensure_outbox_id, load_outbox_id
from ...keep_secrets import get_keep_reason
from ...recording_rules import recording_rules as _ignore
from ....foundation.safe_warn import safe_warn as _diagnostics
from ..logs import early as _early
from .liveness.liveness import LifeLock, get_life_lock_path, have_same_reach, is_locked
OWNER_ENV = "PROBE_CAPTURE_OWNER"
ROOT_ENV = "PROBE_CAPTURE_ROOT"
LOG_OWNER_ENV = "PROBE_CAPTURE_LOG_OWNER"


def _this_host(env: str) -> bool:
    owner = (os.environ.get(env) or "").strip()
    return bool(owner) and owner == socket.gethostname()


def log_owned_here() -> bool:
    """A launcher on this host tees this process's output already."""
    return _this_host(LOG_OWNER_ENV)


def outputs_owned_here(root: str) -> bool:
    """A launcher on this host already sweeps a folder containing `root`."""
    if not _this_host(OWNER_ENV):
        return False
    launcher_root = (os.environ.get(ROOT_ENV) or "").strip()
    if not launcher_root:
        return True  # an older launcher that did not say: assume it covers us
    return _within(os.path.realpath(root), os.path.realpath(launcher_root))


def _within(path: str, root: str) -> bool:
    return path == root or path.startswith(root.rstrip("/") + "/")


def _overlap(a: str, b: str) -> bool:
    if not a or not b:
        return False  # a record with no root watches nothing
    return _within(a, b) or _within(b, a)


def _write_json(path: Path, data: Any) -> None:
    from ....foundation.durable.durable import write_text_atomic

    write_text_atomic(path, json.dumps(data), mode=0o600)


# -- liveness ------------------------------------------------------------------------------
def _process_started(pid: int) -> float | None:
    """When ``pid`` started, or None. A pid alone is reused; pid + start is not."""
    try:
        import psutil

        return psutil.Process(pid).create_time()
    except Exception:  # noqa: BLE001
        return None


def _alive(pid: Any, started: Any = None) -> bool:
    """Whether a recorded process is still running. Total over any input: the
    registry is a folder of files anything can damage, and one bad file must
    not break capture for every later run."""
    try:
        pid = int(pid or 0)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    try:
        import psutil
    except ImportError:
        # The Windows-safe probe: os.kill(pid, 0) TERMINATES a process there.
        from ...diagnostics import _pid_alive

        return _pid_alive(pid)
    try:
        process = psutil.Process(pid)
        if process.status() == psutil.STATUS_ZOMBIE:
            return False  # exited, just not reaped yet
        now = process.create_time()
    except psutil.NoSuchProcess:
        return False
    except Exception:  # noqa: BLE001 -- access denied and the like: assume alive
        return True
    if isinstance(started, (int, float)) and abs(now - started) > 1.0:
        return False  # the pid was reused
    return True


def _record_alive(record: dict) -> bool:
    return _alive(record.get("pid"), record.get("proc_start"))


def _helper_alive(record: dict) -> bool:
    return _alive(record.get("helper_pid"), record.get("helper_start"))


def _is_from_another_host(record: dict) -> bool:
    """Was the window opened under another host name? The numbers of its namespaces then say nothing: every machine gives
    its first ones the same. But a process of its that lives here, by boot, pid and start, proves a machine that was
    renamed."""
    if record.get("host") in (None, socket.gethostname()):
        return False
    is_here = record.get("pidns") == get_pid_namespace() and is_same_boot(record.get("boot"), get_boot_id()) is not False and any(
        record.get(start) is not None and _alive(record.get(pid), record[start])
        for pid, start in (("pid", "proc_start"), ("helper_pid", "helper_start"))
    )
    return not is_here


def _has_pids_elsewhere(record: dict) -> bool:
    """Was the window opened in another container, or on another machine, that shares this folder? Its pids mean nothing
    here."""
    return ("pidns" in record and record["pidns"] != get_pid_namespace()) or _is_from_another_host(record)


def _has_pids_here(record: dict) -> bool:
    """Do its pids mean here what they meant there? Not known of a window that an older package opened."""
    return "pidns" in record and not _has_pids_elsewhere(record)


def _has_files_here(record: dict) -> bool:
    """Does this process see the files that the window's job saw, so that one it does not see is gone? Not the question
    of the pids: containers may share those and no mounts. False when nobody can tell: then the files decide."""
    return (record.get("mntns") is not None and record["mntns"] == get_mount_namespace()
            and not _is_from_another_host(record))


def is_outbox_elsewhere(record: dict) -> bool:
    """Did the window's job queue into another outbox than the one that is at its path here: another machine's own disk, or
    one deleted since? Then what the run's ledger calls queued may be nowhere that this machine sends from. An offline
    run's queue has a path of its own: it is there or it is not."""
    folder = record.get("journal_dir")
    if not folder:
        return False
    if _is_offline_record(record) and not record.get("outbox_id"):
        return bool(record.get("is_swept")) and not os.path.isdir(folder)
    recorded = record.get("outbox_id")
    if recorded is None:  # an older package's, or a folder that could not keep one
        return _is_from_another_host(record)
    return load_outbox_id(_get_outbox_root(folder)) != recorded


def ensure_id_of_outbox(journal: Any) -> str | None:
    """None too for an offline run's queue: only `probe sync` has business in that folder."""
    root = getattr(journal, "outbox_root", None)
    return ensure_outbox_id(root) if root is not None and getattr(journal, "op_ceiling", None) != 0 else None


def _get_outbox_root(folder: str) -> Path:
    from ...delivery.journal.journal import Journal

    return Journal(folder).outbox_root


def _is_log_unseen(record: dict) -> bool:
    """Has the window a log that may still wait where this container cannot see it? One that is missing from the job's
    own logs folder was sent. That folder is known by the helper's lock, which stays as long as the window."""
    log_path = record.get("log_path")
    if not log_path or record.get("is_swept") or _has_files_here(record) or os.path.exists(log_path):
        return False
    return not os.path.exists(record.get("helper_lock") or os.path.dirname(log_path))


def _is_helper_locked(record: dict) -> bool | None:
    """Whether the window's log helper lives, by the lock it holds as long as it does (`logs/tee.py`); None: there is no
    lock to ask."""
    is_held = is_locked(record.get("helper_lock"))
    if is_held is False and _is_from_another_host(record) and not have_same_reach(record["helper_lock"], record.get("lock_reach")):
        return None  # the lock of that machine may not show here
    return is_held


def _is_helper_at_work(record: dict) -> bool | None:
    """As `_helper_alive`, for a window of any container; None when this one cannot tell."""
    if not record.get("helper_pid"):
        return False
    return _is_helper_locked(record) if _has_pids_elsewhere(record) else _helper_alive(record)


def _is_done_with_folder(record: dict) -> bool:
    """Is this window past reading its folder? Then a file written there is another run's."""
    return bool(record.get("is_swept") or record.get("is_planned"))


_shared_warned: set[str] = set()


# -- the registry: who is watching which folder on this host ---------------------------
def _registry() -> Path:
    # Per host: on an HPC cluster HOME (and with it this directory) is shared
    # by every node, and only this host's records mean anything here.
    host = "".join(c if c.isalnum() or c in "-._" else "_" for c in socket.gethostname()) or "host"
    return _private_dir("capture", "active", host)


def _entries(unreadable: list[str] | None = None) -> list[tuple[Path, dict]]:
    """``unreadable`` gets what may hide a window: a record that cannot be read, or the folder."""
    found = []
    registry = _registry()
    if unreadable is not None:
        try:
            os.listdir(registry)
        except OSError:
            unreadable.append(str(registry))
    for path in registry.glob("*.json"):
        try:
            record = json.loads(path.read_text())
        except FileNotFoundError:
            continue  # over meanwhile
        except (OSError, ValueError):
            if unreadable is not None:
                unreadable.append(str(path))
            continue
        if isinstance(record, dict):
            found.append((path, record))
    return found


#: The key of a window's registry record holding rules OTHER processes of the
#: run handed it (`share_ignore`), and how many it keeps.
SHARED_IGNORE_KEY = "ignore_shared"
MAX_SHARED_IGNORE = 16


def share_ignore(run_id: str, rules: Any) -> int:
    """Hand ``rules`` -- this process's ``.probeignore`` rules, with its own
    ``ignore=`` patterns -- to the windows of the SAME run that other
    processes on this host sweep (plan (n), #2045 review): a ``probe exec``
    launcher sweeps its child's folder after the child exits, with the rules
    it loaded before the child started. The registry record is the channel
    those windows already share (``shared_with`` travels the same way), and
    :meth:`OutputCapture._sweep` re-reads it. Returns how many windows took
    them; never raises."""
    try:
        record = _ignore.to_record(rules)
        if record is None:
            return 0
        from ....foundation.durable.durable import file_lock

        registry = _registry()
        taken = 0
        with file_lock(registry / ".lock"):
            for path, other in _entries():
                if other.get("run_id") != run_id or other.get("pid") == os.getpid():
                    continue
                if other.get("sweeps") is False or not _record_alive(other):
                    continue
                shared = other.setdefault(SHARED_IGNORE_KEY, [])
                if not isinstance(shared, list):
                    continue
                if record not in shared and len(shared) < MAX_SHARED_IGNORE:
                    shared.append(record)
                    _write_json(path, other)
                taken += 1
        return taken
    except Exception:  # noqa: BLE001 -- filtering is never a reason to fail init
        return 0


@contextlib.contextmanager
def _ledger_lock(run_id: str, deadline: float):
    """One sweep of a run at a time on this host, so a rank closing beside
    another sees what that one queued instead of queuing it again. Waiting
    ends at the caller's deadline: dedupe is worth time, not the close."""
    try:
        handle = open(_private_dir("outputs") / f"{run_id}.lock", "a+")
    except OSError:
        yield
        return
    with handle:
        held = False
        while True:
            try:
                oscompat.flock(handle.fileno(), oscompat.LOCK_EX | oscompat.LOCK_NB)
                held = True
                break
            except OSError:
                if time.monotonic() >= deadline:
                    break
                time.sleep(0.05)
        try:
            yield
        finally:
            if held:
                oscompat.flock(handle.fileno(), oscompat.LOCK_UN)


def load_record(entry: Path) -> dict:
    """Empty when it is gone, or no record."""
    try:
        record = json.loads(entry.read_text())
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def rewrite_record(entry: Path, **fields: Any) -> None:
    """Never brings back a record that is gone. Under the registry's lock: another process may be adding to it
    (`shared_with`, `share_ignore`) at the same moment."""
    try:
        from ....foundation.durable.durable import file_lock

        with file_lock(entry.parent / ".lock"):
            record = json.loads(entry.read_text())
            record.update(fields)
            _write_json(entry, record)
    except (OSError, ValueError, AttributeError, ImportError):
        pass


class CaptureRegistryMixin:
    """Part of OutputCapture: its methods run with `self` the OutputCapture; compose() folds them into OutputCapture."""

    def _register(self) -> None:
        """Record this window on the host: overlap detection, and what a
        recovery needs if the process dies without closing it."""
        from ....foundation.durable.durable import file_lock

        registry = _registry()
        _prune(registry)
        self._entry = self._entry or registry / f"{self._key}.json"
        shared: list[str] = []
        self._life_lock = self._life_lock or LifeLock.take(get_life_lock_path(self._entry))
        with file_lock(registry / ".lock"):
            for path, other in _entries():
                if path == self._entry or _is_done_with_folder(other):
                    continue
                is_running = _record_alive(other)
                if not is_running and not _helper_alive(other):
                    continue
                if not _overlap(self.root, str(other.get("root") or "")):
                    continue
                if other.get("run_id") == self.run_id:
                    # Another process of THIS run (a rank): both sweep -- this
                    # one may write after that one closes -- and the ledger
                    # keeps them from queuing a file twice. The log is per
                    # process, so it needs a name of its own.
                    if is_running and self.log_name == LOG_NAME:
                        self.log_name = f"probe/run.{self.pid}.log"
                    continue
                if not self.sweeps or other.get("sweeps") is False:
                    continue  # a log-only window claims no files
                if is_running:
                    shared.append(str(other.get("run_id")))
                # Told to a dead run too: a worker of it may still hold its streams, and its files are listed again when
                # that ends (`logs/handover.py`). By then they are also this run's.
                mates = other.setdefault("shared_with", [])
                if isinstance(mates, list) and self.run_id not in mates:
                    mates.append(self.run_id)
                    _write_json(path, other)
            # T22: the saved log is named after the stream it posts (`PROBE_LOG_STREAM=all` with a
            # rank names it `run.rank<N>`), so a stream always names its file.
            from ..logs.stream import stream_for

            self.log_name = f"probe/{stream_for(self.log_name)}.log"
            if self.sweeps:
                baselines = _private_dir("capture", "baselines")
                _prune(baselines)
                self._baseline_file = baselines / f"{self._key}.json"
                _write_json(self._baseline_file, self.baseline)
            _write_json(self._entry, self._record(shared_with=shared))

    def _record(self, *, shared_with: list[str]) -> dict:
        context = getattr(self.journal, "context", None) or {}
        return {
            "run_id": self.run_id,
            "pid": self.pid,
            "proc_start": _process_started(self.pid),
            "host": self.host,
            "boot": get_boot_id(),
            "pidns": get_pid_namespace(),  # where ``pid`` means something (`_has_pids_elsewhere`)
            "mntns": get_mount_namespace(),  # where its files are seen (`_has_files_here`)
            # Whom its locks keep out: a free one says to those that this process is gone. None: it says nothing.
            "lock_reach": self._life_lock.reach if self._life_lock else None,
            "root": self.root,
            "started_at": self.started_at,
            "launcher": self.launcher,
            "sweeps": self.sweeps,
            "baseline": str(self._baseline_file) if self._baseline_file else None,
            "log_path": self._log_path,
            "log_name": self.log_name,
            "helper_pid": self._helper_pid,
            "helper_start": _process_started(self._helper_pid) if self._helper_pid else None,
            "helper_lock": self._helper_lock,
            "journal_dir": str(getattr(self.journal, "dir", "") or ""),
            "outbox_id": ensure_id_of_outbox(self.journal),
            "context": {
                "name": context.get("name"),
                "base_url": context.get("base_url"),
                # Which credential the run wrote with (#2035), so the log a
                # recovery queues is delivered as the run, not as the machine.
                **({"principal": context["principal"]} if context.get("principal") else {}),
            },
            "shared_with": shared_with,
            # For the log helper, which lists the folder when this process dies and cannot ask the package.
            "listing": (self._listing or self._get_rules(self.ignore).describe()) if self.sweeps else None,
            # A recovery in a fresh interpreter excludes what this run did.
            "ignore": _ignore.to_record(self.ignore),
            "writer": self.writer or None,
            # The run keeps its text: so does what a recovery sends for it.
            "keep_secrets": get_keep_reason(self.run_id),
        }

    def _rewrite_record(self, **fields: Any) -> None:
        if self._entry is not None:
            rewrite_record(self._entry, **fields)

    def _sweep_ignore(self) -> Any:
        """This window's rules plus those other processes of the run handed
        it in its record (`share_ignore`): a ``probe exec`` child's own
        ``ignore=``. Re-read at the sweep, as ``shared_with`` is; a recovery
        reads the same record."""
        extra = []
        if self._entry is not None:
            try:
                shared = json.loads(self._entry.read_text()).get(SHARED_IGNORE_KEY) or []
                if isinstance(shared, list):
                    extra = [_ignore.from_record(r) for r in shared[:MAX_SHARED_IGNORE]]
            except (OSError, ValueError, AttributeError):
                pass
        return _ignore.combine(self.ignore, *extra)

    def note_helper(self, pid: int, lock: str | None = None) -> None:
        self._helper_pid, self._helper_lock = pid, lock
        self._rewrite_record(helper_pid=pid, helper_start=_process_started(pid), helper_lock=lock)

    def _is_open_here(self, path: Path, other: dict) -> bool:
        """Another window, its process alive, that still reads a folder overlapping this one."""
        return (
            path != self._entry
            and other.get("sweeps") is not False
            and not _is_done_with_folder(other)
            and _record_alive(other)
            and _overlap(self.root, str(other.get("root") or ""))
        )

    def _has_run_mate(self) -> bool:
        """Does another process of this run work in the folder?"""
        return any(other.get("run_id") == self.run_id and self._is_open_here(path, other) for path, other in _entries())

    def _shared_with(self) -> list[str]:
        """Runs that watched an overlapping folder on this host while this one
        was open: marked at either run's start, or still alive now."""
        shared: set[str] = set()
        if self._entry is not None:
            try:
                mates = json.loads(self._entry.read_text()).get("shared_with") or []
                if isinstance(mates, list):
                    shared.update(str(m) for m in mates)
            except (OSError, ValueError, AttributeError):
                pass
        for path, other in _entries():
            if other.get("run_id") != self.run_id and self._is_open_here(path, other):
                shared.add(str(other.get("run_id")))
        return sorted(shared)

    def _unregister(self) -> None:
        """This window is over: the helper that still watches its record lets go of it (`logs.ClosingRecords`)."""
        if self.is_left_to_outbox:
            self._left_records.forget(self._entry)
        life_lock, self._life_lock = self._life_lock, None
        markers = (
            list(self._entry.parent.glob(f"{self._entry.name}.writer-*"))
            if self._entry is not None
            else []
        )
        plan = get_plan_path(self._baseline_file) if self._baseline_file is not None else None
        tee = _early.get_current()
        is_lock_used = self._helper_lock is None or (tee is not None and tee.helper_lock == self._helper_lock)
        lock = None if is_lock_used else Path(self._helper_lock)  # a tee that goes on drops it at its end
        for path in (self._entry, self._baseline_file, plan, lock, *markers):
            if path is not None:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass
        if life_lock is not None:  # after the record, which would look like a dead job's
            life_lock.release()


def _warn_shared(run_id: str, others: list[str], root: str) -> None:
    if run_id in _shared_warned:
        return
    _shared_warned.add(run_id)
    _diagnostics.warn(
        f"probe: run {run_id} and {', '.join(others)} wrote to {root} at the same time, so "
        "their output files cannot be told apart; output capture skipped them (logs are "
        "still saved). Give each run its own folder with probe.init(outputs=...)."
    )
from probe.sdk.capture.outputs.plan import get_plan_path  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.log import LOG_NAME, _private_dir, _prune  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.recovery import _is_offline_record  # noqa: E402 -- pieces need each other; the front door loads this one first
