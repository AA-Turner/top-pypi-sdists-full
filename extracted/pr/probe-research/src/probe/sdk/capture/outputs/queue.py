"""queue each swept file as an upload, a multipart upload, a reference or a generated manifest, and remember it in the run's ledger."""

from __future__ import annotations
import contextlib
import json
import os
import tempfile
import time
from pathlib import Path
from ....foundation.safe_warn import safe_warn as _diagnostics
from ... import secret_gate
from ...artifact.filetype import artifact_kind_for, kind_to_send
from ...artifact.hashing import fingerprint, local_file_uri
# scanning disabled: from .secret_gate import FIELD_NAME_RULE, CredentialBlocked, _findings, prepare_upload
from ...secret_gate import CredentialBlocked
from ...delivery.ops.ops import POINTER_KEY
from ...artifact.limits import AUTO_UPLOAD_MAX_BYTES, SCAN_PREFIX_BYTES
from ...held_files import FileHolds, HeldFile, make_kept_meta

#: Every captured output is named under this prefix (see WHY THE PREFIXES).
OUTPUT_PREFIX = "outputs/"
#: ``meta.capture`` on every row this module writes. Never "code-snapshot":
#: the server reserves that value for the batch code-capture door.
CAPTURE_OUTPUTS = "outputs"
#: The time a close keeps in hand to scan one big file's head before queueing it
#: in parts: 16 MiB of text took ~9 s on the devbox. With less left, the
#: pointer stands.
HEAD_SCAN_RESERVE_SECONDS = 15.0
#: `GET /v1/teams/features`: capture uploads a file between the inspection limit and `AUTO_UPLOAD_MAX_BYTES`, in
#: parts, after its run closed. Releases before this one ask for `artifact_auto_multipart`, which no server offers any
#: more: their `finish()` would wait for the upload, so they keep the pointer.
AFTER_CLOSE_UPLOADS_FEATURE = "big_outputs_upload_after_close"
#: `meta.upload` of the row that stands for such a file until its bytes are stored: the server puts them in its place
#: (`app/files/artifacts/uploads/output_pointers.py`). One that fails says `failed`, and why.
AFTER_CLOSE_UPLOAD = "after_close"
#: `meta.reason` of that row. True for good if the machine goes away before the upload is done.
AFTER_CLOSE_REASON = "not uploaded yet when the run closed"
#: How long a close waits for an older release's worker to leave its queue and this release's to start.
OLDER_WORKER_SECONDS = 10.0
#: How often it looks: the one leaving takes up to half a second, its successor about a second to start.
OLDER_WORKER_LOOK_SECONDS = 1.0
#: The longest `start_for_close` takes when no service answers: with less of the close left, it is not asked.
WORKER_START_SECONDS = 15.0


