"""UploadsMixin, Run's methods: choose how a file uploads -- multipart, queued in the outbox, or
now -- and record a refused upload as a pointer row."""

from __future__ import annotations
import contextlib
import contextvars
import os
import socket
import time
from collections.abc import Iterator
from typing import Any

from ....foundation.safe_warn import safe_warn as _diagnostics
from ... import errors
from ...secret_gate import (
    CredentialBlocked,
    freeze_upload,
    original_upload_path)
from ...keep_secrets import WITHHELD_PATH, should_withhold_path
from ...artifact.storage_handlers import multipart as _multipart
from ...artifact.storage_handlers import r2 as _upload_many
from ...artifact.filetype import kind_to_send, name_with_extension
from ...artifact.hashing import fingerprint, local_file_uri, reference_fields
from ...artifact.kept_coordinates import get_journal_dir, note_kept_coordinates
from ....models import (
    ArtifactCreate,
    UploadRequest)
from ..losses import LossKind


#: (run id, file name) already warned in this process that an older queued version is skipped (`_warn_if_replacing`).
_REPLACE_WARNED: set = set()


def _env_async_uploads(*, default: bool) -> bool:
    """`PROBE_ASYNC_UPLOADS` as a tri-state, mirroring `PROBE_ASYNC`.

    A separate knob from write mode on purpose: queueing a metric batch costs
    a few hundred bytes, queueing a checkpoint costs a copy of the checkpoint.
    Someone may reasonably want one and not the other.
    """
    raw = (os.environ.get("PROBE_ASYNC_UPLOADS") or "").strip().lower()
    if not raw:
        return default
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    _diagnostics.warn(f"ignoring unrecognised PROBE_ASYNC_UPLOADS={raw!r}; expected on or off")
    return default

#: Returned by `_maybe_queue_upload` when the upload was NOT queued and the
#: caller must fall through to the synchronous path. Distinct from None, which
#: is a legitimate "queued, no row yet" answer.
_NOT_QUEUED = object()
#: The server's 422 detail when a presign cites an event it has not stored yet (`app/files/artifacts/uploads/anchors/run.py`).
EVENT_NOT_FOUND = "timeline_event_id not found for this run"
#: Seconds between the retries of such a presign (7.75 s in all): long enough for a queued event another drain is
#: sending, or a backed-off lane's next try, to land; a file is lost only after the last one.
EVENT_PRESIGN_RETRY_DELAYS = (0.25, 0.5, 1.0, 2.0, 4.0)
#: The `run.losses` line for a file the team's storage refused (402: over its cap, or locked; D21).
WAITING_FOR_STORAGE = ("waiting for storage: the team's storage is full or locked; kept in the outbox, which sends "
                       "them once there is room")
#: `_uploads_warned`'s key for a file whose confirm got no answer and that nothing could queue.
MAY_BE_STORED = "may be stored"
#: `_uploads_warned`'s key for a queued file whose event nothing queued will send (U3).
EVENT_NEVER_SENT = "event never sent"
#: Names of uploads that ended as a pointer row (neither stored nor queued) while `collect_unstored` listens.
_UNSTORED: contextvars.ContextVar[list[str] | None] = contextvars.ContextVar("probe_unstored_uploads", default=None)


@contextlib.contextmanager
def collect_unstored() -> Iterator[list[str]]:
    """The names of the uploads in this block whose bytes were neither stored nor queued: a caller that owns the
    only copy (a sample bundle, a spilled text) keeps it then. `log_artifact` answers None for both a queued upload
    and a journaled pointer row, so its result cannot tell them apart."""
    names: list[str] = []
    token = _UNSTORED.set(names)
    try:
        yield names
    finally:
        _UNSTORED.reset(token)


