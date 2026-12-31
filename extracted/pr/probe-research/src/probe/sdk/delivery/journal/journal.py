"""Journal: the durable outbox, one ordered queue of op files for every deferred write.
Stores and never sends; layout, op schema and failure policy in DESIGN.md."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import re
import threading
from collections import Counter
from typing import TYPE_CHECKING, Any, Callable, ContextManager, TypeVar

from ....foundation.durable import removal
from ....foundation.os_backend import os_backend as oscompat
from ....foundation.compose.compose import fold_parts
from ....foundation.signal_safe import keep_handlers_out, log_on_caller
from .failures.failed_runs import FailedRunFinder
# scanning disabled: from .redaction import default_scrub, scrub_string, scrub_text
# scanning disabled: from .stamp_scrub import scrub_body, scrub_envelope, scrub_op


log = logging.getLogger(__name__)

_T = TypeVar("_T")

#: Queue folders this process made again after a write found them gone (`Journal._ensure_again`), by
#: `QueueKind`, not yet reported (`take_folder_rebuilds`).
_folder_rebuilds: Counter[str] = Counter()
_folder_rebuilds_lock = threading.Lock()


@keep_handlers_out
def take_folder_rebuilds() -> dict[str, int]:
    """The rebuilds counted since the last take, cleared: each goes on one `sdk.delivery.summary`
    (`queue_folder_remade_by_kind`), whichever of the process's clients reports first."""
    with _folder_rebuilds_lock:
        taken = dict(_folder_rebuilds)
        _folder_rebuilds.clear()
    return taken


def _reset_folder_rebuilds_after_fork() -> None:
    """A forked child's own lock and counts: a lock another thread held at the fork is never released in the
    child (its final summary would wait on it forever), and the parent's rebuilds are the parent's to report."""
    global _folder_rebuilds_lock
    _folder_rebuilds_lock = threading.Lock()
    _folder_rebuilds.clear()


if hasattr(os, "register_at_fork"):  # POSIX only
    os.register_at_fork(after_in_child=_reset_folder_rebuilds_after_fork)

#: Whether this process warned that its outbox sits on a network filesystem (once per process).
_has_warned_network_drive = False


def warn_if_on_network_drive(directory: Path) -> None:
    """Warn once per process when an outbox ``directory`` is on NFS, SMB, CephFS and the like: every
    `log()` takes a file lock there, a network round trip that can wait on other machines
    (PR #6098). The folder is kept. Never raises."""
    global _has_warned_network_drive
    if _has_warned_network_drive:
        return
    try:
        from ....foundation.os_backend.filesystems import get_network_fstype
        from ....foundation.safe_warn import safe_warn as _diagnostics

        fstype = get_network_fstype(directory)
        if fstype:
            # Set only here: a first client on a local disk must not silence a later one on NFS.
            _has_warned_network_drive = True
            _diagnostics.warn(
                f"probe: the outbox {directory} is on a network filesystem ({fstype}); every log() "
                "takes a file lock there, which can wait on other machines. Set PROBE_OUTBOX_DIR to "
                "a local disk. On Kubernetes: an emptyDir volume (a pod that is killed loses what is not "
                "sent yet), or a ReadWriteOnce block volume when nothing may be lost; never NFS, EFS or "
                "another ReadWriteMany volume."
            )
    except Exception:  # noqa: BLE001 -- a hint, never a failure
        pass


if TYPE_CHECKING:
    from probe.sdk.delivery.journal.failures.pause import PauseMixin
    from probe.sdk.delivery.journal.paths import QueueDiscoveryMixin
    from probe.sdk.delivery.journal.headroom import HeadroomMixin
    from probe.sdk.delivery.journal.receipts.receipts import ReceiptsMixin
    from probe.sdk.delivery.journal.receipts.index import ReceiptIndexMixin
    from probe.sdk.delivery.journal.append import AppendMixin
    from probe.sdk.delivery.journal.catalog_ops.catalog_ops import CatalogOpsMixin
    from probe.sdk.delivery.journal.uploads import UploadQueueMixin
    from probe.sdk.delivery.journal.waiting_room import WaitingRoomMixin
    from probe.sdk.delivery.journal.producers import ProducersMixin
    from probe.sdk.delivery.journal.failures.failures import FailuresMixin
    from probe.sdk.delivery.journal.failures.discards import DiscardsMixin
    from probe.sdk.delivery.journal.status_file import StatusFileMixin
    from probe.sdk.delivery.journal.run_ops import RunOpsMixin

    class _JournalParts(
        PauseMixin,
        QueueDiscoveryMixin,
        HeadroomMixin,
        ReceiptsMixin,
        ReceiptIndexMixin,
        AppendMixin,
        CatalogOpsMixin,
        UploadQueueMixin,
        WaitingRoomMixin,
        ProducersMixin,
        FailuresMixin,
        DiscardsMixin,
        StatusFileMixin,
        RunOpsMixin,
    ):
        """Journal's parts as bases, for editors and type checkers; at runtime fold_parts() copies them in."""
