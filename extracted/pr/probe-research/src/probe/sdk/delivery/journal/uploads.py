"""UploadQueueMixin: queue byte uploads (staged, fingerprinted) and keep the content-addressed blob store."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import secrets
import time
from typing import BinaryIO, Callable

from probe.foundation.durable.durable import file_lock, fsync_directory
from probe.sdk.artifact.hashing import fingerprint
from probe.sdk.delivery.journal.artifact_names.artifact_names import refuse_unsendable_name
from probe.sdk.delivery.journal.contract import has_plain_names
from probe.sdk.secret_gate import check_upload, read_source, strict_policy


def snapshot_file(source, destination, *, verbatim: bool = False) -> str:
    """`secret_gate.safe_snapshot_file` with its redaction pass removed (scanning disabled):
    copy `source` to `destination` byte for byte and return the sha256 of the bytes read."""
    del verbatim  # only steered the redaction pass
    raw = read_source(source)
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return hashlib.sha256(raw).hexdigest()


#: The outbox a fenced caller's drain drains (`set_fenced_root`): it sends only bytes staged there.
_FENCED_ROOT: list = []


def set_fenced_root(directory: str) -> None:
    """This drain serves a fenced caller (`env.CALLER_FENCED_ENV`, H1): from now on it sends only
    bytes staged in `directory`'s own stores (`need_staged_bytes`), never a file an op names."""
    _FENCED_ROOT[:] = [os.path.realpath(directory)]


def is_drain_fenced() -> bool:
    from probe.foundation.service_api.env import CALLER_FENCED_ENV

    return bool(_FENCED_ROOT) or os.environ.get(CALLER_FENCED_ENV) == "1"


def need_staged_bytes(path: str | Path) -> Path:
    """`path`, when this drain may send its bytes: always, unless it serves a fenced caller (H1).
    Then only a regular file (never a link) in its outbox's `blobs/` or `multipart/staged/`, by
    its real path: an op the caller wrote may name `~/.aws/credentials`, or a link to it, as its
    source. ValidationError otherwise (the op is dead-lettered, nothing is read)."""
    from ... import errors

    path = Path(path)
    if not is_drain_fenced():
        return path
    if not _FENCED_ROOT:
        raise errors.ValidationError("a fenced caller's drain names no outbox", status=422)
    root = _FENCED_ROOT[0]
    try:
        is_link = path.is_symlink() or not path.is_file()
    except OSError:
        is_link = True
    real = os.path.realpath(path)
    parent = os.path.dirname(real)
    is_staged = os.path.basename(parent) == "blobs" or (
        os.path.basename(parent) == "staged" and os.path.basename(os.path.dirname(parent)) == "multipart")
    if is_link or not real.startswith(root + os.sep) or not is_staged:
        raise errors.ValidationError(
            f"a fenced caller's drain sends only bytes staged in its outbox, never {str(path)[:200]!r}", status=422)
    return Path(real)


#: How much `stage_blob` reads at a time.
_COPY_CHUNK_BYTES = 1 << 20


def _publish_blob(
    staging: Path, final: Path, *, is_addressed: bool, restage: Callable[[], object] | None = None
) -> None:
    """Give a staging blob its address under the append lock: dropped when an addressed one already holds those
    bytes, else renamed. Safe to run again (`_append`'s retry after a folder was deleted): the staging copy gone
    and the final one there is published already; both gone (the folder went with them), ``restage`` makes the
    staging copy again from its source first."""
    if is_addressed and final.exists():
        staging.unlink(missing_ok=True)  # dedup: bytes already staged
    else:
        try:
            os.replace(staging, final)
        except FileNotFoundError:
            if final.exists() and not staging.exists():
                pass  # an earlier try published it
            elif restage is None or staging.exists():
                raise
            else:
                restage()
                os.replace(staging, final)
    fsync_directory(final.parent)


