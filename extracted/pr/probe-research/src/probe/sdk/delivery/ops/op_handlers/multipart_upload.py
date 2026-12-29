"""MultipartUploadHandler (OpHandler): one deadline-bounded slice of work on a queued multipart_upload op."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from .... import errors
from ....artifact.anchors import Anchor
from .....foundation.durable.durable import write_text_atomic
from ..ops import is_sent_after_close
#: Wall clock one drain visit may spend sending parts before it saves and yields, so the
#: rest of the queue is never more than this far behind.
SLICE_SECONDS = 20.0
#: The same for a big captured output, which no run waits for: a `finish()` that begins meanwhile waits this long at
#: most, and for the parts then in flight.
AFTER_CLOSE_SLICE_SECONDS = 5.0


def execute_op(journal: Any, client: Any, op_path: Path, op: dict) -> dict | None:
    """The drain's hook (`journal._execute`): one slice of work. An op a closing
    `finish()` is seeing through (``until: verifying``) is done once the server has every byte.
    A fenced drain (the spill import) hashes inline: its process ends with the pass (E40). A taken home copy's upload
    is pointed at its file here first (`resume_from_source`)."""
    from ...journal.uploads import is_drain_fenced

    def save() -> None:
        write_text_atomic(op_path, json.dumps(op, indent=2) + "\n", mode=0o600)

    resume_from_source(op, save, client)  # a taken home copy's upload: its file on this machine, or a dead letter
    state = op.get("multipart") or {}
    if not state.get("upload_id"):
        _check_server_takes_parts(client, op)
    until = state.get("until")
    slice_seconds = AFTER_CLOSE_SLICE_SECONDS if is_sent_after_close(op) else SLICE_SECONDS
    return advance(
        client,
        op,
        save,
        deadline=min(time.monotonic() + slice_seconds, get_last_start()),
        wait_for_verify=until != "verifying",
        should_hash_inline=is_drain_fenced(),
        journal=journal,
        can_abort=not _is_adopted(op),
    )


def _is_adopted(op: dict) -> bool:
    """Whether ``op``'s credential was adopted by the stored login: a DELETE never goes out with it (E6). True while
    the home cannot say (its read is bounded: `home_look.use_bounded_home_reads`)."""
    from .....foundation.durable.home_look import HomeNotAnswering, use_bounded_home_reads
    from ...outbox.drain.adoption import adopted_account
    from ...outbox.drain.credentials import op_credential

    fingerprint = op_credential(op)[0]
    try:
        with use_bounded_home_reads():
            return bool(fingerprint) and adopted_account(fingerprint) is not None
    except HomeNotAnswering:
        return True


def _check_server_takes_parts(client: Any, op: dict) -> None:
    """Before an upload starts: an op queued while Probe could not say whether it takes parts (outbox T9.10, A3)
    asks now, the team's switch too for output capture. Only an answer that lacks the feature is a "no": the server
    or team known to lack it refuses it for good, so the drain records its reference row (`_record_upload_fallback`).
    Any failed read raises as it is and the drain classifies it as for every op: Probe not answering waits, and a
    401/403 parks the queue for a fresh login with the staged bytes kept (review of #6853, N1)."""
    anchor = (op.get("upload") or {}).get("anchor") or Anchor.RUN.value
    feature = FEATURE if anchor == Anchor.RUN.value else ANCHORED_FEATURE
    if not client.supports_feature(feature):
        raise errors.ValidationError(f"this Probe server takes no multipart uploads ({feature})", status=422)
    team_feature = (op.get("multipart") or {}).get("team_feature")  # output capture's per-team switch
    if not team_feature:
        return
    if not client.has_team_feature(team_feature):  # an old server's 404 is a "no" (`_fetch_team_features`)
        raise errors.ValidationError(f"this team does not upload files in parts ({team_feature})", status=422)


from probe.sdk.artifact.storage_handlers.multipart.parts import get_last_start  # noqa: E402 -- as below
from probe.sdk.artifact.storage_handlers.multipart.repoint import resume_from_source  # noqa: E402 -- as below
from probe.sdk.artifact.storage_handlers.multipart.multipart import ANCHORED_FEATURE, FEATURE, advance  # noqa: E402 -- pieces need each other; the front door loads this one first
