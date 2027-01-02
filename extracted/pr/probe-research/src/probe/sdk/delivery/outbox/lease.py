"""WorkerLease: the lease, caps and stop files that say who drains a queue and which op kinds it takes."""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from contextlib import ExitStack
from pathlib import Path

from ....foundation.os_backend import os_backend as oscompat
from ....foundation.durable import durable
from ....foundation.signal_safe import keep_handlers_out


def _lease_path(journal) -> str:
    # The WORKER lease, distinct from the per-pass .drain.lock: held for the worker's whole
    # life so the between-passes gap never looks "free" to maybe_spawn and forks a duplicate.
    return str(journal.dir / ".worker.lock")


# -- queue format versioning (plan 1.11) ------------------------------------
# Each worker advertises the op kinds it delivers (a caps file beside its lease); a newer producer
# asks `ready_for(kind)` and leaves a stop file a live older worker obeys between passes.


#: What this release's worker does beyond the op kinds it delivers: it publishes the per-run
#: progress record a waiting `finish()` reads (R1). A waiter asks a worker lacking it to step
#: aside (R3); an older release reads the name as an op kind it lacks, and exits.
PROGRESS_FEATURE = "progress-record"
#: It sends "all of the run has arrived" only once that is so (`held/run_sent.py`). Never a reason to step aside.
ALL_SENT_WORKER_FEATURE = "holds-run-all-sent"
#: It lands `journal/row_log` files of format version 1, waits for the rows an op names and splits a refused op at its
#: rows. A process logs to a row file only while `live_worker_has` says this; a newer format takes a name of its own.
ROW_LOG_FEATURE = "reads-row-logs-v1"
#: It closes a run ahead of its big captured outputs (`ops.is_sent_after_close`); an older one holds the close for them.
AFTER_CLOSE_FEATURE = "closes-before-big-outputs"
WORKER_FEATURES = frozenset({PROGRESS_FEATURE, ALL_SENT_WORKER_FEATURE, ROW_LOG_FEATURE, AFTER_CLOSE_FEATURE})


def _caps_path(journal):
    return journal.dir / ".worker-caps.json"


def _stop_path(journal):
    return journal.dir / ".worker-stop"


#: A queue's ask to its sleeping worker to look again now, by its mtime (`outbox._wake_stamp`): a sign-in
#: (`Journal.clear_auth_block`): runs held for a credential are tried at once, their backoff forgotten.
WAKE_NAME = ".wake"
#: The same ask for the runs waiting for their chat's project (daemon-files-runs D20): a chat's project was set
#: (`probe session project set`, the rescue sweep). Its own file: it forgets no other run's 429 or 503 backoff.
WAITING_WAKE_NAME = ".wake-waiting"


def signal_worker(directory) -> bool:
    """Ask the worker draining the queue at ``directory``, if one sleeps, to look again now at its runs waiting for
    their chat's project (`WAITING_WAKE_NAME`). True when the ask was written; never raises."""
    from ....foundation.durable.durable import now_iso

    try:
        durable.write_text_atomic(os.path.join(str(directory), WAITING_WAKE_NAME), now_iso() + "\n", mode=0o600)
        return True
    except OSError:
        return False


def _write_caps(journal, *, features: frozenset = WORKER_FEATURES) -> None:
    """Advertise what this worker delivers, and its ``features``. Best-effort: without the file a
    producer assumes the oldest caps and asks for a restart (safe)."""
    import json

    from ..ops.ops import OP_KINDS

    try:
        import probe

        version = str(getattr(probe, "__version__", "") or "")
    except Exception:  # noqa: BLE001
        version = ""
    from ....foundation.identity import ProcessIdentity  # first use: off the service's import path

    try:
        durable.write_text_atomic(
            _caps_path(journal),
            json.dumps(
                {
                    "schema": 1,
                    "version": version,
                    "kinds": sorted(OP_KINDS),
                    "features": sorted(features),
                    # Who holds the lease, also for a reader on another host (audit 12-13 F11, F14).
                    **ProcessIdentity.get_current().to_record(),
                }
            )
            + "\n",
            mode=0o600,
        )
    except OSError:
        pass


def _drop_caps(journal) -> None:
    """Remove the caps file on the way out, if it is still this worker's."""
    import json

    from ....foundation.identity import ProcessIdentity

    try:
        caps = json.loads(_caps_path(journal).read_text())
        holder = ProcessIdentity.from_record(caps)
        if holder is not None and holder.pid == os.getpid() and holder.is_local():
            _caps_path(journal).unlink(missing_ok=True)
    except (OSError, ValueError, AttributeError):
        pass


def _is_holder_alive(caps: dict) -> bool:
    """Is the process a caps file names alive? Another host's or PID namespace's counts as
    alive: the lease is held, and its pid means nothing here."""
    from ....foundation.identity import Liveness, ProcessIdentity

    holder = ProcessIdentity.from_record(caps) if isinstance(caps.get("pid"), int) else None
    return holder is not None and holder.get_liveness() is not Liveness.GONE


