"""Many files of one run uploaded now, together: one presign and one confirm request for all of them, their PUTs in
parallel under the process's upload cap (harbor-turns-durable D10, U1). A file not stored that way is the caller's
to send alone (`log_artifact`), where its refusals, retries and holds are decided."""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any

from ...artifact.filetype import kind_to_send, name_with_extension
from ...artifact.hashing import fingerprint
from ...artifact.storage_handlers import multipart as _multipart
from ...artifact.storage_handlers import r2 as _upload_many
from ...secret_gate import check_upload
from ....models import UploadRequest


@dataclass(frozen=True)
class FileUpload:
    """One file to store on the run, as `log_artifact` takes it."""

    name: str
    path: str
    kind: str
    meta: dict = field(default_factory=dict)
    timeline_event_id: str | None = None
    step_index: int | None = None
    content_type: str | None = None


def upload_files_together(run: Any, files: list[FileUpload]) -> dict[int, dict]:
    """index -> its stored artifact row, for each file stored together. The rest (one the gate or the batch did not
    take cleanly, or every file on a server without the doors) is left to the caller. Never raises."""
    client = getattr(run, "_client", None)
    if (
        client is None
        or len(files) < 2
        or getattr(client, "_drains_by_hand", False)  # an offline run keeps its queue until `probe sync`
        or not _upload_many.enabled()
        or not _upload_many.available(client)
    ):
        return {}
    stored: dict[int, dict] = {}
    try:
        picked = [(index, item) for index, file in enumerate(files) if (item := _to_item(run, file)) is not None]
        if len(picked) < 2:
            return {}
        run._progress.bump()  # an upload is work done (2.8), as `log_artifact` counts it
        for timeline_event_id in sorted({files[index].timeline_event_id for index, _ in picked if files[index].timeline_event_id}):
            run._flush_for_event(timeline_event_id)  # a cited event lands before the presign (else 422: the file goes alone)
        with ThreadPoolExecutor(max_workers=_upload_many.PUTS_AT_ONCE, thread_name_prefix="probe-upload") as pool:
            for start in range(0, len(picked), _upload_many.MANY_MAX):
                chunk = picked[start : start + _upload_many.MANY_MAX]
                landed = _upload_many.send(client, str(run.id), [item for _, item in chunk], pool)
                if landed is None:  # no doors on this server: every file goes alone
                    break
                for position, row in landed.items():
                    index, item = chunk[position]
                    run._note_logged(files[index].path, item.digest)
                    stored[index] = row
    except Exception:  # noqa: BLE001 -- what did not land goes alone
        pass
    return stored


def _to_item(run: Any, file: FileUpload) -> _upload_many.Item | None:
    """``file`` as a batch item (the per-row presign's body), or None to send it alone: not a regular small file,
    or one the gate refuses (alone, `log_artifact` records the refusal)."""
    try:
        if not os.path.isfile(file.path) or _multipart.over_threshold(file.path):
            return None
        check_upload(file.path)
        digest, size = fingerprint(file.path)
        if size > _upload_many.ITEM_MAX_BYTES:
            return None
        name = name_with_extension(file.name, file.path)
        meta = dict(file.meta)
        for key, value in run._write_marks(file.path).items():
            meta.setdefault(key, value)
        body = UploadRequest(
            name=name,
            content_hash=digest,
            size_bytes=size,
            content_type=file.content_type,
            timeline_event_id=file.timeline_event_id,
            step_index=file.step_index,
            kind=kind_to_send(file.kind),
            meta=meta or None,
        ).model_dump(mode="json", exclude_none=True)
    except Exception:  # noqa: BLE001 -- alone, `log_artifact` meets it and decides
        return None
    return _upload_many.Item(path=file.path, digest=digest, size=size, content_type=file.content_type, body=body)
