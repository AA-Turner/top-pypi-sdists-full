"""where queues live: the outbox root, the per-rank queue, the private $TMPDIR fallback, and per-credential queues and their pruning."""

from __future__ import annotations

import errno as errno_module
import json
import os
from pathlib import Path
import re
import shutil
import time

from ....foundation.compat.compat import StrEnum
from ....foundation.os_backend import os_backend as oscompat
from ....foundation.durable.durable import file_lock
from ....foundation.process_rank import OPENMPI, SLURM, TORCH, read_env_text, read_rank_text
from ....foundation.outbox_root.outbox_root import (
    _get_uid,
    ensure_private_fallback_root,
    get_fallback_bases,
    get_fallback_root,
    Placement,
    get_home_outbox_root,
    get_outbox_place,
    get_outbox_root,
    is_trusted_dir,
)

#: The outbox root's names before it moved to `probe.foundation.outbox_root` (the service's hand-off reads it too).
default_root = get_outbox_root
fallback_root = get_fallback_root
private_fallback_root = ensure_private_fallback_root
trusted_dir = is_trusted_dir
_uid = _get_uid


#: Launchers whose rank names the queue, in THIS order (any one is enough; order only breaks ties),
#: read as raw text. Not the shared `LAUNCH_SCHEMES` order and no PMI: a different set or order renames
#: the directory and strands queued writes (the plugin hooks hold a byte copy). `LOCAL_RANK` is absent
#: on purpose: it repeats per node, so on a shared filesystem two nodes' rank 0 would collide.
_RANK_SCHEMES = (SLURM, TORCH, OPENMPI)
_GLOBAL_RANK_VARS = tuple(scheme.rank_var for scheme in _RANK_SCHEMES)


def _rank_suffix(environ=None) -> str | None:
    """A per-rank directory component, or None for a single-process job: one journal per rank on a
    shared $HOME, so the append flock is not a cluster-wide mutex."""
    named = read_rank_text(environ, _RANK_SCHEMES)
    if named is not None:
        return f"rank-{_safe_component(named[1])}"
    local = read_env_text(environ, TORCH.local_rank_var)
    if local:
        # Only node-local identity is advertised, so qualify it with the host to keep two
        # nodes' rank 0 apart on shared storage.
        import socket

        return f"rank-{_safe_component(socket.gethostname())}-{_safe_component(local)}"
    return None


def _get_queue_name(root: Path, environ=None, *, is_own_root: bool = False) -> str | None:
    """A distributed job's queue folder under ``root`` (None for a single process): ``rank-N``, named for its job
    too where other jobs may queue in ``root`` (audit 12-13 F11, D14), so two jobs' rank 0s never share a queue:
    ``rank-0.slurm-<job>-<node>`` / ``rank-0.pod-<name>``, and outside a job ``rank-0.host-<host>`` on a root other
    machines mount. A job's own root (``is_own_root``, `Placement.JOB`) keeps ``rank-N``. The ``rank-`` prefix stays:
    every reader (this release's and older ones, probe-node) finds a queue by it, the plain names queued before this
    release included. Why: DESIGN.md "Queue names"."""
    plain = _rank_suffix(environ)
    if plain is None or is_own_root:
        return plain
    from ....foundation.identity import get_host_name, read_environment

    job = read_environment(environ).job_name
    if job:
        return f"{plain}.{job}"
    if read_rank_text(environ, _RANK_SCHEMES) is None:  # `rank-<host>-<local>`: named for its host already
        return plain
    from ....foundation.os_backend.filesystems import get_multi_host_fstype

    key = str(root)
    if key not in _multi_host_roots:  # read once: a failed read later must not move a live process's queue
        _multi_host_roots[key] = bool(get_multi_host_fstype(root))
    return f"{plain}.host-{_safe_component(get_host_name())}" if _multi_host_roots[key] else plain