else:
    _JournalParts = object


class Journal(_JournalParts):
    def __init__(
        self,
        directory: str | Path | None = None,
        *,
        context: dict | None = None,
        attribution: str = "ambient",
        surface: str | None = None,
    ):
        # In full: the watch entry, the capture record and the service read it from folders of their own.
        self.dir = (Path(directory).expanduser() if directory else default_dir()).absolute()
        self.ops_dir = self.dir / "ops"
        self.failed_dir = self.dir / "failed"
        #: A big file's dead letters (`settle`), never the shared failed/, where an older release's retry would requeue one.
        self.multipart_failed_dir = self.dir / "multipart" / "failed"
        self.failed_run_finder = FailedRunFinder(self.failed_dir, self.multipart_failed_dir)
        self.blobs_dir = self.dir / "blobs"
        #: Uploads queued before their credential scan (see `promote_waiting`). No earlier
        #: release reads it, so an older drainer sharing this journal never picks up
        #: unscanned bytes.
        self.waiting_dir = self.dir / "waiting"
        #: Held by whoever is promoting (a promote-only worker or a drain's promotion pass), so
        #: a kick does not fork another promoter; separate from the drain lease an OLDER worker
        #: may hold.
        self.promote_lease = self.dir / ".promote.lock"
        self.status_file = self.dir / "status.json"
        self.paused_file = self.dir / "paused"
        self.append_lock = self.dir / ".append.lock"
        self.drain_lock = self.dir / ".drain.lock"
        #: Held shared by a run's close while it waits for the drain lock, so a
        #: pass gives the lock up at its next op (`_DrainHold`, #3618).
        self.drain_want = self.dir / ".drain.want"
        #: One flock per run slot, held while a pass sends that run's upload
        #: with the drain lock let go (`_DrainHold`, #3618).
        self.run_locks_dir = self.dir / ".run-locks"
        #: Present while a takeover barrier (SDK reliability 2.3) holds queued status ops aside in
        #: `failed/`: the cheap test telling every drain pass and new client whether to look for
        #: abandoned holds.
        self.holds_marker = self.dir / "takeover-holds"
        self.producers_dir = self.dir / "producers"
        #: default {"name", "base_url"} pin stamped onto appended ops.
        self.context = context
        if attribution not in ("ambient", "backfill"):
            raise ValueError("invalid outbox attribution")
        self.attribution = attribution
        #: The surface its writes are typed on (a `Surface`), stamped on each op and sent with it; None: none named.
        self.surface = surface
        self.receipt_enabled = self.dir.name == DELIVERY_NAMESPACE
        self.intents_dir = self.dir / "intents"
        self.receipts_dir = self.dir / "receipts"
        self.receipt_index = self.dir / "receipts-v1.sqlite3"
        self.correlation_locks = self.dir / "correlation-stripes"
        self.recovery_file = self.dir / ".recover"
        #: The longest a drainer may hold this writer's telemetry (seconds), below
        #: `PROBE_SEND_INTERVAL_SEC`: an explicit `drain_interval` / `PROBE_EXPORT_INTERVAL_SEC`
        #: (review of #3785, I18). None: the window alone decides.
        self.window_cap: float | None = None
        #: parity F4: set via register_producer; None = unstamped ops.
        self._producer_id: str | None = None
        #: A context each op is queued inside (`_append`; a retry of the same op enters it again), which never
        #: raises: a tokenless Ray worker's note of what it leaves on this machine (`offline.worker_token`, E9).
        self.append_watch: Callable[[dict], ContextManager[Any]] | None = None
        #: Called under the append lock before each write is queued, never raising: a credential queue's writer keeps
        #: the key the write goes out with on disk while the queue holds it (`outbox/kept_key`, plan D6.2).
        self.key_keeper: Callable[[], None] | None = None
        #: Called with (this journal, each op as it is built, the run it writes), never raising: a run-token writer's
        #: op carries its uploader slot (D19b).
        self.uploader_slot: Callable[[Any, dict, str | None], None] | None = None
        #: Called with each new op's path; raises when nothing new may be queued for this client's key (`Delivery.refuse_read_only_seat`).
        self.refuse_new_op: Callable[[str | None], None] | None = None
        self._producer_role: str | None = None
        #: Backpressure state for `_append_headroom`: the pending count last seen in status.json, re-read
        #: before any refusal (a count read once refused every write: plan 0.1, DESIGN.md).
        self._pending_estimate: int | None = None
        self._recounted_at = float("-inf")
        #: Until when (monotonic) a bounded wait for the append lock is short: the last one gave up
        #: (`_lock_append_bounded`, PR #6098).
        self._append_lock_busy_until = float("-inf")
        self._appends_since_statvfs = _STATVFS_EVERY
        self._last_free_ok = True
        self._headroom_warned = False
        #: The queue's sequence high-water mark, taken once per Journal before its first
        #: sequence (see `_op_filename`); None until then, and again once applied.
        self._seq_floor: int | None = None
        self._seq_recovered = False
        #: (highest sequence, how many ops, estimated) this producer still had queued when its record was found
        #: gone (`_ensure_again`); its next sequence goes above them (`_take_next_sequence_locked`).
        self._sequence_floor: tuple[int, int, bool] | None = None
        #: The highest producer sequence this Journal took (`_take_next_sequence_locked`), in memory: a floor that
        #: costs no read when the scan for one runs out of time (`_find_sequence_floor`).
        #: A number given back (`_unstamp_producer_locked`) stays counted: at most one skipped, never one reused.
        self._sequence_taken = 0
        #: The sibling namespace's pending count, re-read with the free-space
        #: sample rather than on every append (plan 1.3); `None` = not yet read.
        self._sibling_pending: int | None = None
        self._appends_since_sibling = 0
        #: This queue's op-count ceiling: None is `MAX_PENDING_OPS`, 0 is none. An OFFLINE run's
        #: queue (plan 2.12) sets 0: nothing drains it until `probe sync`, so a ceiling meant to
        #: catch a stalled drainer would drop every point after the 500,000th and the close with
        #: them. The free-space floor still applies.
        self.op_ceiling: int | None = None

    @classmethod
    def for_receipts(cls, directory=None, *, context=None, attribution="backfill", surface=None) -> Journal:
        """New operations live outside every pre-receipt worker's ops directory."""
        base = Path(directory).expanduser() if directory else default_dir()
        if base.name != DELIVERY_NAMESPACE:
            base = base / DELIVERY_NAMESPACE
        return cls(base, context=context, attribution=attribution, surface=surface)

    def get_receipt_queue(self) -> Journal:
        """This queue's receipt namespace (`for_receipts`), whose writes keep this queue's key as its own do
        (`key_keeper`, plan D6.2): every receipt write of a credential queue goes through here."""
        queue = self.for_receipts(self.dir, context=self.context, attribution=self.attribution, surface=self.surface)
        queue.key_keeper = self.key_keeper
        queue.uploader_slot = self.uploader_slot  # its writes hold the same uploader slot (D19b)
        queue.refuse_new_op = self.refuse_new_op
        return queue

    def _check_new_op(self, path: str | None, *, is_imported: bool) -> None:
        """Raises when nothing new may be queued (`refuse_new_op`); the old spool's writes came before, and stay."""
        if self.refuse_new_op is not None and not is_imported:
            self.refuse_new_op(path)

    @classmethod
    def for_credential(
        cls, directory=None, fingerprint: str = "", *, context=None, attribution="ambient", surface=None
    ) -> Journal:
        """The queue of one credential (see `CREDENTIAL_NAMESPACE`)."""
        base = Path(directory).expanduser() if directory else default_dir()
        if not fingerprint or not re.fullmatch(r"[0-9a-f]{16}", fingerprint):
            raise ValueError("a credential queue needs a 16-hex fingerprint")
        return cls(base / CREDENTIAL_NAMESPACE / fingerprint, context=context, attribution=attribution, surface=surface)

    @property
    def outbox_root(self) -> Path:
        """The outbox directory this queue lives in (itself, for the root)."""
        path = self.dir
        if path.name == DELIVERY_NAMESPACE:
            path = path.parent
        if path.parent.name == CREDENTIAL_NAMESPACE:
            path = path.parent.parent
        return path

    def namespaces(self) -> list[Journal]:
        """This queue and the queues under it, each once: the root, its receipt namespace, and
        every credential queue with its own receipt namespace."""
        if self.receipt_enabled:
            return [self]
        out = [self]
        child = self.for_receipts(self.dir, context=self.context, attribution=self.attribution, surface=self.surface)
        if child.dir.exists():
            out.append(child)
        if self.dir.parent.name != CREDENTIAL_NAMESPACE:
            for path in _credential_queue_dirs(self.dir):
                queue = Journal(path, context=self.context, attribution=self.attribution, surface=self.surface)
                out.append(queue)
                receipts = self.for_receipts(path, context=self.context, attribution=self.attribution, surface=self.surface)
                if receipts.dir.exists():
                    out.append(receipts)
        return out

    def _ensure(self) -> None:
        # Once per Journal, not per append: this ran 4 mkdir + 4 chmod on EVERY write; chmod is a
        # SETATTR write RPC on NFS, not a cached stat, so on a shared $HOME it was eight round
        # trips per metric point. A folder deleted underneath us (a tmp reaper, our own
        # `prune_credential_queues`) fails the write that needs it; that write calls `_ensure_again`
        # and retries once (`_retry_if_folder_gone`, `_append`'s retry).
        if getattr(self, "_is_layout_ready", False):
            return
        self._ensure_layout()

    def _get_layout(self) -> tuple[Path, ...]:
        """The folders every queue has, made by `_ensure_layout`."""
        return (self.dir, self.ops_dir, self.failed_dir, self.blobs_dir, self.waiting_dir, self.producers_dir)

    def _ensure_again(self) -> None:
        """Make this queue's folders again after a write failed on one gone: the single owner of "the queue
        folders exist" once `_ensure` cached it. Never after `probe uninstall`: a fresh look at the watched
        folder (`was_removed` alone is a cache, blind to an uninstall mid-write) raises what
        `_refuse_after_removal` raises. A producer whose record went with the folder keeps its line above
        the ops it still has queued. A folder made again is counted (`take_folder_rebuilds`)."""
        _refuse_after_removal(watched=removal.get_watched_folder())
        missing = [folder for folder in self._get_layout() if not folder.is_dir()]
        self._is_layout_ready = False
        self._ensure_layout()
        if missing:
            with _folder_rebuilds_lock:
                _folder_rebuilds[str(get_queue_kind(self.dir))] += 1
        producer_id = self._producer_id
        if producer_id is not None and not self._producer_file(producer_id).exists():
            self._sequence_floor = self._find_sequence_floor(producer_id)

    def _is_inside(self, filename: object) -> bool:
        """``filename`` (an OSError's) lies inside this queue: never a missing source file elsewhere."""
        if not isinstance(filename, (str, bytes, os.PathLike)):
            return False
        path = os.path.abspath(os.fsdecode(filename))
        return path.startswith(os.path.abspath(self.dir) + os.sep)

    def _retry_if_folder_gone(self, step: Callable[[], _T]) -> _T:
        """``step()``, run once more after `_ensure_again` when it failed on a path inside this queue
        that is gone: every queue writer's one retry, at its failing step."""
        try:
            return step()
        except FileNotFoundError as exc:
            if not self._is_inside(exc.filename):
                raise
            self._ensure_again()
        return step()

    def _ensure_layout(self) -> None:
        for directory in self._get_layout():
            directory.mkdir(parents=True, exist_ok=True, mode=0o700)
            # mkdir mode is masked by umask; queue contents are research data, so re-assert (codex
            # finding: primitives default to umask).
            try:
                os.chmod(directory, 0o700)
            except OSError:
                pass
        self._is_layout_ready = True
        if not getattr(self, "_spool_checked", False):
            # One-time fold of a surviving pre-journal spool (T1-C). Two stats when there is
            # nothing to import. ONLY the default journal auto-imports: a custom/temporary journal
            # directory must never steal (and delete) the machine's global spool (codex).
            self._spool_checked = True
            if self.dir == default_dir():
                try:
                    self.import_spool()
                except Exception:  # noqa: BLE001 -- legacy debris must not block a write
                    pass

    # -- reads --------------------------------------------------------------
    @staticmethod
    def _read_dir(directory: Path) -> list[tuple[Path, dict]]:
        if not directory.exists():
            return []
        out: list[tuple[Path, dict]] = []
        for path in sorted(directory.iterdir()):
            if not path.name.endswith(".json"):
                continue
            try:
                out.append((path, json.loads(path.read_text())))
            except (OSError, ValueError):  # ValueError: a torn file, JSON or not UTF-8 at all
                continue
        return out

    def pending(self) -> list[tuple[Path, dict]]:
        return self._read_dir(self.ops_dir)

    def failed(self) -> list[tuple[Path, dict]]:
        return self._read_dir(self.failed_dir)

    def load_op_files(self) -> dict[str, tuple[str, str]]:
        """{op id: (folder, file name)} of `ops/` and `failed/` (`<seq>-<time>-<op id>.json`), one listing each;
        `ops/` wins. For a caller looking up many ops at once (`awaited._get_standing`, #6959 review 10)."""
        index: dict[str, tuple[str, str]] = {}
        for folder in ("failed", "ops"):
            try:
                names = os.listdir(self.dir / folder)
            except OSError:
                continue
            index.update({name[:-5].split("-", 2)[-1]: (folder, name) for name in names if name.endswith(".json")})
        return index

    def outbox_queues(self) -> "list[Journal]":
        """Every queue of the outbox this one belongs to: the root, its receipt
        namespace, and each credential queue (#2035) with its own."""
        root = Journal(self.outbox_root, context=self.context, attribution=self.attribution, surface=self.surface)
        return root.namespaces()

    def worker_alive(self) -> bool:
        """Whether a worker holds this queue's lease right now (non-blocking)."""
        try:
            handle = (self.dir / ".worker.lock").open("a+")
        except OSError:
            return False
        try:
            oscompat.flock(handle.fileno(), oscompat.LOCK_EX | oscompat.LOCK_NB)
        except (BlockingIOError, OSError):
            return True
        else:
            oscompat.flock(handle.fileno(), oscompat.LOCK_UN)
            return False
        finally:
            handle.close()
