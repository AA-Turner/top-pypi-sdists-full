"""Upload one file a run captured before commit + diff snapshots held back (`probe run allow-file`, D14 c rev): its
exact bytes, as one capture row of that run. No new snapshot stores files."""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from typing import Any

from ... import errors
from ...capture import code as _snapshot
from ...secret_gate import check_upload

#: A presigned URL's query string is an hour of access to that object: never in a message.
_SIGNED_QUERY = re.compile(r"\?[^\s'\"]*")
#: `confirm`'s verdicts that a second upload cannot change.
_FINAL_VERDICTS = {
    "refused": "already an artifact of this run, not captured",
    "failed": "reaped by storage before the upload landed",
    "unknown": "no live artifact row for this file",
}


def upload_capture_file(
    client: Any, run_id: str, root: str, entry: dict, *, kept_rules: tuple[str, ...] = ()
) -> bool:
    """Store ``entry`` (`path, sha256, size, mode`) of ``root``; whether storage held its bytes already. The file is
    checked against its sha256 as it is read. Raises `RosError` when it did not land, after one retry of what a retry
    can fix. ``kept_rules``: what had held it, for the server's record of the override."""
    check_upload(os.path.join(root, entry["path"]))
    captured_at = datetime.now(timezone.utc).isoformat()
    item = {
        "name": _snapshot.wire_name(entry["path"]), "content_hash": entry["sha256"], "size_bytes": int(entry["size"]),
        "mode": "100755" if entry.get("mode") == "100755" else "100644",
        **({"kept_rules": list(kept_rules)} if kept_rules else {}),
    }  # fmt: skip
    reason = ""
    for is_retry in (False, True):
        slots = client.presign_capture_batch(run_id, [item], captured_at=captured_at).get("items") or [{}]
        slot = slots[0] or {}
        if slot.get("have"):
            return not is_retry
        if slot.get("error") or not (slot.get("artifact_id") and slot.get("upload_url")):
            raise errors.RosError(str(slot.get("error") or "no verdict from storage"))
        try:
            _put_file(client, root, entry, slot)
        except errors.BadArgument:
            raise  # the file changed under us: not storage's answer
        except errors.RosError as exc:
            reason = _SIGNED_QUERY.sub("?<signed>", str(exc))
            if not isinstance(exc, errors.TransportError) and (exc.status or 0) < 500 and exc.status not in (408, 429):
                raise errors.RosError(f"upload rejected: {reason}") from exc
            continue
        verdict = client.confirm_capture_batch([slot["artifact_id"]])
        if slot["artifact_id"] in (verdict.get("confirmed") or []):
            return False
        for bucket, why in _FINAL_VERDICTS.items():
            if slot["artifact_id"] in (verdict.get(bucket) or []):
                raise errors.RosError(why)
        reason = "not confirmed by storage"
    raise errors.RosError(reason)


def _put_file(client: Any, root: str, entry: dict, slot: dict) -> None:
    verdict, stream = _snapshot.open_verified_file(root, entry)
    if verdict != "ok" or stream is None:
        raise errors.BadArgument(f"{entry['path']} {verdict} while it was read", argument="path")
    with stream:
        client.transport.put_fileobj(
            slot["upload_url"], stream, size=int(entry["size"]), content_type="application/octet-stream",
            headers=slot.get("upload_headers") or None,
        )  # fmt: skip