#: Outbox root -> whether other machines mount it, as this process first read it (`_get_queue_name`).
_multi_host_roots: dict[str, bool] = {}


def default_dir(environ=None) -> Path:
    """This process's queue: the root, or its ``rank-*`` child in a distributed job (`_get_queue_name`).
    ``environ``: another process's variables, as `default_root` takes them.

    An explicit ``PROBE_OUTBOX_DIR`` is the ROOT too. It is exported once for a whole job (the
    reliability plan's rollout note tells a cluster to set it), so returning it as is put every
    rank of every node on one ``.append.lock``: on an NFS home a cross-client lock the kernel
    polls with backoff, which held each ``log()`` up to ~30 s (agent/tests/environments/nfs_home)."""
    place = get_outbox_place(environ)
    name = _get_queue_name(place.root, environ, is_own_root=place.placement is Placement.JOB)
    return place.root / name if name else place.root


class QueueKind(StrEnum):
    """Where a queue lives, as `sdk.delivery.summary.queue_folder_remade_by_kind` counts it (`get_queue_kind`)."""

    ROOT = "root"
    RANK = "rank"
    CREDENTIAL = "credential"
    ENV_NAMED = "env_named"
    FALLBACK = "fallback"


def get_queue_kind(queue_dir: Path) -> QueueKind:
    """The kind of the queue at ``queue_dir`` (its receipt namespace counts as it): a credential's, a rank's, else
    by its outbox root, the private $TMPDIR fallback, one `PROBE_OUTBOX_DIR` names, or any other root."""
    path = queue_dir.parent if queue_dir.name == DELIVERY_NAMESPACE else queue_dir
    if path.parent.name == CREDENTIAL_NAMESPACE:
        return QueueKind.CREDENTIAL
    if path.name.startswith("rank-"):
        return QueueKind.RANK
    if path.name == f"probe-outbox-{_uid()}" or path.name.startswith(f"probe-outbox-{_uid()}-"):
        return QueueKind.FALLBACK
    configured = os.environ.get("PROBE_OUTBOX_DIR")
    if configured and os.path.abspath(Path(configured).expanduser()) == os.path.abspath(path):
        return QueueKind.ENV_NAMED
    return QueueKind.ROOT


def fallback_dir() -> Path:
    root = private_fallback_root(should_have_room=True)
    name = _get_queue_name(root)
    return root / name if name else root


def _fallback_roots(environ=None) -> list[Path]:
    """Every fallback root of this user that is an `is_trusted_dir` one (the fixed name, and any
    `mkdtemp` one a process had to take), in each of `get_fallback_bases` ($TMPDIR, /var/tmp, the runtime
    dir and /dev/shm). ``environ``: another process's variables, as `get_fallback_bases` takes them."""
    prefix = f"probe-outbox-{_uid()}"
    roots = []
    for base in get_fallback_bases(environ):
        try:
            # Streamed, keeping only our names: a shared /tmp holds thousands of entries, and listing them
            # all on each outbox look kept ~1.6 MB more in the Probe service for good (43k names, 2026-12-03).
            with os.scandir(base) as entries:
                names = sorted(entry.name for entry in entries
                               if entry.name == prefix or entry.name.startswith(prefix + "-"))
        except OSError:
            continue
        roots += [base / name for name in names if is_trusted_dir(base / name)]
    return roots


#: `flock` failures meaning locks will never work on this filesystem. Any other
#: (EWOULDBLOCK/EAGAIN) means someone else holds the lock: normal, never "unusable" (Codex,
#: round 2: contention must not redirect a healthy PV-backed queue to ephemeral storage).
_UNUSABLE_LOCK_ERRNOS = frozenset(
    code
    for code in (
        getattr(errno_module, name, None)
        for name in ("ENOSYS", "ENOLCK", "EROFS", "EACCES", "EPERM", "EOPNOTSUPP")
    )
    if code is not None
)


