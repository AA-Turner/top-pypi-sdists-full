"""CatalogOpsMixin: queue a dataset for the catalog -- its manifest, and the bytes of one Probe hosts."""

from __future__ import annotations

import os
import re
import uuid
from pathlib import Path

from probe.foundation.durable.durable import fsync_directory
from probe.sdk import errors


def _save_new_file(path: Path, data: bytes) -> None:
    """``data`` at ``path`` (0600), synced, by a temp file renamed into place: no reader sees it half written.
    Its folder (one level, never the queue's own) is made when missing."""
    path.parent.mkdir(exist_ok=True, mode=0o700)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    fsync_directory(path.parent)


class CatalogOpsMixin:
    """Part of Journal: its methods run with `self` the Journal; fold_parts() copies them into Journal."""

    def catalog_manifest_path(self, op_id: str) -> Path:
        """Where a queued catalog manifest's gzip bytes wait (`CATALOG_MANIFEST`)."""
        return self.dir / "catalog" / f"{op_id}.json.gz"

    def append_catalog_manifest(
        self, digest: str, gz: bytes, *, run_ref: str | None = None, lane: str | None = None
    ) -> str:
        """Queue `PUT /v1/catalog/manifests/{digest}` with ``gz`` as its body. The bytes are
        written (and synced) before the op naming them, so no op points at a missing file.
        ``run_ref``: the run that made it (a `local:` run's hosted dataset, bound when its create lands);
        ``lane``: the lane it rides (`ops.get_dataset_lane`). Returns the op id."""
        if not re.fullmatch(r"[0-9a-f]{64}", digest or ""):
            raise errors.ValidationError(f"not a manifest digest: {digest!r}", status=422)
        op = self._base_op(CATALOG_MANIFEST, run_ref)
        op["digest"] = digest
        if lane:
            op["lane"] = lane
        path = self.catalog_manifest_path(op["op_id"])
        self._ensure()
        self._retry_if_folder_gone(lambda: _save_new_file(path, bytes(gz)))
        try:
            from ... import outbox as outbox_worker

            outbox_worker.ready_for(CATALOG_MANIFEST, str(self.dir))
        except Exception:  # noqa: BLE001 -- a nudge, never a condition
            pass
        return self._append(op)

    def append_catalog_host(
        self, door: dict, files: list[dict], *, after: dict, run_ref: str | None = None, lane: str | None = None
    ) -> str:
        """Queue a hosted dataset's bytes (`CATALOG_HOST`, outbox T9.22). ``door``: the hosting door's
        `{name, manifest_hash}`; ``files``: one `{blob, size_bytes, relpath, path}` per distinct blob, each copied
        into `blobs/.host-<sha256>` (`get_host_blob_name`) and checked against it; ``after``: the queued manifest it
        follows; ``run_ref``: the run that made them (a `local:` run's); ``lane``: the lane it rides. One op names them all and publishes them with
        itself, whatever their number. Returns its op id;
        raises `OutboxFull` when the disk has no room for the copies, ValueError when a file changed after it was
        hashed (nothing queued either way)."""
        import shutil

        self._ensure()  # the outbox's folders exist 0700 before the copies land in `blobs/`
        total = sum(int(f["size_bytes"]) for f in files)
        try:
            free = self._retry_if_folder_gone(lambda: shutil.disk_usage(self.blobs_dir).free)
            room = free - total - self._free_floor()
        except OSError:
            room = 0  # unmeasurable is no breach (`_staging_headroom`)
        if room < 0:
            raise OutboxFull(f"low disk: staging the dataset's {total} bytes would leave less than the "
                             f"{self._free_floor()}-byte floor free on {self.blobs_dir} (PROBE_OUTBOX_MIN_FREE_BYTES)")
        lead = self._base_op(CATALOG_HOST, run_ref)
        lead[HOST_KEY] = {**door, "files": [{k: f[k] for k in ("blob", "size_bytes", "relpath")} for f in files]}
        lead[AFTER_KEY] = dict(after)
        if lane:
            lead["lane"] = lane
        staged: list[tuple[Path, str]] = []
        try:
            for f in files:
                with open(f["path"], "rb") as source:
                    staged.append((self.stage_blob(source, lead["op_id"], digest=f["blob"],
                                                   size_bytes=int(f["size_bytes"])), f["blob"]))

            def publish() -> None:
                for (staging, digest), copied in zip(staged, files):
                    def stage_again(staging: Path = staging, copied: dict = copied) -> None:
                        self._stage_file_again(copied["path"], staging, digest=copied["blob"],
                                               size_bytes=int(copied["size_bytes"]))

                    self.publish_blob(staging, get_host_blob_name(digest), restage=stage_again)

            self._ask_worker_for(CATALOG_HOST)
            return self._append(lead, before_write=publish, headroom_checked=True)
        finally:
            for staging, _digest in staged:
                staging.unlink(missing_ok=True)  # published ones are renamed away; a failed append leaves no copy


from probe.sdk.delivery.ops.ops import AFTER_KEY, CATALOG_HOST, CATALOG_MANIFEST, HOST_KEY, get_host_blob_name  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.headroom import OutboxFull  # noqa: E402 -- pieces need each other; the front door loads this one first
