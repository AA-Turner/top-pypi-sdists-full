"""where queues live: the outbox root, the per-rank queue, the private $TMPDIR fallback, and per-credential queues and their pruning."""

from __future__ import annotations

import errno as errno_module
import os
from pathlib import Path
import re
import shutil
import time

from ....foundation.os_backend import os_backend as oscompat
from ....foundation.durable.durable import file_lock
from ....foundation.process_rank import OPENMPI, SLURM, TORCH, read_env_text, read_rank_text
from ....foundation.outbox_root.outbox_root import (
    _get_uid,
    ensure_private_fallback_root,
    get_fallback_bases,
    get_fallback_root,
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


def default_dir(environ=None) -> Path:
    """This process's queue: the root, or its ``rank-*`` child in a distributed job.
    ``environ``: another process's variables, as `default_root` takes them.

    An explicit ``PROBE_OUTBOX_DIR`` is the ROOT too. It is exported once for a whole job (the
    reliability plan's rollout note tells a cluster to set it), so returning it as is put every
    rank of every node on one ``.append.lock``: on an NFS home a cross-client lock the kernel
    polls with backoff, which held each ``log()`` up to ~30 s (agent/tests/environments/nfs_home)."""
    root = default_root(environ)
    suffix = _rank_suffix(environ)
    return root / suffix if suffix else root


def fallback_dir() -> Path:
    suffix = _rank_suffix()
    root = private_fallback_root()
    return root / suffix if suffix else root


def _fallback_roots(environ=None) -> list[Path]:
    """Every fallback root of this user that is an `is_trusted_dir` one (the fixed name, and any
    `mkdtemp` one a process had to take), in each of `get_fallback_bases` ($TMPDIR, then the runtime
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
    # `multipart/*` (plan (g)): a queue holding only an upload in progress (its op, staged
    # bytes) is not empty and must never be pruned. `discarded/`: writes someone set aside are
    # kept, not deleted with the folder (`relocate_discards` moves them to the root first).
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


#: How many discards one `prune_credential_queues` moves to the root at most.
_PRUNE_MOVE_LIMIT = 1000
#: A credential queue left empty this long is removed (`prune_credential_queues`).
CREDENTIAL_QUEUE_IDLE_SECONDS = 3600.0
_last_prune = float("-inf")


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
        if time.time() - newest < idle_seconds or not _queue_is_empty(path):
            continue
        handles = []
        try:
            for name in (".drain.lock", ".worker.lock"):
                handle = (path / name).open("a+")
                handles.append(handle)
                oscompat.flock(handle.fileno(), oscompat.LOCK_EX | oscompat.LOCK_NB)
            trash = path.parent / f".pruned-{path.name}-{os.getpid()}-{time.time_ns()}"
            with file_lock(path / ".append.lock"):
                if not _queue_is_empty(path):
                    continue
                os.replace(path, trash)
            shutil.rmtree(trash, ignore_errors=True)
            removed += 1
        except (BlockingIOError, OSError):
            continue
        finally:
            for handle in handles:
                handle.close()
    return removed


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
        while not probe_dir.exists() and probe_dir.parent != probe_dir:
            probe_dir = probe_dir.parent
        try:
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
        """Every outbox directory of this user here, each holding a queue: the default root, the trusted
        $TMPDIR fallback and their ``rank-*`` children. Offline and per-credential queues are not roots."""
        found: list[Path] = []
        roots = [(default_root(environ), False)] + [(root, True) for root in _fallback_roots(environ)]
        for root, untrusted_place in roots:
            candidates = [root]
            try:
                candidates += sorted(
                    child for child in root.iterdir() if child.name.startswith("rank-")
                )
            except OSError:
                pass
            for candidate in candidates:
                if candidate in found:
                    continue
                if untrusted_place and not is_trusted_dir(candidate):
                    continue
                if os.path.islink(candidate):
                    continue
                if (
                    (candidate / "ops").is_dir()
                    or (candidate / "status.json").exists()
                    # Every write of it queued under a stamped credential (#2041): the directory
                    # holds no queue of its own.
                    or (candidate / CREDENTIAL_NAMESPACE).is_dir()
                ):
                    found.append(candidate)
        return found

from probe.sdk.delivery.journal.failures.discards import DiscardCounts, _holds_discards, _move_discards  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import CREDENTIAL_NAMESPACE, DELIVERY_NAMESPACE, _safe_component  # noqa: E402 -- pieces need each other; the front door loads this one first