def _credential_queue_dirs(root: Path) -> list[Path]:
    """The credential queues (#2035) under an outbox root, in name order.
    Only 16-hex names: a queue being pruned is renamed away first."""
    try:
        entries = sorted((root / CREDENTIAL_NAMESPACE).iterdir())
    except OSError:
        return []
    return [p for p in entries if re.fullmatch(r"[0-9a-f]{16}", p.name) and p.is_dir()]


def credential_queue_dirs(root: Path) -> list[Path]:
    """The credential queues (#2035) under the outbox ``root``."""
    return _credential_queue_dirs(Path(root))


def _queue_is_empty(path: Path) -> bool:
    """Nothing queued, dead-lettered, discarded, waiting, staged or spilled in the queue at ``path``,
    and no receipt namespace under it (its receipts are kept: the queue is never pruned with them)."""
    return not (path / DELIVERY_NAMESPACE).exists() and holds_nothing_unsent(path)


def holds_nothing_unsent(path: Path) -> bool:
    """`_queue_is_empty` but for the receipt namespace: nothing queued, dead-lettered, discarded, waiting, staged,
    spilled or being recovered in the queue at ``path`` itself."""
    if (path / ".recover").exists():
        return False
    from .row_log.row_log import holds_row_file

    # Logged rows not in line yet, or the file of a process that may still log (T12). First: they move into `ops/`.
    if holds_row_file(path):
        return False
    # `multipart/*` (plan (g)): a queue holding only an upload in progress (its op, staged
    # bytes) is not empty and must never be pruned. `discarded/`: writes someone set aside are
    # kept, not deleted with the folder (`relocate_discards` moves them to the root first).
    if _holds_fresh_manifest(path / "catalog"):
        return False
    for sub in (
        "ops", "failed", "discarded", "waiting", "blobs", "held",
        "multipart/ops", "multipart/staged", "multipart/failed", "multipart/held",
    ):
        try:
            if os.listdir(path / sub):
                return False
        except FileNotFoundError:
            continue
        except OSError:
            return False
    from .spill.spill import holds_live_spill

    # Writes a busy lock spilled (T20), or a live process's folder for them; a gone process's empty folder goes with
    # the queue (the pruner checks again under the append lock).
    return not holds_live_spill(path)


def _holds_fresh_manifest(catalog: Path) -> bool:
    """A manifest in ``catalog`` saved within `MANIFEST_IN_FLIGHT_SECONDS`: `append_catalog_manifest` saves its
    bytes before the op naming them, so one with no op yet may be on its way. An older one whose op is in no
    folder `holds_nothing_unsent` counts is left over (its op dropped, or delivered and the unlink failed):
    nothing collects `catalog/`, so counted forever it would keep its queue and kept key for good."""
    try:
        entries = list(os.scandir(catalog))
    except FileNotFoundError:
        return False
    except OSError:
        return True
    now = time.time()
    for entry in entries:
        try:
            if now - entry.stat().st_mtime < MANIFEST_IN_FLIGHT_SECONDS:
                return True
        except OSError:
            continue  # gone since the listing
    return False


#: How many discards one `prune_credential_queues` moves to the root at most.
_PRUNE_MOVE_LIMIT = 1000
#: A credential queue left empty this long is removed (`prune_credential_queues`).
CREDENTIAL_QUEUE_IDLE_SECONDS = 3600.0
_last_prune = float("-inf")
#: How long a saved catalog manifest counts as on its way to its op (`_holds_fresh_manifest`): far past the
#: append lock's wait, even unbounded behind a drain's recount. Twice the idle window, which it must outlast:
#: the kept key (`kept_key`) reads this window alone, and a client clock ahead of an NFS server's mtimes
#: shortens it.
MANIFEST_IN_FLIGHT_SECONDS = 2 * CREDENTIAL_QUEUE_IDLE_SECONDS