def queue_staged_file(run: Any, name: str, path: str, *, kind: str, content_type: str | None = None,
                      step_index: int | None = None, meta: dict | None = None) -> bool:
    """A strict caller's file whose send Probe did not answer (`resend_rule.is_queueable`; outbox T9.10, B18 and
    A20): its bytes copied into the outbox and its upload queued on ``run``. True once the outbox holds the copy;
    False when nothing was queued. Never a pointer row: the caller raises as a strict send does."""
    try:
        if not os.path.isfile(path):
            return False
        meta = {**run._write_marks(path), **(meta or {})}  # as `log_artifact` stamps them
    except OSError:
        return False
    return run._queue_staged_upload(name_with_extension(name, path), path, kind=kind, content_type=content_type,
                                    timeline_event_id=None, step_index=step_index, meta=meta)


class UploadsMixin:
    """Part of Run: its methods run with `self` the Run; compose() folds them into Run."""

    def _maybe_multipart(
        self,
        name: str,
        path: str,
        *,
        kind: str,
        content_type: str | None,
        timeline_event_id: str | None,
        step_index: int | None,
        meta: dict,
        strict: bool,
        sync: bool | None,
        refused: Any,
        coords: dict[str, Any] | None = None,
        labels: dict[str, Any] | None = None,
    ):
        """An artifact over 64 MiB, in parts (plan item (g), `sdk/artifact/storage_handlers/multipart/multipart.py`).

        Returns ``_NOT_QUEUED`` when this server or this run cannot take one
        (the caller then refuses it as before: a warning and a reference row);
        None once it is staged and queued -- the call returns at once and the
        outbox sends it in the background, in a lane of its own; or the
        server's answer after a synchronous upload (``sync=True``, ``strict`` --
        which a fail-closed client (``fail_open=False``) is by default -- or a
        client with no queue), which blocks for the whole transfer. A deferred
        run's file is queued (None) even then: its run has no id to send to yet,
        so ``sync`` and ``strict`` get no row back (#6897 R4).

        An offline run (plan 2.12) keeps the pointer: its client answers no for
        the feature, as `probe sync` sends no parts, and D12's over-64-MiB rule
        holds. A deferred run's (T9.8) answers yes: its queue is the outbox, whose
        drain asks the server before the first part, as A3 does. A client under
        ``PROBE_ARTIFACT_OPAQUE_POLICY=block`` keeps the pointer too.
        """
        client = self._client
        from ... import secret_gate as _gate

        if _gate.strict_policy():
            # `PROBE_ARTIFACT_OPAQUE_POLICY=block`: this user asked for nothing
            # that cannot be inspected to leave the machine, and a multipart
            # upload's bytes are stored before anything reads them.
            return _NOT_QUEUED
        from ...delivery.sender.resend_rule import is_queueable

        try:
            supported = client.supports_feature(_multipart.FEATURE) is True
        except Exception as exc:  # noqa: BLE001 -- unknown is not advertised
            # Probe did not answer (outbox T9.10, A3): queue it unless the caller wants a raise or the row in hand.
            # The op asks again at send time and records the reference row only on a server known to lack it.
            if strict or not is_queueable(exc):
                return _NOT_QUEUED
            if not _multipart.can_queue_multipart():
                # A jailed daemon child's outbox drops `multipart/` ops on exit: a queued op would lose the bytes
                # unsaid, so this is refused as any failed upload is (a warning and a pointer row), never raised.
                return refused(f"Artifact upload refused: Probe did not answer, and this process cannot queue "
                               f"an upload in parts ({exc})")
            return self._queue_multipart(path, fields=self._get_multipart_fields(
                name, path, kind=kind, content_type=content_type, timeline_event_id=timeline_event_id, step_index=step_index,
                meta=meta, coords=coords, labels=labels), refused=refused)
        if not supported:
            # Only a server that ADVERTISES `artifact_multipart` gets one --
            # prod ships the doors off (501, not declared) until its verifier
            # runs: the gate refuses the size, and 0.7's warning and
            # reference row stand.
            return _NOT_QUEUED
        fields = self._get_multipart_fields(
            name, path, kind=kind, content_type=content_type, timeline_event_id=timeline_event_id, step_index=step_index, meta=meta,
            coords=coords, labels=labels)
        # A deferred run's own transport sends nothing, so its file always queues, `sync=True` or strict: sending
        # now could only fail, with an offline run's message (#6897 R4).
        deferred = getattr(client, "deferred_drainer", None) is not None
        queue = os.path.isfile(path) and _multipart.can_queue_multipart() and (deferred or (
            sync is not True
            and not strict
            and getattr(client, "async_writes", False)
            and (sync is not None or _env_async_uploads(default=True))
        ))
        if queue:
            return self._queue_multipart(path, fields=fields, refused=refused)
        try:
            return _multipart.upload_now(client, **fields)
        except errors.RosError as exc:
            if strict:
                raise
            if is_queueable(exc) and _multipart.can_queue_multipart():
                return self._queue_multipart(path, fields=fields, refused=refused)  # A3: never a pointer for a blip
            return refused(f"Artifact upload refused: the multipart upload failed ({exc})")
        except (OSError, _multipart.StageRefused) as exc:
            if strict:
                raise
            return refused(f"Artifact upload refused: {exc}")

    def _get_multipart_fields(self, name: str, path: str, *, kind: str, content_type: str | None,
                              timeline_event_id: str | None, step_index: int | None, meta: dict,
                              coords: dict[str, Any] | None = None, labels: dict[str, Any] | None = None) -> dict:
        """`_multipart.build_op`'s and `upload_now`'s fields for this run's file (its coordinate too, #35)."""
        return {"run_id": self.id, "name": name, "src": path, "kind": kind_to_send(kind), "content_type": content_type,
                "meta": meta or None, "timeline_event_id": timeline_event_id, "step_index": step_index, "coords": coords or None,
                "labels": labels or None}

    def _queue_multipart(self, path: str, *, fields: dict, refused: Any):
        """Stage the file and queue its `multipart_upload` op: None once queued, else ``refused``'s row."""
        client = self._client
        journal = client.journal
        try:
            if not os.path.isfile(path):
                return refused("Artifact upload refused: upload source must be a regular file")
            op = _multipart.build_op(journal, **fields)
        except _multipart.StageRefused as refusal:
            return refused(f"Artifact upload refused: {refusal}")
        except OSError as exc:
            return refused(f"Artifact upload refused: it could not be staged ({exc.strerror})")
        producer_id = getattr(journal, "_producer_id", None)
        if producer_id:
            op["queued_by"] = producer_id  # whose it is: a tokenless Ray worker's note counts its own (E9)
        watch = getattr(journal, "append_watch", None)
        try:
            with watch(op) if watch is not None else contextlib.nullcontext():
                _multipart.enqueue(journal, op)
        except Exception as exc:  # noqa: BLE001 -- a full outbox is not the loop's problem
            _multipart.release_staged(op["multipart"])
            return refused(f"Artifact upload refused: the outbox could not take it ({exc})")
        self._multipart_ops = [*getattr(self, "_multipart_ops", []), op["op_id"]]
        self._warn_if_replacing(journal, op)
        client._after_enqueue()
        return None

    def _warn_if_replacing(self, journal: Any, op: dict) -> None:
        """Newest wins (D1): this log queues a newer version while an older one's bytes changed in place, so that
        older one is skipped. Said here, in the caller's process, once per (run, name) per process (E8)."""
        key = (self.id, (op.get("upload") or {}).get("name"))
        if key in _REPLACE_WARNED:
            return  # said already: no read of every queued version (review N4)
        try:
            message = _multipart.get_replace_warning(journal, op)
        except Exception:  # noqa: BLE001 -- a warning, never a failed log
            return
        if message:
            _REPLACE_WARNED.add(key)
            _diagnostics.warn(message, stacklevel=_diagnostics.get_user_stacklevel())  # the user's log_artifact line

    def _multipart_still_uploading(self) -> list[str]:
        """This run's multipart uploads still queued (plan (g)), by op id."""
        ops = getattr(self, "_multipart_ops", None)
        journal = getattr(self._client, "journal", None) if ops else None
        if not ops or journal is None:
            return []
        try:
            return _multipart.still_uploading(journal, ops)
        except Exception:  # noqa: BLE001 -- a count for a message
            return []

    def _maybe_queue_upload(
        self,
        name: str,
        path: str,
        *,
        kind: str,
        content_type: str | None,
        timeline_event_id: str | None,
        step_index: int | None,
        meta: dict,
        strict: bool | None,
        sync: bool | None,
        verbatim: bool = False,
        coords: dict[str, Any] | None = None,
        labels: dict[str, Any] | None = None,
    ):
        """Queue an artifact upload, or return ``_NOT_QUEUED`` to upload now.

        STAGED-OR-SYNCHRONOUS. The queue is taken only when the outbox actually
        snapshots the bytes. `append_upload` would otherwise degrade to an
        UNSTAGED op that references the live file, which is right at a command
        line and wrong beside a training loop: checkpoint rotation -- write
        ckpt-1000, delete ckpt-900 -- is the normal shape of this workload, and
        an unstaged op whose source rotated either dead-letters or, above the
        inline-hash threshold, uploads different bytes under the caller's name.
        Falling back to the synchronous upload costs latency; the alternative
        costs correctness.

        Synchronous, always, when: the caller said so, `strict` demands a loud
        failure and a real row, the client is not async at all, or the file is
        not a regular file (a FIFO would block the snapshot forever, the guard
        `probe artifact add --async` already carries).
        """
        client = self._client
        if sync is True or not getattr(client, "async_writes", False):
            return _NOT_QUEUED
        if sync is None and not _env_async_uploads(default=True):
            return _NOT_QUEUED
        strict_resolved = (not client.fail_open) if strict is None else strict
        if strict_resolved:
            # strict means "raise, and hand back the row" -- neither of which a
            # queued write can do. Same resolution order as Client.write.
            return _NOT_QUEUED
        try:
            if not os.path.isfile(path):
                return _NOT_QUEUED
        except OSError:
            return _NOT_QUEUED
        is_staged = self._queue_staged_upload(
            name, path, kind=kind, content_type=content_type, timeline_event_id=timeline_event_id, step_index=step_index, meta=meta,
            is_verbatim=verbatim, coords=coords, labels=labels,
        )
        # None, deliberately: the SDK-wide "this was journaled" answer. A
        # receipt-shaped dict would be worse than nothing here -- harbor reads
        # `is_reference` off the returned row to decide whether bytes landed,
        # so a dict missing that key would mark the capture confirmed with no
        # artifact id. None degrades pessimistically, which is correct.
        return None if is_staged else _NOT_QUEUED

    def _queue_staged_upload(
        self,
        name: str,
        path: str,
        *,
        kind: str,
        content_type: str | None,
        timeline_event_id: str | None,
        step_index: int | None,
        meta: dict,
        is_verbatim: bool = False,
        coords: dict[str, Any] | None = None,
        labels: dict[str, Any] | None = None,
    ) -> bool:
        """Copy the file into the outbox and queue its upload; True once the outbox holds its own copy (False:
        nothing was queued: upload it now, or record it). ``coords``/``labels`` ride the op to its presign."""
        client = self._client
        try:
            from ...delivery.journal.headroom import INLINE_HASH_MAX_BYTES

            # `require_staged` asks and appends in ONE step. This used to be a
            # separate "is there headroom?" pre-check followed by an append,
            # which is check-then-act: the same free-space measurement is redone
            # inside `append_upload`, and between the two another writer on this
            # journal -- a neighbouring agent session, or this very training loop
            # writing the next checkpoint -- can take the headroom. The pre-check
            # then says yes, the append degrades to an UNSTAGED op referencing
            # the live file, and nothing reads the receipt that says so. That op
            # is precisely what the staged-or-synchronous rule exists to prevent.
            #
            # Atomic collapses the window: either the bytes are snapshotted, or
            # no op was written and we upload below.
            queued = client.journal.append_upload(
                anchor="run",
                anchor_id=self.id,
                name=name,
                src_path=path,
                inline_hash=os.path.getsize(path) <= INLINE_HASH_MAX_BYTES,
                content_type=content_type,
                kind=kind_to_send(kind),
                meta=meta or None,
                timeline_event_id=timeline_event_id,
                step_index=step_index,
                run_ref=self.id,
                require_staged=True,
                # The credential scan runs later, off this thread: the file is
                # copied into the waiting room and a promoter (the detached
                # worker, a barrier, this process at exit) scans, redacts and
                # fingerprints the copy before it can become an op.
                defer_scan=True,
                verbatim=is_verbatim,
                coords=coords or None,
                labels=labels or None,
            )
        except Exception:  # noqa: BLE001 -- a queue that cannot take it is not
            return False  # a reason to lose the artifact; upload it now
        if not queued.get("staged"):
            # Refused for want of headroom, and nothing was appended. Upload it
            # now, while the source is still the only copy we are sure of.
            return False
        if queued.get("waiting"):
            client._promote_waiting_at_exit(self.id)
        client._after_enqueue()
        return True

    def _record_refused_upload(
        self,
        name: str,
        path: str,
        reason: str,
        *,
        kind: str,
        content_type: str | None,
        timeline_event_id: str | None,
        step_index: int | None,
        meta: dict,
        coords: dict[str, Any] | None,
        labels: dict[str, Any] | None,
        allow_missing: bool,
        sync: bool | None,
    ):
        """The row for an upload the gate REFUSED, instead of an exception in
        the caller's training loop (plan 0.7).

        The same shape `_upload_file` writes when an upload fails: a pointer to
        the file (``file://`` uri, ``meta.local_path``, ``meta.host``), its size,
        ``meta.upload = "failed"`` so `check_run` counts the gap, and the
        refusal in ``meta.upload_error`` -- value-free by construction, the gate
        never interpolates a path or a byte into it. No hash: a 70 GB
        checkpoint must not be read to record that it was not uploaded.

        One exception to the pointer: a credential in the PATH
        (`should_withhold_path`). The path is the thing that must not be stored,
        so the row carries a placeholder instead of it.

        ``sync`` is the caller's: a caller that asked for the row in hand
        (harbor's capture ledger, `sync=True`) gets it back, with its reason,
        instead of a journaled write that returns None.
        """
        if should_withhold_path(path, run=self.id):
            fields: dict[str, Any] = {
                "uri": None,
                # NEVER EMPTY: the server refuses a reference with neither a
                # uri nor a meta.local_path (`_validate_reference_coherence`,
                # app/artifacts/schemas.py), and this row is the only record
                # that the file existed.
                "meta": {"local_path": WITHHELD_PATH},
            }
            try:
                fields["size_bytes"] = os.path.getsize(path)
            except OSError:
                pass
        else:
            # `allow_missing` is the caller's own: a source that vanished
            # between the gate and here is as missing as one that never was.
            fields = reference_fields(path, allow_missing=allow_missing)
        row = ArtifactCreate(
            kind=kind,
            name=name,
            uri=fields.get("uri"),
            size_bytes=fields.get("size_bytes"),
            content_type=content_type,
            is_reference=True,
            timeline_event_id=timeline_event_id,
            step_index=step_index,
            meta={**meta, **fields["meta"], "upload": "failed", "upload_error": reason},
            coords=coords or None,
            labels=labels or None,
        )
        # Recorded BEFORE the warning, as in `_upload_file`: under `-W error` a
        # warning that raised first would lose the only record of the file.
        recorded = self._client.write(
            "POST",
            f"/v1/runs/{self.id}/artifacts",
            row.model_dump(mode="json", exclude_none=True),
            strict=False,
            sync=bool(sync),
        )
        # The user's own line, however deep the refusal: log_artifact's `refused` closure, `_maybe_multipart`,
        # the `probe.log_artifact` module helper.
        self._warn_not_uploaded(name, reason, stacklevel=_diagnostics.get_user_stacklevel())
        return recorded

    def _warn_not_uploaded(self, name: str, reason: str, *, stacklevel: int) -> None:
        """THE warning for an upload that ended as a pointer row -- a gate
        refusal (`_record_refused_upload`) or a failed upload
        (`_upload_file`'s fallback). Once per run per reason: a checkpoint
        saved every N steps must not print the same line N times, and every
        row still carries its own ``meta.upload``/``meta.upload_error``. Named to `collect_unstored` either way."""
        if (unstored := _UNSTORED.get()) is not None:
            unstored.append(name)
        if reason in self._uploads_warned:
            return
        self._uploads_warned.add(reason)
        _diagnostics.warn(
            f"probe: artifact {name!r} was not uploaded ({reason}); recorded as a reference "
            "to the file instead, and the run continues. Later uploads that fail for the "
            "same reason on this run are recorded the same way without another warning. "
            "Pass strict=True to raise instead.",
            stacklevel=stacklevel + 1,
        )

    @freeze_upload
    def _upload_file(
        self,
        name: str,
        path: str,
        *,
        kind: str,
        content_hash: str,
        size_bytes: int,
        content_type: str | None,
        timeline_event_id: str | None,
        step_index: int | None,
        meta: dict,
        coords: dict[str, Any] | None = None,
        labels: dict[str, Any] | None = None,
        strict: bool | None = None,
    ):
        """presign -> PUT -> confirm. Fail-open: on failure (and not strict) falls
        back to recording a hash+metadata reference so the training loop is unblocked.

        ``coords``/``labels`` (already merged with the ambient unit by the caller)
        ride the presign, which stamps them on the row as the pointer row and the
        multipart door do, and the fallback ``ArtifactCreate``."""
        strict_resolved = (not self._client.fail_open) if strict is None else strict
        # The upload presign goes straight to the network, but `Run.timeline_event` is
        # journaled -- so under async the artifact can reach the server before
        # the event it points at, and the server enforces the foreign key
        # (`timeline_event_id not found for this run`, 422). Deliver the queue first so
        # the reference cannot outrun its referent. Only when an event is actually
        # cited, and only on the direct-post path: the metadata-only branch goes
        # through the journal, where FIFO already orders it behind the event.
        self._flush_for_event(timeline_event_id)
        req = UploadRequest(
            name=name,
            content_hash=content_hash,
            size_bytes=size_bytes,
            content_type=content_type,
            timeline_event_id=timeline_event_id,
            step_index=step_index,
            kind=kind_to_send(kind),  # None preserves labels on restage
            meta=meta or None,
            coords=coords or None,
            labels=labels or None,
        )
        presign: Any = None
        try:
            sent = req.model_dump(mode="json", exclude_none=True)
            presign = self._presign_citing_event(sent, timeline_event_id)
            note_kept_coordinates(get_journal_dir(self._client), sent, presign, run=str(self.id))
            if not presign.get("have"):
                # Stream the file (model weights fit here); never read it whole into
                # memory. size_bytes is the fingerprinted length the presign signed.
                with _upload_many.hold_upload_slot():  # one cap per process (D10)
                    self._client.transport.put_file(
                        presign["upload_url"],
                        path,
                        content_type=content_type or "application/octet-stream",
                        headers=presign.get("upload_headers") or presign.get("headers"),
                    )
            # Idempotent (the server returns a stored row unchanged), so a 429/5xx is retried (U2).
            return self._client.transport.post(
                f"/v1/artifacts/{presign['artifact_id']}/confirm", None, idempotent=True
            )
        except (errors.RosError, AttributeError, KeyError, TypeError, ValueError, OSError) as exc:
            # Broader than RosError on purpose. `presign` is None for an empty
            # 2xx (a proxy or CDN interstitial), so `.get`/`['artifact_id']`
            # raise AttributeError/KeyError; `put_file` re-opens the file per
            # attempt, so a checkpoint reaped mid-upload raises OSError; a
            # non-JSON 2xx body raises ValueError. Every one of those used to
            # sail past this handler into the training loop, which is precisely
            # what "fail-open" promised it would not do.
            if strict_resolved:
                raise
            kept = self._keep_failed_upload(
                exc, presign, name, path, kind=kind, content_type=content_type, timeline_event_id=timeline_event_id,
                step_index=step_index, meta=meta, coords=coords, labels=labels,
            )
            if kept is not _NOT_QUEUED:
                return kept
            # The recovery runs BEFORE the diagnostic. It used to be the other
            # way round, and under `-W error` the warn raised out of the handler
            # so the fallback row was never written -- the run lost the only
            # record of the file, and the message meant to explain the
            # degradation caused a worse one.
            local = os.path.abspath(original_upload_path(path))
            # THE URI NAMES THE ORIGINAL FILE, so the hash beside it must
            # describe that file. `content_hash`/`size_bytes` arrive from
            # `prepare_upload`, so after a redaction they describe bytes that
            # exist nowhere on disk: anyone resolving this pointer on a shared
            # volume and verifying the digest would get a mismatch and conclude
            # the file had been tampered with. Re-fingerprint what the uri
            # actually points at, and say in `meta` why the two differ.
            local_hash, local_size = content_hash, size_bytes
            redacted_hash = None
            try:
                if os.path.abspath(path) != local:
                    redacted_hash = content_hash
                    local_hash, local_size = _fingerprint(local)
            except OSError:
                # The source is gone; keep what we have rather than lose the row.
                local_hash, local_size = content_hash, size_bytes
            is_withheld = should_withhold_path(local, run=self.id)
            fallback = ArtifactCreate(
                kind=kind,
                name=name,
                uri=None if is_withheld else local_file_uri(local),
                content_hash=local_hash,
                size_bytes=local_size,
                content_type=content_type,
                is_reference=True,
                timeline_event_id=timeline_event_id,
                step_index=step_index,
                meta={
                    **meta,
                    "local_path": WITHHELD_PATH if is_withheld else local,
                    "host": socket.gethostname(),
                    "upload": "failed",
                    # The transport's own gate refusing (a source that changed
                    # size mid-upload) says why; value-free by construction.
                    # Other failures keep their old shape: their text can quote
                    # a presigned URL.
                    **({"upload_error": str(exc)} if isinstance(exc, CredentialBlocked) else {}),
                    # Present only when the refused upload had been redacted:
                    # it names the digest of the bytes that WOULD have been
                    # stored, so the two hashes can be told apart later.
                    **({"redacted_content_hash": redacted_hash} if redacted_hash else {}),
                },
                coords=coords or None,
                labels=labels or None,
            )
            recorded = self._client.write(
                "POST",
                f"/v1/runs/{self.id}/artifacts",
                fallback.model_dump(mode="json", exclude_none=True),
                strict=False,
            )
            # The gate's reason is value-free; any other failure's text can
            # quote a presigned URL, so it is named, not quoted.
            self._warn_not_uploaded(
                name,
                str(exc) if isinstance(exc, CredentialBlocked) else "the upload did not complete",
                stacklevel=_diagnostics.get_user_stacklevel(),  # the user's line, past the @freeze_upload wrapper
            )
            return recorded

    def _keep_failed_upload(
        self,
        exc: BaseException,
        presign: Any,
        name: str,
        path: str,
        *,
        kind: str,
        content_type: str | None,
        timeline_event_id: str | None,
        step_index: int | None,
        meta: dict,
        coords: dict[str, Any] | None = None,
        labels: dict[str, Any] | None = None,
    ) -> Any:
        """What a failed upload becomes before any pointer row: the stored row when re-reading finds it (D23), or
        None once the outbox holds a copy -- when its bytes may be stored, the failure is worth waiting out (a 5xx,
        408, 429 or no answer: outbox T9.10, A2), its event has not landed (U3), or storage refused it (402, D21).
        `_NOT_QUEUED`: nothing was stored and sending again would not help, so the caller records the pointer.

        A pointer POST over a stored row rewrites its `uri` and every read then refuses the row (F-5), so a file
        whose bytes may be stored never gets one: when the outbox cannot take it, it is named unstored instead."""
        from ...delivery.sender.resend_rule import is_queueable

        artifact_id = presign.get("artifact_id") if isinstance(presign, dict) else None
        if artifact_id:
            # The confirm is the row read every credential has (a run token cannot GET an artifact).
            try:
                row = self._client.transport.post(f"/v1/artifacts/{artifact_id}/confirm", None, idempotent=True)
                if isinstance(row, dict) and row.get("id"):
                    return row
            except errors.RosError as reread:
                status = getattr(reread, "status", None)
                if isinstance(status, int) and 400 <= status < 500 and status not in (408, 429):
                    if not is_queueable(exc):
                        return _NOT_QUEUED  # the server answered: no stored row, and a resend fails the same
                    artifact_id = None  # nothing stored: the queued copy is the only one, so a pointer may follow
            except Exception:  # noqa: BLE001 -- a non-JSON 2xx, a closed client: still unknown, never raised
                pass
        is_event_missing = isinstance(exc, errors.ValidationError) and EVENT_NOT_FOUND in str(exc.detail or exc)
        if not artifact_id and not (is_queueable(exc) or isinstance(exc, errors.LimitReachedError) or is_event_missing):
            return _NOT_QUEUED
        if self._queue_staged_upload(
            name, path, kind=kind, content_type=content_type, timeline_event_id=timeline_event_id, step_index=step_index, meta=meta,
            coords=coords, labels=labels,
        ):
            if isinstance(exc, errors.LimitReachedError):
                self.losses.add(LossKind.FILES, 1, WAITING_FOR_STORAGE)
            elif is_event_missing and not self._get_queued_event_ops():
                self._warn_event_never_sent(name, timeline_event_id)
            return None
        if not artifact_id:
            return _NOT_QUEUED
        if (unstored := _UNSTORED.get()) is not None:
            unstored.append(name)
        if MAY_BE_STORED not in self._uploads_warned:
            self._uploads_warned.add(MAY_BE_STORED)
            _diagnostics.warn(
                f"probe: artifact {name!r} may not be stored (the server did not answer its confirm) and the outbox "
                "could not take a copy; no pointer row is written over bytes that may be stored. Log the file again "
                "to be sure.",
                stacklevel=_diagnostics.get_user_stacklevel(),
            )
        return None

    def _warn_event_never_sent(self, name: str, timeline_event_id: str | None) -> None:
        """Once per run: a queued file cites an event the server lacks and nothing queued here sends (it was refused, a
        dead letter, or never written). The outbox sends the file if the event lands; else the file ends a dead letter,
        counted with the outbox's, its bytes kept."""
        if EVENT_NEVER_SENT in self._uploads_warned:
            return
        self._uploads_warned.add(EVENT_NEVER_SENT)
        _diagnostics.warn(
            f"probe: artifact {name!r} cites event {timeline_event_id}, which the server does not have and nothing queued here "
            "will send; the file waits in the outbox and goes up if the event lands, else it stays there as a dead "
            "letter with its bytes (`probe outbox status --verbose` lists it). Later files citing a missing event are "
            "not named again.",
            stacklevel=5,
        )

    def _presign_citing_event(self, body: dict, timeline_event_id: str | None) -> Any:
        """The presign POST. When it cites an event the server has not stored yet (422 "timeline_event_id not found for this
        run") while an event write of this run is still queued (another drain is sending it, its lane is backed off),
        flush the run's timeline_events again and retry after each of `EVENT_PRESIGN_RETRY_DELAYS`. With nothing of the run
        queued the event just landed or never will: one last try at once, then its 422 stands (the caller queues the
        file in the outbox, behind the event: U3). Lost rollout files on the 11-13 verl run: 25 of 72."""
        path = f"/v1/runs/{self.id}/artifacts/uploads"
        # Idempotent: a re-sent presign re-presigns the same row, so a 429/5xx is retried (U2).
        for delay in EVENT_PRESIGN_RETRY_DELAYS if timeline_event_id and self._client.async_writes else ():
            try:
                return self._client.transport.post(path, body, idempotent=True)
            except errors.ValidationError as exc:
                if EVENT_NOT_FOUND not in str(exc.detail or exc):
                    raise
            if not self._get_queued_event_ops():
                break
            time.sleep(delay)
            self._flush_for_event(timeline_event_id)
        return self._client.transport.post(path, body, idempotent=True)


#: One definition, shared with the anchored-upload path in sdk/client/client.py — the hash
#: is part of the wire contract, so two copies could silently diverge.
_fingerprint = fingerprint