class UploadQueueMixin:
    """Part of Journal: its methods run with `self` the Journal; fold_parts() copies them into Journal."""

    def append_upload(
        self,
        *,
        anchor: str,
        anchor_id: str | None,
        name: str,
        src_path: str,
        stage: bool = True,
        inline_hash: bool = False,
        content_type: str | None = None,
        kind: str | None = None,
        meta: dict | None = None,
        timeline_event_id: str | None = None,
        step_index: int | None = None,
        run_ref: str | None = None,
        require_staged: bool = False,
        correlation: str | None = None,
        expected_content_hash: str | None = None,
        blocking: bool = True,
        defer_scan: bool = False,
        verbatim: bool = False,
        lane: str | None = None,
        coords: dict | None = None,
        labels: dict | None = None,
        is_loss_owned: bool = False,
        tag: str | None = None,
    ) -> dict:
        """Queue a byte upload; returns ``{op_id, blob, size_bytes, staged, unstaged_reason}``.

        ``stage`` snapshots the file into the blob store (``inline_hash`` hashes the snapshot, never the
        live file); short of space it degrades to referencing the source, unless ``require_staged``:
        then nothing is queued and ``op_id`` is None. ``defer_scan`` copies into the waiting room and
        returns (``waiting`` True). ``verbatim`` refuses, never masks, a credential. ``blocking=False``
        does not hold the run's close. ``lane`` (optional on disk; an older drainer uses the run's)
        keeps an upload nothing is ordered after out of the run's lane, so its failures never hold
        the run's other writes. ``coords``/``labels``: a run file's coordinate, sent with its presign (only when
        set, so an older drainer reads the op as before). ``is_loss_owned``: the caller settles a refusal itself
        (`Journal._append`). ``tag``: stored on the op, never sent. DESIGN.md says why each exists."""
        _refuse_after_removal()
        refuse_unsendable_name({"upload": {"name": name}})  # every resend of it would be refused (T2)
        # scanning disabled: meta = default_scrub(meta)
        # `scrub_string`, not `scrub_text`: see `Client.upload`.
        # scanning disabled: name = scrub_string(name)
        if correlation is not None:
            return self._append_correlated_upload(
                correlation=correlation,
                expected_content_hash=expected_content_hash,
                anchor=anchor,
                anchor_id=anchor_id,
                name=name,
                src_path=src_path,
                content_type=content_type,
                kind=kind,
                meta=meta,
                timeline_event_id=timeline_event_id,
                step_index=step_index,
                run_ref=run_ref,
            )
        if self.receipt_enabled:
            raise ValueError("delivery-v1 requires an explicit correlation")
        check_upload(src_path)
        self._ensure()
        upload = {
            "anchor": anchor,
            "anchor_id": anchor_id,
            "name": name,
            "content_type": content_type,
            "kind": kind,
            "meta": meta,
            "timeline_event_id": timeline_event_id,
            "step_index": step_index,
            "src_path": os.path.abspath(src_path),
        }
        if verbatim:
            upload["verbatim"] = True
        if coords:
            upload["coords"] = coords
        if labels:
            upload["labels"] = labels
        # The strict policy keeps the full scan on the caller's thread, where it always was
        # (`read_upload_redacted`); only the quick check waits.
        if stage and defer_scan and not strict_policy():
            waiting = self._enqueue_waiting(
                upload, run_ref=run_ref, inline_hash=inline_hash, require_staged=require_staged,
                blocking=blocking,
            )
            if waiting is not None:
                return waiting
        op = self._base_op("upload", run_ref, anchor_run=get_anchor_run(upload))
        if not blocking:
            op["blocking"] = False
        if lane:
            op["lane"] = lane
        if tag:
            op["tag"] = tag
        unstaged_reason: str | None = None
        if stage:
            unstaged_reason = self._staging_headroom(src_path)
            if unstaged_reason is not None and is_drain_fenced():
                # A fenced caller's unstaged upload is refused by the service that drains it (H1): it stages down
                # to the small-op floor, or is dropped here, counted with a capture gap (B-8).
                unstaged_reason = self._staging_headroom(src_path, floor=self._get_data_floor())
                if unstaged_reason is not None and not require_staged:
                    raise OutboxFull(
                        f"low disk: no room to stage {name!r} in the outbox; a fenced caller's upload is never sent "
                        "from where it sits, so it is dropped"
                    )
            if unstaged_reason is not None:
                if require_staged:
                    # Refuse rather than degrade. No op is appended, so the caller's synchronous
                    # fallback is the ONLY writer: a queued op would upload the file twice and the
                    # drainer's later read of a rotated src_path would win.
                    return {
                        "op_id": None,
                        "blob": None,
                        "size_bytes": None,
                        "staged": False,
                        "unstaged_reason": unstaged_reason,
                    }
                # Degrade to referencing the source rather than refusing: enqueue is fail-open by
                # contract (it runs beside a training loop), so the op goes in and the drainer
                # reads the original bytes. If the source is gone the drain raises a 422: a dead
                # letter with a message, never a lost write nobody was told about, never a full disk.
                stage = False
        staged, publish, digest, size_bytes = self._stage_upload(
            op, src_path, stage=stage, inline_hash=inline_hash, verbatim=verbatim
        )
        op["upload"] = {
            **upload,
            "blob": digest,
            "staged": staged,
            "size_bytes": size_bytes,
            "unstaged_reason": unstaged_reason,
        }
        self._append(
            op,
            before_write=publish,
            unstaged_low_disk=1 if unstaged_reason is not None else 0,
            # `_staging_headroom` above already priced this write's disk cost and degraded to an
            # unstaged reference if there was no room. Re-checking the floor here would refuse the
            # very op that degrade produced.
            headroom_checked=True,
            is_loss_owned=is_loss_owned,
        )
        return {
            "op_id": op["op_id"],
            "blob": digest,
            "size_bytes": size_bytes,
            "staged": staged,
            "unstaged_reason": unstaged_reason,
        }

    def _append_correlated_upload(self, **upload) -> dict:
        """A correlated upload goes through the receipt queue (delivery-v1)."""
        if self.receipt_enabled:
            return self._receipt_upload(**upload)
        return self.get_receipt_queue()._receipt_upload(**upload)

    def _stage_upload(
        self, op: dict, src_path: str, *, stage: bool, inline_hash: bool, verbatim: bool
    ) -> tuple[bool, Callable[[], None] | None, str | None, int | None]:
        """Snapshot the file into a staging blob (hashed from the snapshot with ``inline_hash``), or,
        unstaged, hash the file as it sits. Returns (staged, publish, digest, size): ``publish``
        renames the staging blob to its address under the append lock."""
        staged = False
        publish = None
        digest: str | None = None
        size_bytes: int | None = None
        if stage:
            staging = self.blobs_dir / f".staging-{op['op_id']}"
            snapped = self._retry_if_folder_gone(lambda: snapshot_file(src_path, staging, verbatim=verbatim))
            if inline_hash:
                digest, size_bytes = fingerprint(str(staging))
            final = (
                self.blobs_dir / digest
                if digest is not None
                else self.blobs_dir / f"incoming-{op['op_id']}"
            )

            def stage_again() -> None:
                # Only when the staged copy went with a deleted folder: the op must carry the bytes first staged,
                # hashed by the snapshot itself whether or not the op names a digest (an unhashed upload too).
                if snapshot_file(src_path, staging, verbatim=verbatim) != snapped:
                    staging.unlink(missing_ok=True)
                    raise ValueError(f"{src_path} changed after it was staged, and its staged copy is gone")

            def publish() -> None:
                _publish_blob(staging, final, is_addressed=digest is not None, restage=stage_again)

            staged = True
        elif inline_hash:
            # UNSTAGED, so nothing redacts (as it never did): the drainer re-reads this path and
            # sends it as it sits (inspected first only under the block policy). The digest must
            # describe the file as it sits, or the guard refuses the very upload this policy exists
            # to save. (An earlier version fingerprinted the redacted bytes here and every such op
            # dead-lettered.) The server records what it finds.
            digest, size_bytes = fingerprint(src_path)
        return staged, publish, digest, size_bytes

    # -- blob store ---------------------------------------------------------
    def stage_blob(self, source: BinaryIO, op_id: str, *, digest: str, size_bytes: int) -> Path:
        """Copy ``source`` into a staging blob of op ``op_id`` (a name of its own: no lock is held), checked to be
        ``size_bytes`` bytes hashing to ``digest``; its path, for `publish_blob`. ValueError when they differ, or
        the copy fails (nothing left behind). A staging blob never published is swept by `gc_blobs`."""
        self._ensure()
        staging = self.blobs_dir / f".staging-{op_id}.{secrets.token_hex(8)}"
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
        fd = self._retry_if_folder_gone(lambda: os.open(staging, flags, 0o600))
        _copy_checked(source, fd, staging, digest=digest, size_bytes=size_bytes)
        return staging

    def _stage_file_again(self, path: str, staging: Path, *, digest: str, size_bytes: int) -> None:
        """`stage_blob` of the file at ``path`` again, to the same ``staging`` name: its staged copy went with a
        deleted folder before it was published (`_publish_blob`'s ``restage``)."""
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
        with open(path, "rb") as source:
            _copy_checked(source, os.open(staging, flags, 0o600), staging, digest=digest, size_bytes=size_bytes)

    def publish_blob(self, staging: Path, digest: str, *, restage: Callable[[], object] | None = None) -> None:
        """Give a `stage_blob` copy its address ``digest``: run under the append lock (`_append`'s
        ``before_write``). ``restage``: makes the copy again when it is gone (`_publish_blob`)."""
        _publish_blob(staging, self.blobs_dir / digest, is_addressed=True, restage=restage)


    def blob_path(self, op: dict) -> Path | None:
        """Where ``op``'s staged bytes are, or None: unstaged, or it names a blob or op id that is not one plain name
        (it would point outside `blobs/`, review of #6879 N1)."""
        upload = op.get("upload") or {}
        if not upload.get("staged") or not has_plain_names(op):
            return None
        if upload.get("blob"):
            return self.blobs_dir / upload["blob"]
        return self.blobs_dir / f"incoming-{op['op_id']}"

    def gc_blobs(self, *, staging_grace_seconds: float = 86_400.0) -> int:
        """Drop blobs no live or dead op references. Liveness is computed, not counted:
        crash-safe by construction. The references are decided INSIDE the append lock (codex: a
        stale set computed before the lock could delete a blob published while gc waited), but the
        full parse runs before it: under the lock only op files new since, unreadable then, or
        carrying an upload are read (a 500k-op parse held every `log()` ~20 s, PR #6098).
        Crash-orphaned ``.staging-*`` files older than the grace window are swept too, so an
        interrupted enqueue cannot leak a multi-GB snapshot forever."""
        children_removed = sum(
            child.gc_blobs(staging_grace_seconds=staging_grace_seconds)
            for child in self.namespaces()[1:]
        )
        if not self.blobs_dir.exists():
            return children_removed
        removed = 0
        # held/: a write set aside after its run stalled keeps its bytes (outbox/held, R9).
        folders = (self.ops_dir, self.failed_dir, self.dir / "held")
        # An op file never gains an upload (its kind is fixed): one without an upload now needs no
        # second read under the lock.
        plain = {folder: _find_names_without_upload(folder) for folder in folders}
        with file_lock(self.append_lock):
            referenced: set[str] = set()
            for folder in folders:
                for name in _list_op_names(folder):
                    if name in plain[folder]:
                        continue
                    try:
                        op = json.loads((folder / name).read_text())
                    except (OSError, ValueError):  # gone since the listing, or torn
                        continue
                    upload = (op.get("upload") or {}) if isinstance(op, dict) else {}
                    # A queued hosted dataset's op names every blob it sends (outbox T9.22).
                    referenced |= get_hosted_blobs(op)
                    if upload.get("staged"):
                        # BOTH possible names stay referenced: mid-drain, an op whose digest was just
                        # persisted may still hold its bytes under the incoming staging name (red team).
                        referenced.add(f"incoming-{op['op_id']}")
                        if upload.get("blob"):
                            referenced.add(upload["blob"])
            # An interrupted append can publish the intent before the op file. Preserve that
            # immutable snapshot until a terminal receipt exists.
            if self.receipt_enabled:
                for intent_path in self.intents_dir.glob("*.json"):
                    intent = self._read_intent(intent_path)
                    if (
                        intent
                        and not (self.dir / "discarded" / intent["op"]["queue_filename"]).exists()
                    ):
                        upload = intent["op"].get("upload") or {}
                        referenced |= get_hosted_blobs(intent["op"])
                        if upload.get("blob"):
                            referenced.add(upload["blob"])
            cutoff = time.time() - staging_grace_seconds
            for path in self.blobs_dir.iterdir():
                # `in`, not `startswith`: snapshot_file writes its temp as `.{dst.name}.{uuid}.tmp`,
                # so staging a blob named `.staging-<op>` yields `..staging-<op>.<uuid>.tmp`, a
                # DOUBLED dot the prefix test missed and the dotfile skip below swallowed. A SIGKILL
                # mid-copy leaked a checkpoint-sized file nothing would collect, the case the grace
                # sweep exists for. Blob names are hex digests, so they cannot collide with this.
                if ".staging-" in path.name:
                    try:
                        if path.stat().st_mtime < cutoff:
                            path.unlink(missing_ok=True)
                            removed += 1
                    except OSError:
                        pass
                    continue
                if path.name.startswith(".") and not path.name.startswith(HOST_BLOB_PREFIX):
                    continue
                if path.name not in referenced:
                    path.unlink(missing_ok=True)
                    removed += 1
        return removed + children_removed