def prune_credential_queues(
    root: Path,
    *,
    idle_seconds: float = CREDENTIAL_QUEUE_IDLE_SECONDS,
    counts: "DiscardCounts | None" = None,
) -> int:
    """Remove credential queues (#2035) that are empty, idle for ``idle_seconds`` and whose drain
    lock and worker lease are free: one folder per token ever used piled up (#2041 round 3: 420
    of them made every `finish()` 15x slower). A writer coming back recreates its folder on its
    next write (`Journal._append` re-asserts a missing layout). The folder is renamed away under
    its append lock before deletion, so a racing write lands in the recreated folder, never the
    doomed one. A queue's discards go to the root first (`_move_discards`), counted into
    ``counts``: never deleted with it. At most once per process per 10 minutes. Returns how many
    went."""
    global _last_prune
    if time.monotonic() - _last_prune < 600.0:
        return 0
    _last_prune = time.monotonic()
    removed = 0
    moved = counts if counts is not None else DiscardCounts()
    # Bounded: this runs as a worker starts, before it sends anything; the rescuer moves the
    # rest (`relocate_discards`, unbounded, its own process).
    budget = [_PRUNE_MOVE_LIMIT]

    def move(path: Path) -> None:
        if budget[0] > 0:
            budget[0] -= _move_discards(path, root, moved, limit=budget[0])
    try:
        leftovers = [p for p in (root / CREDENTIAL_NAMESPACE).iterdir() if p.name.startswith(".pruned-")]
    except OSError:
        leftovers = []
    for path in leftovers:  # a prune that died between the rename and the delete
        move(path)  # an older release's prune left them there
        if not _holds_discards(path):  # one that would not move stays for the next pass
            shutil.rmtree(path, ignore_errors=True)
    for path in _credential_queue_dirs(root):
        move(path)
        try:
            newest = max(p.stat().st_mtime for p in (path, *path.iterdir()))
        except (OSError, ValueError):
            continue
        if time.time() - newest < idle_seconds or not _queue_is_empty(path) or _is_watched(path):
            continue
        removed += _remove_queue(path, path.parent / f".pruned-{path.name}-{os.getpid()}-{time.time_ns()}")
    return removed


def _is_watched(path: Path) -> bool:
    """Whether the box watcher still needs the kept key in ``path``: a quiet run's, whose process is there."""
    from probe.sdk.delivery.outbox.kept_key import WatchClaims

    return WatchClaims(path).has_any()


#: A rank queue whose every writer closed is removed this long after its last write (`prune_rank_queues`)...
RANK_QUEUE_IDLE_SECONDS = CREDENTIAL_QUEUE_IDLE_SECONDS
#: ...and one with a writer still open (alive, or killed) or not every write settled only this long after: a live
#: job writing nothing for a week. A queue deleted under a live writer can drop its next write.
OPEN_RANK_QUEUE_IDLE_SECONDS = 7 * 86_400.0
#: How often one process prunes the rank queues of every outbox here (`prune_every_rank_queue`).
_RANK_PRUNE_EVERY_SECONDS = 600.0
_rank_pruned_at = float("-inf")
#: What a rank queue holds once everything in it went: its locks and markers, its status, the reports a drain
#: rewrites for this machine (`contract.V1_QUEUE_FILES`' notes) and the folders `_queue_is_empty` reads. A folder
#: holding anything else (`sample-bundles/`, `offline/`, a `paused` marker, the receipt namespace, the receipt index,
#: a restore under way, someone's own files, a name a later release adds) stays.
_SPENT_QUEUE_ENTRIES = frozenset({
    ".append.lock", ".drain.lock", ".drain.want", ".promote.lock", ".worker.lock", ".worker-caps.json",
    ".worker-stop", ".seq", ".wake", ".run-locks", ".rescue-at", ".rescue-claim.lock", ".restore-at",
    ".restore-done", ".auto-retry-at", ".registrations.json", ".ignored_points.json.lock",
    ".kept_coordinates.json.lock", ".hidden_secrets.json.lock", ".patch_outcomes.json.lock",
    ".outbox-id",  # `foundation.outbox_root.OUTBOX_ID_FILE`
    ".home-copy",  # its copy in the home (`outbox.home_copy.RECORD_DIRNAME`)
    "taken.json",  # a taken home copy's list of what it held (`outbox.home_copy.TAKEN_LIST_FILE`): goes with it
    ".tmp",  # a home copy's staged files (`outbox.home_copy.TEMP_DIRNAME`) a take killed before removing them left
    "status.json", "producers", "progress.json", "dead_letters.json", "ignored_points.json", "kept_coordinates.json",
    "hidden_secrets.json", "patch_outcomes.json",
    "team_slowed_at", "sender_id", "drainer.log", "correlations", "correlation-stripes",
    "ops", "failed", "discarded", "waiting", "blobs", "held", "multipart", "spill", "wal",
})
#: Folders a spent rank queue may hold only empty (and its credential namespace: `CREDENTIAL_NAMESPACE`).
_EMPTY_QUEUE_ENTRIES = frozenset({".waiting-runs", "catalog", "intents", "receipts", "deferred",
                                  "uploader-slots",  # `uploader_slot.record.SLOTS_DIR`
                                  "left-records"})  # `outbox.left_records.LEFT_DIR`