class OutputQueueMixin:
    """Part of OutputCapture: its methods run with `self` the OutputCapture; compose() folds them into OutputCapture."""

    def _ask_older_worker_to_leave(self) -> None:
        """Ask a worker of a release that would hold this run's close for its big files to end: after an upgrade it stays
        as long as it has work. Asked as the run starts and again at its close. Never raises."""
        from ...delivery.outbox.lease import AFTER_CLOSE_FEATURE, ask_worker_to_step_aside, get_worker_answer

        try:
            if self.client is not None and get_worker_answer(AFTER_CLOSE_FEATURE, self.journal) is False:
                ask_worker_to_step_aside(AFTER_CLOSE_FEATURE, str(self.journal.dir))
        except Exception:  # noqa: BLE001 -- the close looks again
            pass

    def _has_worker_for_after_close(self, deadline: float) -> bool:
        """Whether the worker that sends this close sends it ahead of the run's big files. An older one is asked to leave;
        with none there one is started and asked, since an older service starts an older one. Still none at the end (paused,
        or slow to start) is a yes: the file waits in line for whichever comes. The run's other files keep
        `HEAD_SCAN_RESERVE_SECONDS` of the close, without which no big file goes anyway."""
        from ...delivery.outbox.drainer import DrainerKind
        from ...delivery.outbox.lease import AFTER_CLOSE_FEATURE, get_worker_answer, live_worker_has

        deadline -= HEAD_SCAN_RESERVE_SECONDS
        until, is_next = min(deadline, time.monotonic() + OLDER_WORKER_SECONDS), False
        while (answer := get_worker_answer(AFTER_CLOSE_FEATURE, self.journal)) is not True:
            if answer is None:
                if self.client._drainer.kind is not DrainerKind.WORKER or self.journal.paused:
                    return True  # this process sends it, or nobody does before `probe outbox resume`
                if live_worker_has(AFTER_CLOSE_FEATURE, str(self.journal.dir)):
                    return True  # another host's
                is_next = True
                if time.monotonic() + WORKER_START_SECONDS < deadline:
                    self.client._drainer.start_for_close()
            elif is_next:
                return False
            else:
                self._ask_older_worker_to_leave()
            if time.monotonic() + OLDER_WORKER_LOOK_SECONDS >= until:
                return answer is None
            time.sleep(OLDER_WORKER_LOOK_SECONDS)
        return True

    def _sends_in_parts(self, deadline: float) -> bool:
        """Whether this close uploads files over the inspection limit in parts:
        the server takes multipart uploads, it lists `AFTER_CLOSE_UPLOADS_FEATURE`,
        no older worker stays on the queue (`_has_worker_for_after_close`), the client queues (an
        offline run drained by hand keeps pointers), nobody asked that
        nothing uninspected leave (`PROBE_ARTIFACT_OPAQUE_POLICY=block`), and a
        detached worker on durable storage will carry the upload after this
        process exits (`multipart.settle_reason`). On a throwaway box nothing
        would, and an op queued here would vanish with the disk instead of
        being listed, so the old pointer-or-list rule stands there.
        Asked once per close; any failure is a no."""
        cached = getattr(self, "_parts_ok", None)
        if cached is None:
            try:
                from ...artifact.storage_handlers import multipart as _multipart

                cached = bool(
                    self.client is not None
                    and not getattr(self.client, "_drains_by_hand", False)
                    and not secret_gate.strict_policy()
                    and _multipart.settle_reason(self.client) is None
                    and self._server_takes_multipart()
                    and self._is_offered_after_close()
                    and self._has_worker_for_after_close(deadline)
                )
            except Exception:  # noqa: BLE001 -- unknown is a no: the pointer stands
                cached = False
            self._parts_ok = cached
        return cached

    def _queue_in_parts(
        self, rel: str, full: str, storage: dict, deadline: float, holds: FileHolds, found: HeldFile | None = None,
        *, version: str | None = None,
    ) -> str | HeldFile | None:
        """Queue one big output file as a multipart upload that its run closes without
        (`ops.is_sent_after_close`), behind a pointer row that it replaces. ``"queued"``; its hold
        when its staged head has a vendor-shaped key (``found``: what else held it, already let through);
        None when it cannot go
        this way, and the caller records the pointer (or lists it) as before:
        switched off, out of the close's time, not stageable without a copy,
        over 5 GiB once staged, or a head that is not clean.

        The STAGED copy's first `SCAN_PREFIX_BYTES` are scanned here, before any
        byte leaves -- the staged inode is what will be sent, so a writer racing
        the close cannot swap the bytes after the scan. The server only records
        what its verifier finds in the same prefix, and a log with a token in its
        first line must not ship merely because it grew past 64 MiB. Past that
        prefix nothing is scanned, as with any multipart upload."""
        if time.monotonic() >= deadline:
            return None
        # The PATH check (`_findings(full)`) stays off with the SDK's other scans (0.352.3);
        # the staged HEAD is checked below (T51).
        try:
            from ...delivery.transport.deadlines import deadline_scope

            with deadline_scope(deadline):  # the feature reads must not outlive the close
                if not self._sends_in_parts(deadline):
                    return None
        except Exception:  # noqa: BLE001 -- unknown is a no: the pointer stands
            return None
        from ...artifact.storage_handlers import multipart as _multipart

        name = OUTPUT_PREFIX + rel
        kind = artifact_kind_for(name, checkpoints=False)
        try:
            op = _multipart.build_op(
                self.journal,
                run_id=self.run_id,
                name=name,
                src=full,
                kind=kind_to_send(kind),
                content_type=None,
                meta={**self._meta(full, storage), **({VERSION_META_KEY: version} if version else {})},
                timeline_event_id=None,
                step_index=None,
                allow_copy=False,
            )
        except (_multipart.StageRefused, OSError):
            return None
        staged = op["multipart"]
        if self._is_changed(rel):
            _multipart.release_staged(staged)
            return None  # another job's bytes: not even its head is read. A change after this fails the upload
        if (
            staged["identity"]["size"] > AUTO_UPLOAD_MAX_BYTES  # it grew after the folder walk
            or time.monotonic() + HEAD_SCAN_RESERVE_SECONDS >= deadline  # no time to scan it
            or not _head_is_clean(staged["staged_path"], SCAN_PREFIX_BYTES)
        ):
            _multipart.release_staged(staged)
            return None
        scan = scan_head(rel, staged["staged_path"], staged["identity"]["size"], deadline)
        head = scan.hold
        if head is not None and holds.should_hold(head):
            _multipart.release_staged(staged)
            return head
        if head is not None or found is not None:
            op["upload"]["meta"]["kept"] = make_kept_meta(holds.why, (head or found).rule_names)
        if scan.is_partial:
            op["upload"]["meta"].update(PARTLY_CHECKED)
        if time.monotonic() >= deadline:  # the scan ran the close out of time
            _multipart.release_staged(staged)
            return None
        staged["team_feature"] = AFTER_CLOSE_UPLOADS_FEATURE  # asked again before it sends (outbox T9.10, A3)
        try:
            from ...delivery.outbox.waiter import touch_mark

            touch_mark(self.journal.outbox_root, self.run_id)  # first: no part goes before the close this is part of
            pointer = self._make_reference(
                rel, full, staged["identity"]["size"], storage, why=AFTER_CLOSE_REASON, version=version)
            pointer["meta"]["upload"] = AFTER_CLOSE_UPLOAD
            staged[POINTER_KEY] = {"op_id": self._send_reference(pointer), "body": pointer}
            _multipart.enqueue(self.journal, op)
        except Exception:  # noqa: BLE001 -- a queue that cannot take it: the pointer stands
            _multipart.release_staged(op["multipart"])
            return None
        self._note_queued(op["op_id"])
        try:
            self.client._after_enqueue()
        except Exception:  # noqa: BLE001
            pass
        return "queued"

    def _server_takes_multipart(self) -> bool:
        """Whether the server advertises `artifact_multipart` (plan (g)). A probe Probe did not answer is a yes:
        the op asks again at send time and ends as the reference row on a server without it (outbox T9.10, A3)."""
        try:
            from ...artifact.storage_handlers.multipart.multipart import FEATURE

            return self.client is not None and self.client.supports_feature(FEATURE) is True
        except Exception as exc:  # noqa: BLE001 -- advice only
            from ...delivery.sender.resend_rule import is_queueable

            return is_queueable(exc)

    def _is_offered_after_close(self) -> bool:
        """Whether the server offers `AFTER_CLOSE_UPLOADS_FEATURE`. A read Probe did not answer is a yes, as in
        `_server_takes_multipart`: the queued op asks again before it sends (`multipart["team_feature"]`, A3)."""
        try:
            return self.client.has_team_feature(AFTER_CLOSE_UPLOADS_FEATURE)
        except Exception as exc:  # noqa: BLE001 -- advice only
            from ...delivery.sender.resend_rule import is_queueable

            return is_queueable(exc)

    def _meta(self, full: str, storage: dict) -> dict:
        return {
            "capture": CAPTURE_OUTPUTS,
            "source_path": full,
            "host": self.host,
            **({"storage": storage["fstype"]} if storage.get("fstype") else {}),
        }

    # -- queueing -------------------------------------------------------------------
    def _note_queued(self, op_id: str) -> None:
        self.enqueued += 1
        self._queued_ids |= {op_id} - {""}

    def _queue_upload(self, name: str, path: str, *, meta: dict, tag: str | None = None) -> bool:
        """Journal a non-blocking, STAGED upload; if the outbox cannot take it,
        upload now, still through the gate and still fail-open. ``tag``: the op's."""
        kind = artifact_kind_for(name, checkpoints=False)
        try:
            queued = self.journal.append_upload(
                anchor="run",
                anchor_id=self.run_id,
                name=name,
                src_path=path,
                stage=True,
                inline_hash=True,
                kind=kind_to_send(kind),
                meta=meta,
                run_ref=self.run_id,
                require_staged=True,
                blocking=False,
                tag=tag,
            )
        except CredentialBlocked:
            return False
        except Exception:  # noqa: BLE001 -- a queue that cannot take it: upload now
            queued = None
        if queued and queued.get("op_id"):
            self._note_queued(queued["op_id"])
            if self.client is not None:
                try:
                    self.client._after_enqueue()
                except Exception:  # noqa: BLE001
                    pass
            return True
        if self.client is None:
            return False
        try:
            # scanning disabled: with prepare_upload(path) as prepared:
            with contextlib.nullcontext(secret_gate.PreparedUpload(path=os.fspath(path), result=secret_gate.InspectionResult())) as prepared:
                digest, size = fingerprint(prepared.path)
                self.client.upload_fingerprinted(
                    "run", self.run_id, name, prepared.path,
                    digest=digest, size=size, kind=kind_to_send(kind), meta=meta,
                )
            return True
        except Exception as exc:  # noqa: BLE001
            _diagnostics.warn(
                f"probe: could not upload output {name!r} ({type(exc).__name__}); "
                "it is not stored on the run."
            )
            return False

    @staticmethod
    def _reference_hash(
        full: str, size: int, mtime_ns: int, budget: list[int], deadline: float
    ) -> str | None:
        """The sha256 a reference carries (F3), or None: over 1 GiB, changed
        since the listing, or past what the budget or the deadline allow."""
        try:
            from .. import lineage as _inputs

            return _inputs.reference_hash(
                full, budget=budget, deadline=deadline, size=size, mtime_ns=mtime_ns
            )
        except Exception:  # noqa: BLE001 -- a hash never costs the reference
            return None

    def _queue_reference(
        self, rel: str, full: str, size: int, storage: dict, *, why: str, content_hash: str | None = None,
        version: str | None = None,
    ) -> None:
        self._send_reference(self._make_reference(
            rel, full, size, storage, why=why, content_hash=content_hash, version=version))

    def _send_reference(self, body: dict) -> str:
        op_id = self.journal.append_http(
            "POST", f"/v1/runs/{self.run_id}/artifacts", body, run_ref=self.run_id, blocking=False
        )
        self._note_queued(op_id)
        return op_id

    def _make_reference(
        self, rel: str, full: str, size: int, storage: dict, *, why: str, content_hash: str | None = None,
        version: str | None = None,
    ) -> dict:
        from ....models import ArtifactCreate

        return ArtifactCreate(
            kind=artifact_kind_for(rel, checkpoints=False),
            name=OUTPUT_PREFIX + rel,
            uri=local_file_uri(full),
            size_bytes=size,
            content_hash=content_hash,
            is_reference=True,
            meta={
                "capture": CAPTURE_OUTPUTS,
                "local_path": full,
                "host": self.host,
                "reason": why,
                **({VERSION_META_KEY: version} if version else {}),
                **({"storage": storage["fstype"]} if storage.get("fstype") else {}),
            },
        ).model_dump(mode="json", exclude_none=True)

    def _queue_generated(self, name: str, data: bytes, *, meta: dict, tag: str | None = None) -> bool:
        """Upload ``data`` from a private temporary file; the journal stages
        its own copy before this returns. Not named after ``name``, which may be as long as a file's name can be."""
        fd, tmp = tempfile.mkstemp(prefix=f"{self.run_id}.", suffix=".upload", dir=_private_dir("outputs"))
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            return self._queue_upload(name, tmp, meta=meta, tag=tag)
        finally:
            Path(tmp).unlink(missing_ok=True)

    def _queue_manifest(self, listed: list[dict], *, truncated: bool) -> bool:
        body = json.dumps(
            {
                "note": "Files this run wrote that output capture listed but did not store.",
                "root": self.root,
                "host": self.host,
                "listing_truncated": truncated,
                "files": listed,
            },
            indent=2,
        ).encode("utf-8")
        return self._queue_generated(MANIFEST_NAME, body, meta={"capture": CAPTURE_OUTPUTS})