#: What every worker predating caps files delivers; anything else it dead-letters.
_LEGACY_KINDS = frozenset({"http", "upload", "rejected_http"})


def live_worker_kinds(directory: str | None = None) -> frozenset | None:
    """The op kinds the worker delivering ``directory`` can handle, or None
    when no worker is running (the next kick spawns one of this version)."""
    import json

    from ..journal.journal import Journal

    journal = Journal(directory)
    try:
        journal._ensure()
    except OSError:
        return _LEGACY_KINDS
    if _lease_is_free(journal):
        return None
    try:
        caps = json.loads(_caps_path(journal).read_text())
    except (OSError, ValueError):
        return _LEGACY_KINDS  # a worker that predates caps
    if not isinstance(caps, dict) or not _is_holder_alive(caps):
        return _LEGACY_KINDS  # a stale file; the lease holder is someone else
    kinds = caps.get("kinds")
    return frozenset(k for k in kinds if isinstance(k, str)) if isinstance(kinds, list) else (
        _LEGACY_KINDS
    )


def ready_for(kind: str, directory: str | None = None) -> bool:
    """Whether an op of ``kind`` may be queued in ``directory`` now: the live worker (if any)
    can deliver it. If not, a stop file asks it to exit after its pass so the next kick
    starts one of this version; the caller waits or uses an older op shape meanwhile."""
    import json

    from ..journal.journal import Journal

    kinds = live_worker_kinds(directory)
    if kinds is None or kind in kinds:
        return True
    journal = Journal(directory)
    try:
        wanted = set()
        try:
            wanted = set(json.loads(_stop_path(journal).read_text()).get("kinds") or ())
        except (OSError, ValueError, AttributeError):
            pass
        durable.write_text_atomic(
            _stop_path(journal),
            json.dumps({"kinds": sorted(wanted | {kind})}) + "\n",
            mode=0o600,
        )
    except OSError:
        pass
    return False


def _asked_to_stop(journal) -> bool:
    """A producer left a stop file (see `ready_for`). Exit only if this worker lacks a kind
    it names; either way the request is consumed so its replacement does not exit on it."""
    import json

    from ..ops.ops import OP_KINDS

    path = _stop_path(journal)
    try:
        raw = path.read_text()
    except OSError:
        return False
    try:
        kinds = set(json.loads(raw).get("kinds") or ())
    except (ValueError, AttributeError):
        kinds = {"?"}  # unreadable: assume we are the old one
    path.unlink(missing_ok=True)
    return not kinds <= OP_KINDS | WORKER_FEATURES


@keep_handlers_out  # it holds the lease for a moment: a signal handler's finish() would wait for a worker that is not there
def _lease_is_free(journal, path: str | None = None) -> bool:
    """Non-blocking probe of the worker lease (or another lease `path`). True
    when nobody holds it. The journal directory is known to exist."""
    try:
        handle = open(path or _lease_path(journal), "a+")
    except OSError:
        return False
    try:
        oscompat.flock(handle.fileno(), oscompat.LOCK_EX | oscompat.LOCK_NB)
        oscompat.flock(handle.fileno(), oscompat.LOCK_UN)
        return True
    except BlockingIOError:
        return False
    finally:
        handle.close()


def worker_holder(queue) -> "tuple[object, str] | None":
    """(pid, release) of the live worker holding ``queue``'s lease, from its
    caps file, or None when the lease is free."""
    import json

    if _lease_is_free(queue):
        return None
    try:
        caps = json.loads(_caps_path(queue).read_text())
    except (OSError, ValueError):
        caps = {}
    return caps.get("pid"), str(caps.get("version") or "")


def get_holder_name(queue) -> str | None:
    """Who holds ``queue``'s lease, in words, as its caps file names it (`pid 12, 0.870.0`; `pid 12 on node-b, ...`
    for another host's, F11), or None when the lease is free."""
    import json

    from ....foundation.identity import ProcessIdentity, get_host_name

    if _lease_is_free(queue):
        return None
    try:
        caps = json.loads(_caps_path(queue).read_text())
    except (OSError, ValueError):
        caps = {}
    holder = ProcessIdentity.from_record(caps) if isinstance(caps, dict) else None
    if holder is None:
        return "a worker that does not say which"
    where = f" on {holder.host}" if holder.host and holder.host != get_host_name() else ""
    return f"pid {holder.pid}{where}, {str(caps.get('version') or '') or 'unknown release'}"


def live_worker_has(feature: str, directory: str | None = None) -> bool | None:
    """Whether the worker holding ``directory``'s lease advertises ``feature``: None when no
    worker holds it, False for one that predates the feature (or its caps file)."""
    import json

    from ..journal.journal import Journal

    journal = Journal(directory)
    if _lease_is_free(journal):
        return None
    try:
        caps = json.loads(_caps_path(journal).read_text())
    except (OSError, ValueError):
        return False
    if not isinstance(caps, dict) or not _is_holder_alive(caps):
        return False
    features = caps.get("features")
    return isinstance(features, list) and feature in features