#: How long the pruner waits for a queue's append lock: a wedged writer never pins one of the service's threads.
_PRUNE_LOCK_SECONDS = 1.0


def find_outbox_roots(environ=None) -> "list[tuple[Path, bool]]":
    """Every outbox root of this user here, each with whether it sits in a temp dir (LOCAL, NO_HOME, JOB: a name
    anyone could have made first, trusted only once `is_trusted_dir` says so): the default root, the home's (writes
    queued there before the outbox moved to local disk, D11), the $TMPDIR fallbacks, each job's own (Q1) and, for
    this machine's, the roots processes noted (a job's own $TMPDIR). `Journal.discover` reads their queues."""
    from ....foundation.outbox_root import get_job_outbox_roots, get_recorded_outbox_roots

    fallbacks = _fallback_roots(environ)
    place = get_outbox_place(environ)
    roots = [(place.root, place.placement not in (Placement.CONFIGURED, Placement.HOME))]
    home = get_home_outbox_root(environ)
    if home is not None and home != roots[0][0]:
        roots.append((home, False))
    roots += [(root, True) for root in fallbacks]
    try:
        roots += [(root, True) for root in get_job_outbox_roots(fallbacks)]
    except OSError:  # no home to look in
        pass
    if environ is None:
        roots += [(root, True) for root in get_recorded_outbox_roots()]
    return roots


def prune_every_rank_queue() -> int:
    """`prune_rank_queues` on every outbox root of this user here (`find_outbox_roots`), at most once per process
    per 10 minutes: how many went. A root is never pruned, even one named ``rank-N`` under another root."""
    global _rank_pruned_at
    if time.monotonic() - _rank_pruned_at < _RANK_PRUNE_EVERY_SECONDS:
        return 0
    _rank_pruned_at = time.monotonic()
    roots = find_outbox_roots()
    keep = {root for root, _ in roots}
    return sum(prune_rank_queues(root, keep=keep, must_be_trusted=untrusted) for root, untrusted in roots)


