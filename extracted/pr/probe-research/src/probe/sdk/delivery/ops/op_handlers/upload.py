"""UploadOpHandler: deliver a byte upload from its blob, and record a reference row when the server refuses it for good."""

from __future__ import annotations
from typing import TYPE_CHECKING, Any

from probe.generated.code_state import CODE_DIFF_KIND
from probe.sdk.delivery.ops.ops import POINTER_KEY, is_sent_after_close
from probe.sdk.keep_secrets import WITHHELD_PATH, should_withhold_path, use_keep_reason

if TYPE_CHECKING:
    from probe.sdk.delivery.journal.journal import Journal


def _record_upload_fallback(journal: "Journal", client: Any, op: dict) -> bool:
    """Record a reference artifact for an upload the server refused for good, as the sync path does;
    returns whether the row landed (only then does the op stop holding the run's close). Best
    effort: it runs while handling a failure."""
    shaped = _upload_fallback_request(op)
    if shaped is None:
        return False  # only runs carry the reference-artifact shape
    path, body = shaped
    try:
        client.transport.request("POST", path, json_body=body)
    except Exception:  # noqa: BLE001 -- a fallback may never break the drain
        return False
    return True


def _upload_fallback_request(op: dict) -> tuple[str, dict] | None:
    """(path, body) of the reference row `_record_upload_fallback` writes for
    an upload op, or None for an op that has no run to write it on, and for a code diff: the server takes no
    pointer for one, and the snapshot row behind it says what was not saved."""
    upload = op.get("upload") or {}
    anchor, anchor_id = upload.get("anchor"), upload.get("anchor_id")
    if anchor != "run" or not anchor_id or not upload.get("name") or upload.get("kind") == CODE_DIFF_KIND:
        return None
    if is_sent_after_close(op):
        # The run shows this file's path and size already: the same row, now with why the bytes never came.
        body = op["multipart"][POINTER_KEY]["body"]
        failed = {"upload": "failed", "upload_error": op.get("last_error")}
        return f"/v1/runs/{anchor_id}/artifacts", {**body, "meta": {**body["meta"], **failed}}
    source = upload.get("src_path") or ""
    # The op's own reason: this row is also made where no `op_handler` block is open (`probe outbox`).
    with use_keep_reason(op.get("keep_secrets")):
        is_withheld = bool(source) and should_withhold_path(source)
    body = {
        "kind": upload.get("kind") or "file",
        "name": upload["name"],
        "uri": f"file://{source}" if source and not is_withheld else None,
        "content_hash": upload.get("blob"),
        "size_bytes": upload.get("size_bytes"),
        "content_type": upload.get("content_type"),
        "is_reference": True,
        "timeline_event_id": upload.get("timeline_event_id"),
        "step_index": upload.get("step_index"),
        "coords": upload.get("coords") or None,  # the op's coordinate (#35)
        "labels": upload.get("labels") or None,
        "meta": {
            **(upload.get("meta") or {}),
            "local_path": WITHHELD_PATH if is_withheld else source,
            "upload": "failed",
            "upload_error": op.get("last_error"),
        },
    }
    # No `notes` (an older client's op may carry one): files carry none now, so it is
    # dropped here and in the upload replay (`_execute`).
    return f"/v1/runs/{anchor_id}/artifacts", {k: v for k, v in body.items() if v is not None}