def _copy_checked(source: BinaryIO, fd: int, staging: Path, *, digest: str, size_bytes: int) -> None:
    """Copy ``source`` into the new file ``staging`` open at ``fd``, checked to be ``size_bytes`` bytes hashing to
    ``digest``; ValueError when they differ, or the copy fails (nothing left behind)."""
    hasher, copied = hashlib.sha256(), 0
    try:
        with os.fdopen(fd, "wb") as stream:
            for chunk in iter(lambda: source.read(_COPY_CHUNK_BYTES), b""):
                copied += len(chunk)
                if copied > size_bytes:
                    break
                hasher.update(chunk)
                stream.write(chunk)
            stream.flush()
            os.fsync(stream.fileno())
        if copied != size_bytes or hasher.hexdigest() != digest:
            raise ValueError(f"the staged bytes are not the {size_bytes} bytes of sha256 {digest[:12]}")
    except BaseException:
        staging.unlink(missing_ok=True)
        raise


def get_hosted_blobs(op: object) -> set[str]:
    """The copies in `blobs/` a queued hosted dataset's op names (`ops.HOST_KEY`, `.host-<sha256>`), else none."""
    host = op.get(HOST_KEY) if isinstance(op, dict) else None
    files = host.get("files") if isinstance(host, dict) else None
    if not isinstance(files, list):
        return set()
    return {get_host_blob_name(f["blob"]) for f in files if isinstance(f, dict) and isinstance(f.get("blob"), str)}


def _list_op_names(folder: Path) -> list[str]:
    """The op file names in ``folder`` (none when it is missing), unparsed."""
    try:
        return [name for name in os.listdir(folder) if name.endswith(".json")]
    except FileNotFoundError:
        return []


def _find_names_without_upload(folder: Path) -> set[str]:
    """Op files in ``folder`` that parse and name no blob (no ``upload``, no hosted files): outside the append
    lock."""
    names: set[str] = set()
    for name in _list_op_names(folder):
        try:
            op = json.loads((folder / name).read_text())
        except (OSError, ValueError):
            continue
        if isinstance(op, dict) and "upload" not in op and HOST_KEY not in op:
            names.add(name)
    return names
from probe.sdk.delivery.journal.append import _refuse_after_removal, get_anchor_run  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.headroom import OutboxFull  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import HOST_BLOB_PREFIX, HOST_KEY, get_host_blob_name  # noqa: E402 -- pieces need each other; the front door loads this one first