def get_worker_answer(feature: str, journal) -> bool | None:
    """`live_worker_has` for a caller that asks several times a second: from the caps file alone. Never a look at the
    lease, whose lock would make a worker starting at that moment give up. None: no worker says so, or the one that has
    it cannot be seen from here (another host's or container's: its locks and clock may not be this process's)."""
    import json

    from ....foundation.identity import Liveness, ProcessIdentity

    try:
        caps = json.loads(_caps_path(journal).read_text())
        liveness = ProcessIdentity.from_record(caps).get_liveness()
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None
    if liveness is Liveness.GONE:
        return None
    features = caps.get("features")
    if not isinstance(features, list) or feature not in features:
        return False
    return True if liveness is Liveness.ALIVE else None


def ask_worker_to_step_aside(feature: str, directory: str | None = None) -> bool:
    """Leave a stop file naming ``feature`` for the live worker that lacks it (R3): it exits after
    its pass, and the next kick starts one of this release. True when a request was left."""
    import json

    from ..journal.journal import Journal

    if live_worker_has(feature, directory) is not False:
        return False
    journal = Journal(directory)
    try:
        wanted: set = set()
        try:
            wanted = set(json.loads(_stop_path(journal).read_text()).get("kinds") or ())
        except (OSError, ValueError, AttributeError):
            pass
        durable.write_text_atomic(
            _stop_path(journal), json.dumps({"kinds": sorted(wanted | {feature})}) + "\n", mode=0o600
        )
    except OSError:
        return False
    return True


#: A stop ask no worker reads as its own: every release exits on it.
_DELETED = "queue-deleted"
#: The most `delete_queue` waits for a worker: past the longest one request of it takes.
_DELETE_WAIT_SECONDS = 60.0


def delete_queue(directory: Path, *, wait_seconds: float = _DELETE_WAIT_SECONDS) -> bool:
    """Delete the queue at ``directory`` and all it holds, the queues of other keys under it too. Each one's worker is
    asked to stop and waited for first: one still sending would write in the folder while it goes, or make it again.
    False when one did not stop in time: the queue is kept, and the worker ends at its next look."""
    from ..journal.paths import _remove_queue, credential_queue_dirs
    from ..journal.journal import Journal

    def have_others_stopped(_queue: Path) -> bool:
        return all(_lease_is_free(journal) and _lease_is_free(journal, str(journal.dir / ".drain.lock"))
                   for journal in map(Journal, credential_queue_dirs(directory)))

    if not directory.is_dir():
        return True
    trash = directory.with_name(f".deleted-{directory.name}-{time.time_ns()}")
    deadline = time.monotonic() + wait_seconds
    while True:
        for queue in (directory, *credential_queue_dirs(directory)):
            _ask_to_stop(queue)
        if _remove_queue(directory, trash, is_spent=have_others_stopped):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(1.0)  # a worker looks for a stop ask every half second


def move_unsent_writes(directory: Path, take: Callable[[dict], None], *, wait_seconds: float = _DELETE_WAIT_SECONDS) -> bool:
    """Give ``take`` every write still to send in the queue at ``directory`` alone, in order; each one's file goes once
    it returns. The queue's worker is stopped first, as `delete_queue` does. False when it did not stop in time."""
    import json

    from ..journal.journal import Journal

    journal = Journal(directory)
    if not any(_list_unsent(journal)):
        return True
    deadline = time.monotonic() + wait_seconds
    while True:
        _ask_to_stop(directory)
        with ExitStack() as held:
            try:
                for name in (".drain.lock", ".worker.lock", ".append.lock"):
                    held.enter_context(durable.file_lock(directory / name, timeout=0))
            except durable.AppendLockBusy:
                pass
            else:
                for path in _list_unsent(journal):
                    take(json.loads(path.read_text()))
                    path.unlink()
                _stop_path(journal).unlink(missing_ok=True)
                return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(1.0)  # a worker looks for a stop ask every half second


def _list_unsent(journal) -> list[Path]:
    """The queue's writes still to send, set-aside ones too, in the order they were queued (their names sort so)."""
    return sorted((*journal.ops_dir.glob("*.json"), *(journal.dir / "held").glob("*.json")), key=lambda path: path.name)


def _ask_to_stop(directory: Path) -> None:
    """Asked each time: a worker that just started may have taken the last ask for its predecessor's."""
    import json

    from ..journal.journal import Journal

    try:
        durable.write_text_atomic(
            _stop_path(Journal(directory)), json.dumps({"kinds": [_DELETED]}) + "\n", mode=0o600)
    except OSError:
        pass  # a disk that takes no write: the worker, if any, is waited for all the same
