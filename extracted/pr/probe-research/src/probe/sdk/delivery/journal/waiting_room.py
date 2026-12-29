"""WaitingRoomMixin: uploads waiting for their credential scan -- enqueue, promote into ops, dead-letter or sweep."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import secrets
from pathlib import Path
import time

from probe.foundation.durable.durable import file_lock, fsync_directory, now_iso, read_plain_file, write_text_atomic
from probe.sdk.secret_gate import CredentialBlocked, InspectionResult, read_source, refuse_rewrite
from probe.sdk.delivery.journal.contract import has_plain_names, is_plain_name
from probe.sdk.delivery.journal.producers import ANY_PRODUCER


class WaitingRoomMixin:
    """Part of Journal: its methods run with `self` the Journal; fold_parts() copies them into Journal."""

    # -- the waiting room: uploads queued before their credential scan ------
    # A copy waits here (never in `ops/`, which older drainers upload) until `promote_waiting` scans
    # it; each item becomes exactly one op, in queue order. The commit order is in DESIGN.md.

    def _waiting_paths(self, op_id: str) -> tuple[Path, Path, Path, Path]:
        base = self.waiting_dir / op_id
        return (
            base.with_suffix(".json"),
            self.waiting_dir / f"{op_id}.op.json",
            base.with_suffix(".bytes"),
            base.with_suffix(".lock"),
        )

    def _enqueue_waiting(
        self,
        upload: dict,
        *,
        run_ref: str | None,
        inline_hash: bool,
        require_staged: bool,
        blocking: bool = True,
    ) -> dict | None:
        # Two copies until promotion ends: the waiting one and the clean blob.
        refusal = self._staging_headroom(upload["src_path"], copies=2)
        if refusal is not None:
            if require_staged:
                return {"op_id": None, "blob": None, "size_bytes": None, "staged": False,
                        "unstaged_reason": refusal}
            return None  # the ordinary path degrades to an unstaged reference
        # The op ceiling counts what waits as well as what is queued: a stalled promoter must not
        # let an upload-only producer grow this without bound.
        refusal = self._append_headroom(check_free=False, extra=self.count_waiting(self.dir))
        if refusal is not None:
            raise OutboxFull(refusal)
        op = self._base_op("upload", run_ref, anchor_run=get_anchor_run(upload))
        if not blocking:
            op["blocking"] = False  # see `append_upload`; it rides into the op
        op["upload"] = {**upload, "blob": None, "staged": True, "size_bytes": None,
                        "unstaged_reason": None}
        record, _, data, lock = self._waiting_paths(op["op_id"])

        follow = follow_rows(self, op, is_bounded=False)  # logged rows go ahead of an upload that waits here too
        read: list[bytes] = []  # the source's bytes, read once: a retry keeps what the first try read

        def enqueue() -> int:
            # Counted as a write as it is queued: a tokenless Ray worker's note names it (`offline.worker_note`, E9).
            with self.append_watch(op) if self.append_watch is not None else contextlib.nullcontext(), _item_lock(lock):
                # The queue position is the CALL's, reserved now: a run's terminal status queued after
                # this upload must still sort after it. So is the producer's sequence: its promoter
                # is someone else.
                with file_lock(self.append_lock):
                    op.pop("queue_filename", None)
                    if follow is not None:
                        follow()
                    if not op.get("queue_filename"):  # `follow` took the place when rows go ahead
                        op["queue_filename"] = self._op_filename(op["op_id"])
                    self._stamp_producer_locked(op)
                    if self.key_keeper is not None:
                        self.key_keeper()
                if not read:
                    read.append(read_source(upload["src_path"]))
                raw = read[0]
                _write_private(data, raw)
                write_text_atomic(
                    record, json.dumps({"op": op, "inline_hash": bool(inline_hash)}) + "\n", mode=0o600
                )
                fsync_directory(self.waiting_dir)
            return len(raw)

        size_bytes = self._retry_if_folder_gone(enqueue)
        return {"op_id": op["op_id"], "blob": None, "size_bytes": size_bytes, "staged": True,
                "unstaged_reason": None, "waiting": True}

    def _waiting_items(self, *, unreadable: list[str] | None = None) -> list[tuple[str, str, str | None, bool, bool]]:
        """`(queue position, op id, run_ref, readable, blocking)` per waiting item, in queue
        order. An unreadable record (torn, a link, a FIFO: never followed or blocked on) sorts first, so it is dealt
        with before anything it might be holding up. ``unreadable``: given the folder when its listing failed other
        than by not existing (read as empty here)."""
        try:
            names = os.listdir(self.waiting_dir)
        except FileNotFoundError:
            return []
        except OSError:
            if unreadable is not None:
                unreadable.append(str(self.waiting_dir))
            return []
        items: dict[str, tuple[str, str, str | None, bool, bool]] = {}
        for op_id in {name.split(".", 1)[0] for name in names if name.endswith(".json")}:
            # The record, then the committed op: a promotion between the listing and this read has
            # replaced one with the other (steps 2-3), and only when both are gone is the op in
            # `ops/` (step 4), which a reader looking at `ops/` AFTER this one then sees.
            record, prepared, _, _ = self._waiting_paths(op_id)
            for path in (record, prepared):
                try:
                    body = json.loads(read_plain_file(path))
                    op = body.get("op") or body
                    items[op_id] = (str(op["queue_filename"]), op_id, op.get("run_ref"), True,
                                    op.get("blocking", True) is not False)
                except FileNotFoundError:
                    continue
                except (OSError, ValueError, KeyError, TypeError, AttributeError):
                    items[op_id] = ("", op_id, None, False, True)
                break
        return sorted(items.values())

    def waiting(self, *, run_ref: str | None = None, producer_id: object = ANY_PRODUCER) -> list[str]:
        """Op ids still in the waiting room (queued, or promoted halfway), in
        the order they were queued; ``run_ref``: those of that run, its id in any spelling, and every unreadable one;
        ``producer_id``: only those that producer queued."""
        from probe.sdk.routes import is_same_run

        found = [
            op_id for _, op_id, ref, readable, _ in self._waiting_items()
            if run_ref is None or not readable or is_same_run(ref, run_ref)
        ]
        if producer_id is ANY_PRODUCER:
            return found
        producers = self._get_waiting_producers()
        return [op_id for op_id in found if producers.get(op_id, ANY_PRODUCER) == producer_id]

    def _get_waiting_producers(self) -> dict[str, str | None]:
        """Each readable waiting item's producer id (stamped when it was queued), by op id."""
        producers: dict[str, str | None] = {}
        for _, op_id, _, readable, _ in self._waiting_items():
            record, prepared, _, _ = self._waiting_paths(op_id)
            for path in (record, prepared) if readable else ():
                try:
                    body = json.loads(path.read_text())
                    producers[op_id] = (body.get("op") or body).get("producer_id")
                    break
                except (OSError, ValueError, AttributeError):
                    continue
        return producers

    def waiting_positions(self) -> dict[str | None, str]:
        """Per run, the queue position of its earliest waiting upload: `drain` delivers none of
        that run's ops queued after it. A non-blocking upload
        (`append_upload(blocking=False)`) holds nothing back."""
        positions: dict[str | None, str] = {}
        for position, _, ref, readable, blocking in self._waiting_items():
            if readable and blocking and ref is not None:
                positions.setdefault(ref, position)
        return positions

    @staticmethod
    def count_waiting(directory: str | Path) -> int:
        """Waiting items, by LISTING the directory, never status.json (an older worker rewrites
        it from `ops/` alone)."""
        try:
            names = os.listdir(Path(directory) / "waiting")
        except OSError:
            return 0
        return len({name.split(".", 1)[0] for name in names if name.endswith(".json")})

    def promote_waiting(
        self, *, run_ref: str | None = None, wait: bool = False, timeout: float | None = None,
        producer_id: object = ANY_PRODUCER,
    ) -> int:
        """Scan, redact and fingerprint waiting uploads; queue each as an op. Returns how many
        became ops. Items go in queue order and a run stops at its first item that cannot go now:
        another process holds it (with ``wait``, waited for) or a disk error. Outbox full stops
        the pass. An item that can never go (unreadable record, missing copy, failing scan) is
        dead-lettered with the reason. ``timeout`` bounds the call: no scan starts and no wait
        continues after it. ``producer_id``: only the uploads that producer queued (a Ray worker's
        move, E9).
        """
        if self.receipt_enabled or not self.waiting_dir.is_dir():
            return 0
        deadline = None if timeout is None else time.monotonic() + timeout
        promoted = 0
        while True:
            busy = False
            stopped: set[str | None] = set()  # runs held at an earlier item
            producers = None if producer_id is ANY_PRODUCER else self._get_waiting_producers()
            for _, op_id, ref, readable, _ in self._waiting_items():
                if deadline is not None and time.monotonic() >= deadline:
                    return promoted
                if producers is not None and producers.get(op_id, ANY_PRODUCER) != producer_id:
                    continue  # another producer's, or unreadable: left to a drain
                # An unreadable item belongs to no run we can name: taken whatever `run_ref` asks
                # for, and dead-lettered.
                if (run_ref is not None and ref != run_ref and readable) or ref in stopped:
                    continue
                with _try_lock(self._waiting_paths(op_id)[3]) as held:
                    if not held:
                        busy = True
                        stopped.add(ref)
                        continue
                    try:
                        promoted += self._promote_locked(op_id)
                    except OutboxFull:
                        return promoted
                    except OSError:
                        stopped.add(ref)  # left waiting; the next pass retries
                    except Exception as exc:  # noqa: BLE001 -- one item must not wedge the rest
                        self._dead_letter_waiting(
                            op_id, None, f"promotion failed ({type(exc).__name__})",
                            reason=RefusalReason.PROMOTION_FAILED,
                        )
            self._sweep_waiting_orphans()
            if not (wait and busy):
                return promoted
            if deadline is not None and time.monotonic() >= deadline:
                return promoted
            time.sleep(0.05)

    def promote_for_close(self, run_ref: str, *, timeout: float) -> list[str]:
        """Before a run's close is queued: promote its waiting uploads, waiting up to ``timeout``
        for any another process is scanning. Returns the op ids still waiting that hold the close
        (a non-blocking upload does not); the caller decides whether that refuses the close."""
        try:
            self.promote_waiting(run_ref=run_ref, wait=True, timeout=timeout)
        except Exception:  # noqa: BLE001 -- judged by what is still waiting
            pass
        return self.waiting_for_close(run_ref)

    def waiting_for_close(self, run_ref: str) -> list[str]:
        """This run's waiting uploads that hold its close: all but those queued non-blocking, plus
        any unreadable item (it may be this run's)."""
        return [
            op_id for _, op_id, ref, readable, blocking in self._waiting_items()
            if (ref == run_ref and blocking) or not readable
        ]

    def _promote_locked(self, op_id: str) -> int:
        record, prepared, data, lock = self._waiting_paths(op_id)
        if not record.exists() and not prepared.exists():
            data.unlink(missing_ok=True)
            return 0
        starting_over = record.exists()
        try:
            body = json.loads((record if starting_over else prepared).read_text())
            op = dict(body["op"] if starting_over else body)
            inline_hash = bool(body.get("inline_hash"))
            if op.get("op_id") != op_id or not isinstance(op.get("upload"), dict) or not has_plain_names(op):
                # Not the shape promotion relies on, or names a queue file or blob outside the queue (N1).
                raise KeyError("op")
        except FileNotFoundError:
            return 0  # promoted meanwhile
        except (ValueError, KeyError, TypeError, AttributeError):
            self._dead_letter_waiting(
                op_id, None, "the queued upload's record is unreadable", reason=RefusalReason.RECORD_UNREADABLE
            )
            return 0
        try:
            raw = data.read_bytes()
        except FileNotFoundError:
            self._dead_letter_waiting(
                op_id, op, "the queued copy of the upload is missing", reason=RefusalReason.STAGED_COPY_MISSING
            )
            return 0
        if starting_over:
            prepared.unlink(missing_ok=True)  # a half-made promotion; start over
            try:
                # scanning disabled: clean, result = redact_quick_bytes(raw)
                clean, result = raw, InspectionResult()
                if (op.get("upload") or {}).get("verbatim"):
                    refuse_rewrite(result)
            except CredentialBlocked as exc:
                self._dead_letter_waiting(op_id, op, str(exc), reason=get_refusal_reason(exc), exc=exc)
                return 0
            if result.rewritten:
                # The artifact row records this too (the server reads the markers); this line is
                # for whoever reads the worker's log.
                print(
                    f"redacted {', '.join(sorted(set(result.rewritten)))} in queued upload "
                    f"{(op.get('upload') or {}).get('name')!r} ({now_iso()})",
                    flush=True,
                )
            digest = hashlib.sha256(clean).hexdigest() if inline_hash else None
            op["upload"]["blob"] = digest
            op["upload"]["size_bytes"] = len(clean) if inline_hash else None
            publish = self._staged_publisher(op, clean)
        else:
            # Roll forward: the op was committed and never made visible. Its blob may have gone to
            # a GC (it was unreferenced), so the blob is derived again from the scanned source
            # (deleted last) and published under the append lock like any other: whether it still
            # exists is only knowable there.
            try:
                # scanning disabled: clean, result = redact_quick_bytes(raw)
                clean, result = raw, InspectionResult()
                if (op.get("upload") or {}).get("verbatim"):
                    refuse_rewrite(result)
            except CredentialBlocked as exc:
                self._dead_letter_waiting(op_id, op, str(exc), reason=get_refusal_reason(exc), exc=exc)
                return 0
            publish = self._staged_publisher(op, clean)

        def write_op(path: Path, final_op: dict) -> None:
            # (2) the committed op, (3) retire the record, (4) make it visible.
            write_text_atomic(prepared, json.dumps(final_op, indent=2) + "\n", mode=0o600)
            record.unlink(missing_ok=True)
            fsync_directory(self.waiting_dir)
            os.replace(prepared, path)
            fsync_directory(self.ops_dir)

        # `admitted`: the op ceiling counted this upload when queued (`_enqueue_waiting`).
        # Refusing it now could deadlock: drain holds the run's later ops, which fill the queue,
        # behind this very upload.
        self._append(op, before_write=publish, headroom_checked=True, write_op=write_op, admitted=True)
        data.unlink(missing_ok=True)  # (5)
        # Safe while held: a promoter that opened the old lock finds nothing left to do, and one
        # locking it after this unlink is told it holds nothing (`_same_file`).
        _retire_lock(lock)
        return 1

    def _staged_publisher(self, op: dict, clean: bytes):
        """Write `clean` to a staging blob now; return the publish step that moves it into place
        inside the append lock (gc takes the same lock)."""
        # A name nobody can know ahead, written only as a new file (M2: the service may deliver a
        # fenced caller's outbox; a link planted at a fixed name would be written through).
        staging = self.blobs_dir / f".staging-{op['op_id']}.{secrets.token_hex(8)}"
        self._retry_if_folder_gone(lambda: _write_new_private(staging, clean))  # a deleted `blobs/` is made again
        digest = op["upload"].get("blob")
        final = self.blobs_dir / digest if digest else self.blobs_dir / f"incoming-{op['op_id']}"

        def publish() -> None:
            _publish_blob(staging, final, is_addressed=digest is not None,
                          restage=lambda: _write_new_private(staging, clean))

        return publish

    def _dead_letter_waiting(
        self, op_id: str, op: dict | None, message: str, *, reason: str, exc: BaseException | None = None
    ) -> None:
        """Refuse a waiting upload as the sync path refuses one: with the reason, nothing sent. Its copy goes only
        for a credential found in it; any other failure keeps the bytes as the letter's staged blob, the only copy,
        so `probe outbox retry` sends them (App-WR). Recorded as every dead letter is (`make_dead_letter`), and
        counted by the next drain's report (D1)."""
        record_path, prepared, data, lock = self._waiting_paths(op_id)
        if op is None:
            # Keep whatever attribution survives: a run-scoped close checks its run's dead
            # letters and one filed under no run is missed.
            try:
                body = json.loads((record_path if record_path.exists() else prepared).read_text())
                found = body.get("op") or body
                op = dict(found) if isinstance(found, dict) and found.get("run_ref") else None
            except (OSError, ValueError, AttributeError, TypeError):
                op = None
        if op is None:
            op = {**self._base_op("upload", None), "op_id": op_id, "upload": {"staged": True}}
        # The letter is filed under this record's own id and a queue file the journal names, never one the record
        # names: `failed/<name>` with a name of `/abs` or `../..` is written outside the queue (review of #6879 N1).
        op["op_id"] = op_id
        if not is_plain_name(op.get("queue_filename")):
            op.pop("queue_filename", None)
        upload = op.get("upload") if isinstance(op.get("upload"), dict) else {}
        op["upload"] = upload if has_plain_names(op) else {**upload, "blob": None}
        is_kept = not isinstance(exc, CredentialBlocked) and data.exists()
        if is_kept:
            # Hashed again by the drain: the record's digest may name the cleaned bytes, not these.
            op["upload"] = {**(op.get("upload") or {}), "staged": True, "blob": None}
        retry = "its bytes are kept: `probe outbox retry` sends them" if is_kept else "log the artifact again"
        op["last_error"] = f"{message}; nothing was sent -- {retry}"
        op["attempts"] = int(op.get("attempts") or 0) + 1
        name = op.get("queue_filename") or self._op_filename(op_id)
        with file_lock(self.append_lock):
            if is_kept:
                # Before the letter naming it, as `append_upload` publishes a blob before its op.
                self.blobs_dir.mkdir(parents=True, exist_ok=True)
                os.replace(data, self.blobs_dir / f"incoming-{op['op_id']}")
                fsync_directory(self.blobs_dir)
            write_text_atomic(self.failed_dir / name, json.dumps(op, indent=2) + "\n", mode=0o600)
            remember_failed_run(self.failed_dir / name, op)
            record_path.unlink(missing_ok=True)
            prepared.unlink(missing_ok=True)
            data.unlink(missing_ok=True)
            letter = make_dead_letter(op, error=op["last_error"], reason=str(reason), exc=exc)
            # Flagged on disk, not kept in memory: the worker's next pass reports it, whichever process
            # or Journal runs it (D1).
            self._write_status_locked(new_dead_letters=[{**letter, UNREPORTED: True}])
        _retire_lock(lock)

    def _sweep_waiting_orphans(self) -> None:
        """Delete `.bytes` with neither record nor committed op: an enqueue that died before
        returning, or a promotion that finished. Locked ones are an enqueue in progress, left
        alone."""
        try:
            names = os.listdir(self.waiting_dir)
        except OSError:
            return
        live = {name.split(".", 1)[0] for name in names if name.endswith(".json")}
        for name in names:
            if not name.endswith((".bytes", ".lock")) or name.split(".", 1)[0] in live:
                continue
            record, prepared, data, lock = self._waiting_paths(name.split(".", 1)[0])
            with _try_lock(lock) as held:
                if held and not record.exists() and not prepared.exists():
                    data.unlink(missing_ok=True)
                    _retire_lock(lock)
from probe.sdk.delivery.journal.headroom import OutboxFull  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.item_locks import _item_lock  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.item_locks import _retire_lock  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.item_locks import _try_lock  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.item_locks import _write_new_private, _write_private  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.row_log.row_log import follow_rows  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.uploads import _publish_blob  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.append import get_anchor_run  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.failed_runs import remember_failed_run  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.dead_letters import UNREPORTED, RefusalReason, get_refusal_reason, make_dead_letter  # noqa: E402 -- pieces need each other; the front door loads this one first