def prune_rank_queues(
    root: Path, *, keep: "set[Path] | frozenset[Path]" = frozenset(), must_be_trusted: bool = False,
    now: float | None = None,
) -> int:
    """Remove ``root``'s ``rank-*`` queues that hold nothing (`_is_rank_queue_done`) with their leases free: a queue
    named for its job (`_get_queue_name`) is left behind by every distributed job, and each one is a folder every
    outbox look of the Probe service reads (F11). Renamed away under its append lock first, as
    `prune_credential_queues` does. Never one in ``keep`` (an outbox root itself), nor, with ``must_be_trusted``
    (a root in a temp dir), one `is_trusted_dir` refuses. Returns how many went. Never raises."""
    moment = time.time() if now is None else now
    removed = 0
    try:
        children = sorted(root.iterdir())
    except OSError:
        return 0
    for path in children:
        if path.name.startswith(".pruned-rank-") and not path.is_symlink():  # a prune that died mid-way
            _settle_trash(path, root / path.name[len(".pruned-"):], is_queue_required=False)  # half deleted
            continue
        if not path.name.startswith("rank-") or path in keep or path.is_symlink():
            continue
        if must_be_trusted and not is_trusted_dir(path):
            continue
        if _is_rank_queue_done(path, moment):
            removed += _remove_queue(
                path, root / f".pruned-{path.name}-{os.getpid()}-{time.time_ns()}",
                is_spent=lambda queue: _is_rank_queue_spent(queue, time.time()), settle=_settle_trash,
            )
    return removed


def _is_rank_queue_done(path: Path, moment: float) -> bool:
    """The rank queue at ``path`` holds only what a spent queue holds, untouched for `RANK_QUEUE_IDLE_SECONDS`, and
    is spent (`_is_rank_queue_spent`). The cheap checks first: most queues of a busy root are young."""
    try:
        entries = _list_spent_entries(path)
        if entries is None or moment - max(p.stat().st_mtime for p in (path, *entries)) < RANK_QUEUE_IDLE_SECONDS:
            return False
    except (OSError, ValueError):
        return False
    return _is_rank_queue_spent(path, moment)


def _is_rank_queue_spent(path: Path, moment: float) -> bool:
    """Nothing queued in the rank queue at ``path`` nor its credential queues, nothing else in it, and its writers'
    records idle as long as they ask (`_get_idle_limit`). Checked again under the append lock just before the
    queue goes (the lock files the pruner opens touch the folder, so its own mtimes are not read here)."""
    try:
        from .row_log.row_log import list_damaged_files

        # `discarded/`-like: damaged row files are kept for a person, whom a message named their path.
        if _list_spent_entries(path) is None or not _queue_is_empty(path) or list_damaged_files(path):
            return False
        records = list((path / "producers").glob("*.json"))
        newest = max((record.stat().st_mtime for record in records), default=float("-inf"))
        limit = _get_idle_limit(records)
        # A token job's credential queues (#2035) go with it, each spent and its leases free.
        credentials = list((path / CREDENTIAL_NAMESPACE).iterdir()) if (path / CREDENTIAL_NAMESPACE).is_dir() else []
        if any(c.is_symlink() or not _is_rank_queue_spent(c, moment) or not _are_leases_free(c) for c in credentials):
            return False
    except (OSError, ValueError, AttributeError, TypeError):
        return False
    return limit is not None and moment - newest >= limit


def _are_leases_free(path: Path) -> bool:
    """No process holds the drain or worker lease of the queue at ``path`` (a lock file never made is free)."""
    for name in (".drain.lock", ".worker.lock"):
        try:
            handle = (path / name).open("r")
        except FileNotFoundError:
            continue
        with handle:
            try:
                oscompat.flock(handle.fileno(), oscompat.LOCK_EX | oscompat.LOCK_NB)
            except OSError:
                return False
            oscompat.flock(handle.fileno(), oscompat.LOCK_UN)
    return True


def _list_spent_entries(path: Path, *, is_queue_required: bool = True) -> "list[Path] | None":
    """The entries of the queue at ``path``, or None when it is not a Probe queue (no `status.json` nor `ops/`) or an
    entry is not what a spent queue holds (`_SPENT_QUEUE_ENTRIES`), is a symlink, or is a folder that must be empty
    and is not. Its credential namespace is judged queue by queue (`_is_rank_queue_spent`). Raises OSError."""
    entries = list(path.iterdir())
    if is_queue_required and not any(entry.name in ("status.json", "ops") for entry in entries):
        return None
    for entry in entries:
        if entry.is_symlink():
            return None
        if entry.name in _EMPTY_QUEUE_ENTRIES:
            if any(entry.iterdir()):
                return None
        elif entry.name not in _SPENT_QUEUE_ENTRIES and entry.name != CREDENTIAL_NAMESPACE:
            return None
    return entries


