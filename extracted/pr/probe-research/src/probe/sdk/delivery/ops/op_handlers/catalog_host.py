"""CatalogHostHandler (OpHandler): a hosted dataset's bytes queued while Probe did not answer, sent by the drain
through the hosting door from their copies in `blobs/`, behind the manifest and ahead of the registration (T9.22)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .... import errors
from ..ops import HOST_KEY, get_host_blob_name
from .....foundation.durable.durable import write_text_atomic

if TYPE_CHECKING:
    from probe.sdk.delivery.journal.journal import Journal

#: How long one drain visit waits for Probe to verify the large blobs it sent: one status read, then the op is
#: left for a later pass (`OpInProgress`), since the drain's pass is serial and a wait here holds every lane.
VERIFY_SECONDS = 0.0
#: How soon a later pass looks again while Probe verifies.
VERIFY_RETRY_SECONDS = 30.0
#: Wall clock one visit may spend starting blob sends before it yields to the other lanes (`MoreToSend`), as a
#: multipart upload's slice (`multipart_upload.SLICE_SECONDS`): the next pass asks the door for the rest. One
#: blob always goes, and a blob once started is sent whole.
SLICE_SECONDS = 20.0
#: On the lead, while Probe verifies: `{sha256: multipart upload id}` sent and not yet verified.
VERIFYING_KEY = "verifying"


def deliver_host(journal: Journal, client: Any, op_path: Path, op: dict) -> None:
    """Send what Probe lacks of the lead's files from `blobs/`, one slice per visit. Raises `OpInProgress` while
    Probe still verifies or files are left to send (the progress saved on the op), a `ValidationError` for a copy
    gone from `blobs/` or an upload Probe refused (the uploads it waited on forgotten, so a retry asks the door
    again), else the server's error."""
    import time

    from probe.sdk.catalog.hosting import MoreToSend, StillVerifying, send_missing
    from probe.sdk.catalog.refs import CatalogRefused
    from ...outbox.drain.report import OpInProgress

    host = op.get(HOST_KEY) if isinstance(op.get(HOST_KEY), dict) else {}
    name, digest = host.get("name"), host.get("manifest_hash")
    if not isinstance(name, str) or not isinstance(digest, str):
        raise errors.ValidationError(f"hosting op {op.get('op_id')} names no dataset or manifest", status=422)
    files = _read_files(journal, op, host)
    by_hash = {str(f.content_hash): f for f in files}
    pending = host.get(VERIFYING_KEY) if isinstance(host.get(VERIFYING_KEY), dict) else {}
    verifying = [(str(upload_id), by_hash[blob]) for blob, upload_id in pending.items() if blob in by_hash]
    try:
        send_missing(client, name, digest, files, verifying=verifying, verify_seconds=VERIFY_SECONDS,
                     deadline=time.monotonic() + SLICE_SECONDS)
    except StillVerifying as exc:
        _save(op_path, op, host, {str(f.content_hash): upload_id for upload_id, f in exc.pending})
        raise OpInProgress(str(exc), retry_after=VERIFY_RETRY_SECONDS) from None
    except MoreToSend as exc:
        _save(op_path, op, host, {})
        raise OpInProgress(str(exc), retry_after=None) from None
    except CatalogRefused as exc:
        # A failed or forgotten upload is never waited on again: `probe outbox retry` sends that blob anew.
        _save(op_path, op, host, {})
        raise errors.ValidationError(f"Probe would not host dataset {name}: {exc}", status=422) from None
    return None


def _read_files(journal: Journal, op: dict, host: dict) -> list[Any]:
    """The lead's files as the hosting code reads them, each at its copy in `blobs/` (never a path the op names).
    A copy gone from `blobs/` is a `ValidationError`: nothing can send it now."""
    from probe.sdk.catalog.manifest import ManifestFile
    from ...journal.contract import is_blob_name
    from ...journal.uploads import need_staged_bytes

    files = []
    for item in host.get("files") or ():
        blob = item.get("blob") if isinstance(item, dict) else None
        size = item.get("size_bytes") if isinstance(item, dict) else None
        if not is_blob_name(blob) or not isinstance(size, int):
            raise errors.ValidationError(f"hosting op {op.get('op_id')} names a malformed file", status=422)
        path = need_staged_bytes(journal.blobs_dir / get_host_blob_name(blob))
        if not path.is_file():
            raise errors.ValidationError(f"the queued copy of {item.get('relpath')} is gone from {path}", status=422)
        files.append(ManifestFile(relpath=str(item.get("relpath") or blob), size_bytes=size, content_hash=blob,
                                  full=str(path)))
    return files


def _save(op_path: Path, op: dict, host: dict, verifying: dict) -> None:
    """Write down which sent blobs Probe still verifies, so the next pass waits for them and never sends them
    again; none (``{}``) once they are verified or refused."""
    if not verifying and not host.get(VERIFYING_KEY):
        return
    host[VERIFYING_KEY] = verifying
    op[HOST_KEY] = host
    write_text_atomic(op_path, json.dumps(op, indent=2) + "\n", mode=0o600)
