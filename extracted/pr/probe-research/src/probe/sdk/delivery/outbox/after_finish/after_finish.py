"""When a drain gives up on a finished run's exit-time log copy (`ops.is_after_finish`, B2), and where its bytes then
stay. It gives up only on a sure answer; anything else leaves the copy queued. Why: `outbox/DESIGN.md`."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any

from probe.foundation.durable.durable import fsync_directory, snapshot_file
from probe.sdk import errors
from probe.sdk.delivery.ops.ops import AFTER_FINISH_KEEP_SECONDS, is_after_finish

#: In `discarded/`: each given-up copy's bytes, `<its op file's stem>.log`. `gc_blobs` never looks there, and a
#: credential queue's folder, blobs included, is deleted once idle.
_BYTES_FOLDER = "after_finish"


def is_refused_for_itself(exc: BaseException, verdict: str) -> bool:
    """Whether Probe refused this upload for good, or its run token ended. Never a 401/403 (the next sign-in may send
    it), an answer that is not Probe's, a run in the trash (it can be restored) or a run not created yet."""
    from probe.sdk.delivery.outbox.drain.adoption import AdoptedRouteRefused
    from probe.sdk.delivery.uploader_slot.ended_token import is_run_token_ended

    if is_run_token_ended(exc):
        return True
    return (
        verdict in ("permanent", "idempotent")
        and getattr(exc, "status", None) not in (None, 401, 403)
        and not isinstance(exc, (errors.InvalidEndpointError, AdoptedRouteRefused))
        and not getattr(exc, "in_trash", False)
        and not getattr(exc, "waits_for_run", None)
    )


def is_unsendable_here(op: dict, held: BaseException, queue_dir: str | Path) -> bool:
    """Whether the copy waited `AFTER_FINISH_KEEP_SECONDS` and no key on this machine can send it. ``held`` says only
    that this drain has none: a saved one another drain would use (`has_possible_key`) keeps the copy."""
    from probe.sdk.delivery.outbox.drain.report import CredentialNotHere
    from probe.sdk.delivery.outbox.kept_key import has_possible_key

    # The exact type: its subclasses are "could not tell" (`CredentialNotRead`, `CredentialUnconfirmed`).
    if type(held) is not CredentialNotHere or not is_after_finish(op):
        return False
    try:
        queued_at = datetime.fromisoformat(str(op.get("enqueued_at"))).timestamp()
    except ValueError:
        return False
    return time.time() - queued_at >= AFTER_FINISH_KEEP_SECONDS and not has_possible_key(queue_dir, op)


def keep_bytes(journal: Any, path: Path, op: dict) -> bool:
    """Put the bytes of the copy at ``path`` where its op file goes next (`_BYTES_FOLDER`), before that file moves.
    False when they could not be put there: the caller must not set the copy aside."""
    folder = journal._discard_dir() / _BYTES_FOLDER
    target = folder / f"{path.stem}.log"
    # Mid-drain its bytes may still have their staging name (`gc_blobs`).
    sources = [journal.blob_path(op), journal.blobs_dir / f"incoming-{op.get('op_id')}"]
    source = next((one for one in sources if one is not None and one.is_file()), None)
    if source is None:
        return False
    try:
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            os.link(source, target)
        except FileExistsError:
            pass  # a pass that stopped before the op file moved
        except OSError:
            snapshot_file(source, target)  # no hard links on this filesystem
        fsync_directory(folder)
    except OSError:
        return False
    return True


def load_set_aside(journals: Iterable[Any]) -> list[dict]:
    """The op of each copy given up on in ``journals`` whose bytes are kept."""
    ops = []
    for folder in {journal._discard_dir() for journal in journals}:
        try:
            names = [name for name in os.listdir(folder / _BYTES_FOLDER) if name.endswith(".log")]
        except OSError:
            continue
        for name in names:
            try:
                op = json.loads((folder / f"{name.removesuffix('.log')}.json").read_text())
            except (OSError, ValueError):
                continue  # its op file never moved: still queued, or sent since
            if is_after_finish(op):
                ops.append(op)
    return ops