def _holds_nothing(path: Path, *, is_queue_required: bool = True) -> bool:
    """Nothing in the queue at ``path`` nor its credential queues but what a spent queue holds. False on any
    doubt."""
    try:
        if _list_spent_entries(path, is_queue_required=is_queue_required) is None or not _queue_is_empty(path):
            return False
        folder = path / CREDENTIAL_NAMESPACE
        return not folder.is_dir() or all(
            _holds_nothing(queue, is_queue_required=is_queue_required) for queue in folder.iterdir())
    except OSError:
        return False


def _settle_trash(trash: Path, home: Path, *, is_queue_required: bool = True) -> int:
    """Delete a rank queue renamed to ``trash`` once it still holds nothing: a writer that never takes the queue's
    append lock (a credential or receipt queue under it, a multipart upload) may have written in it between the
    check and the rename. One holding a write goes back to ``home``, or beside it under a ``rank-`` name every reader
    drains, never deleted. A died prune's leftover (``is_queue_required`` False) may be half deleted already. 1 when
    it went, else 0."""
    if _holds_nothing(trash, is_queue_required=is_queue_required):
        shutil.rmtree(trash, ignore_errors=True)
        return 1
    for target in (home, home.with_name(f"{home.name}.kept-{time.time_ns()}")):
        try:
            os.rename(trash, target)  # never over a folder its writer made again
            return 0
        except OSError:
            continue
    return 0


def _get_idle_limit(records: "list[Path]") -> float | None:
    """How long a rank queue must sit idle before it goes, from its writers' records: None to keep it for good
    (a named writer, whose sequence would restart, or one that recorded lost writes: `prune_producers` keeps those
    too)."""
    from .producers import _build_status_row, _is_short

    limit = RANK_QUEUE_IDLE_SECONDS
    for path in records:
        record = json.loads(path.read_text())
        if not isinstance(record, dict) or record.get("named") or record.get("gaps") or record.get("gap_count"):
            return None
        if record.get("state") != "closed" or _is_short(_build_status_row(record)):
            limit = OPEN_RANK_QUEUE_IDLE_SECONDS
    return limit


def _remove_queue(path: Path, trash: Path, *, is_spent=None, settle=None) -> int:
    """Delete the queue at ``path`` when its drain and worker leases are free, after renaming it to ``trash``
    under its append lock while it still reads spent (``is_spent``, default `_queue_is_empty`: a racing write
    lands in the folder its writer makes again); ``settle(trash, path)`` deletes it instead when given. 1 when it
    went, else 0."""
    handles = []
    try:
        for name in (".drain.lock", ".worker.lock"):
            handle = (path / name).open("a+")
            handles.append(handle)
            oscompat.flock(handle.fileno(), oscompat.LOCK_EX | oscompat.LOCK_NB)
        with file_lock(path / ".append.lock", timeout=_PRUNE_LOCK_SECONDS):
            if not (is_spent or _queue_is_empty)(path):
                return 0
            os.replace(path, trash)
    except (BlockingIOError, OSError):  # a busy lock (`AppendLockBusy`) too
        return 0
    finally:
        for handle in handles:
            handle.close()
    if settle is not None:
        return settle(trash, path)
    shutil.rmtree(trash, ignore_errors=True)
    return 1