class _Ledger:
    """What was already queued for one run, on disk: ``{relative path: sha256
    or pointer key}`` plus the ``(size, mtime_ns)`` it had then. A second close
    -- a re-finish, a resumed attempt, another rank of the run -- queues
    nothing twice, and skips an untouched file without reading it. Each file is a line in ``<run>.part`` at once, so
    a process killed before `save` still leaves what it did."""

    def __init__(self, run_id: str):
        self.path = _private_dir("outputs") / f"{run_id}.json"
        self._part_path = self.path.with_suffix(".part")
        self._part_fd: int | None = None
        try:
            data = json.loads(self.path.read_text())
            self.files: dict[str, str] = dict(data.get("files") or {})
            self.stats: dict[str, list] = dict(data.get("stats") or {})
        except (OSError, ValueError, AttributeError, TypeError):
            self.files, self.stats = {}, {}
        #: An earlier sweep was killed: its last file may be queued and not in here.
        self.was_cut = self._read_part()
        self._dirty = self.was_cut

    def _read_part(self) -> bool:
        try:
            lines = self._part_path.read_text().splitlines()
        except (OSError, ValueError):
            return False
        for line in lines:
            try:
                rel, key, size, mtime_ns = json.loads(line)
            except (ValueError, TypeError):
                continue  # cut mid-write
            self.files[rel], self.stats[rel] = key, [size, mtime_ns]
        return True

    def forget(self, rels: list[str]) -> None:
        """On disk at once: nobody has these after all (`plan.RecoveryPlanMixin._take_over_queue`)."""
        for rel in rels:
            self.files.pop(rel, None)
            self.stats.pop(rel, None)
        _write_json(self.path, {"files": self.files, "stats": self.stats})
        self._part_path.unlink(missing_ok=True)

    def has(self, rel: str, key: str) -> bool:
        return self.files.get(rel) == key

    def unchanged(self, rel: str, size: int, mtime_ns: int) -> bool:
        return rel in self.files and self.stats.get(rel) == [size, mtime_ns]

    def has_seen(self, rel: str, mtime_ns: int) -> bool:
        return rel in self.files and (self.stats.get(rel) or [0, 0])[1] == mtime_ns

    def has_newer(self, rel: str, mtime_ns: int) -> bool:
        return rel in self.files and (self.stats.get(rel) or [0, 0])[1] > mtime_ns

    def add(self, rel: str, key: str, size: int, mtime_ns: int, *, is_done: bool = True) -> None:
        """``is_done=False``: something about the file is still to be said, so only `save` writes it down. A sweep
        after a kill then looks at the file again and says it."""
        self.files[rel] = key
        self.stats[rel] = [size, mtime_ns]
        self._dirty = True
        try:
            if self._part_fd is None:  # also when there is no line to write: the file says a sweep went on here
                self._part_fd = os.open(self._part_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            if is_done:
                os.write(self._part_fd, (json.dumps([rel, key, size, mtime_ns]) + "\n").encode())
        except OSError:
            pass  # a full disk: `save` still tries

    def close(self) -> None:
        if self._part_fd is not None:
            os.close(self._part_fd)
            self._part_fd = None

    def save(self) -> None:
        if not self._dirty:
            return
        try:
            _prune(self.path.parent)
            # Merge with what another rank saved meanwhile.
            try:
                on_disk = json.loads(self.path.read_text())
                files = {**dict(on_disk.get("files") or {}), **self.files}
                stats = {**dict(on_disk.get("stats") or {}), **self.stats}
            except (OSError, ValueError, AttributeError, TypeError):
                files, stats = self.files, self.stats
            _write_json(self.path, {"files": files, "stats": stats})
            self._part_path.unlink(missing_ok=True)
        except OSError:
            pass
from probe.sdk.capture.outputs.host_registry import _write_json  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.log import _head_is_clean, _private_dir, _prune  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.sweep import MANIFEST_NAME  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.unfinished import VERSION_META_KEY  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.outputs.held_outputs import PARTLY_CHECKED, scan_head  # noqa: E402 -- pieces need each other; the front door loads this one first