from probe.sdk.delivery.journal.headroom import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    _STATVFS_EVERY,
)
from probe.sdk.delivery.journal.paths import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    _credential_queue_dirs,
    default_dir,
    get_queue_kind,
)
from probe.sdk.delivery.journal.append import _refuse_after_removal  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    CREDENTIAL_NAMESPACE,
    DELIVERY_NAMESPACE,
)
from probe.sdk.delivery.journal.failures.pause import PauseMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.paths import QueueDiscoveryMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.headroom import HeadroomMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.receipts.receipts import ReceiptsMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.receipts.index import ReceiptIndexMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.append import AppendMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.catalog_ops.catalog_ops import CatalogOpsMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.uploads import UploadQueueMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.waiting_room import WaitingRoomMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.producers import ProducersMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.failures import FailuresMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.discards import DiscardsMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.status_file import StatusFileMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.run_ops import RunOpsMixin  # noqa: E402 -- pieces need each other; the front door loads this one first

# Journal's parts read it back at import time, so they load after it and are folded in here.
fold_parts(
    Journal,
    PauseMixin,
    QueueDiscoveryMixin,
    HeadroomMixin,
    ReceiptsMixin,
    ReceiptIndexMixin,
    AppendMixin,
    CatalogOpsMixin,
    UploadQueueMixin,
    WaitingRoomMixin,
    ProducersMixin,
    FailuresMixin,
    DiscardsMixin,
    StatusFileMixin,
    RunOpsMixin,
)

#: These take the queue's lock files, or locks its threads take: on the main thread they run where no signal handler can
#: come in, for one that logs would wait for the lock the frame it interrupted holds (DESIGN.md).
for _name in ("append_http", "append_upload", "_append", "append_note_change", "append_tag_change",
              "append_catalog_manifest", "append_catalog_host", "append_diagnostic_bundle", "release_held_writes",
              "register_producer", "seal_producer", "note_capture_gap", "promote_waiting", "promote_for_close",
              "write_status"):  # fmt: skip
    setattr(Journal, _name, keep_handlers_out(getattr(Journal, _name)))

#: What these methods, and a drain run in this process, log: the thread that waits for them writes it.
log_on_caller(__name__, "probe.outbox", "probe.sdk.delivery.outbox.stall.stall", "probe.foundation.service_api.handoff",
              "probe.foundation.credential_http.credential_http", "httpx", "httpcore.connection", "httpcore.http11",
              "httpcore.http2", "httpcore.proxy")  # fmt: skip