class QueueDiscoveryMixin:
    """Part of Journal: its methods run with `self` the Journal; fold_parts() copies them into Journal."""

    # -- layout -------------------------------------------------------------
    def usable(self, *, should_check_lock_reach: bool = False) -> str | None:
        """None when this queue can take appends, else why it cannot (plan 1.5). Checked once,
        when a `Client` builds its journal, WITHOUT creating the queue (a read-only command must
        not leave an outbox behind): a file is created and `flock`-ed, then removed, in the
        nearest existing directory of the queue's path. A read-only or chmod-500 HOME, a volume
        out of inodes, or a filesystem without `flock` (ENOSYS: Lustre without ``-o flock``, some
        overlays) dropped EVERY write, a warning apiece. The lock is a fresh file's, never the
        queue's own, so a busy queue (another process appending) cannot read as unusable (Codex,
        round 2). ``should_check_lock_reach`` (the default root, which every host sharing the home finds): also
        unusable when its locks stop at this host (NFS ``nolock``, audit F13), so two hosts' senders could
        drain it at once."""
        import tempfile

        probe_dir = self.ops_dir
        try:
            # Inside: `exists` raises for a folder this process may not look into (EACCES, ESTALE; before Python 3.14).
            while not probe_dir.exists() and probe_dir.parent != probe_dir:
                probe_dir = probe_dir.parent
            with tempfile.TemporaryFile(dir=probe_dir, prefix=".probe-usable-") as handle:
                try:
                    oscompat.flock(handle.fileno(), oscompat.LOCK_EX | oscompat.LOCK_NB)
                    oscompat.flock(handle.fileno(), oscompat.LOCK_UN)
                except OSError as exc:
                    if exc.errno in _UNUSABLE_LOCK_ERRNOS:
                        return f"{probe_dir} does not support file locks ({exc.strerror or exc})"
        except OSError as exc:
            return f"{probe_dir} is not writable ({exc.strerror or exc})"
        if should_check_lock_reach:
            from ....foundation.os_backend.filesystems import are_locks_host_local, get_mount

            if are_locks_host_local(probe_dir):
                mount = get_mount(probe_dir)
                return (f"file locks on {probe_dir} ({mount.fstype if mount else 'network'} mount) do not reach "
                        "the other machines sharing it")
        return None

    @staticmethod
    def discover(environ=None) -> list[Path]:
        """Every outbox directory of this user here, each holding a queue: the default root, the home's (writes
        queued there before the outbox moved to local disk, D11), the trusted $TMPDIR fallbacks, each job's own
        (Q1), and their ``rank-*`` children (`find_root_queues`). Offline and per-credential queues are not roots."""
        found: list[Path] = []
        for root, untrusted_place in find_outbox_roots(environ):
            found += [queue for queue in find_root_queues(root, is_untrusted_place=untrusted_place)
                      if queue not in found]
        return found


def find_root_queues(root: Path, *, is_untrusted_place: bool = False) -> list[Path]:
    """``root`` and its ``rank-*`` children that hold a queue, never a symlink; with ``is_untrusted_place`` (a root in
    a temp dir) only `is_trusted_dir` ones. A folder that will not answer (EACCES, ESTALE, EIO: raised before
    Python 3.14) is left out, never the rest. Touches nothing outside ``root``."""
    candidates = [root]
    try:
        candidates += sorted(child for child in root.iterdir() if child.name.startswith("rank-"))
    except OSError:
        pass
    found = []
    for candidate in candidates:
        if is_untrusted_place and not is_trusted_dir(candidate):
            continue
        if os.path.islink(candidate):
            continue
        try:
            if (
                (candidate / "ops").is_dir()
                or (candidate / "status.json").exists()
                # Every write of it queued under a stamped credential (#2041): the directory
                # holds no queue of its own.
                or (candidate / CREDENTIAL_NAMESPACE).is_dir()
            ):
                found.append(candidate)
        except OSError:
            continue
    return found

from probe.sdk.delivery.journal.failures.discards import DiscardCounts, _holds_discards, _move_discards  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import CREDENTIAL_NAMESPACE, DELIVERY_NAMESPACE, _safe_component  # noqa: E402 -- pieces need each other; the front door loads this one first
