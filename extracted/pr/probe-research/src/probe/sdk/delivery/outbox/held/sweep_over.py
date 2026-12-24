"""The write that says a run's output files are all stored (`capture/outputs/unfinished.py`) goes out only when that is
true: while one of those files is still in this outbox, set aside for a retry or going up in parts, it waits in held/."""

from __future__ import annotations

from pathlib import Path

from probe.sdk.delivery.outbox.held.held import HELD_CAUSE, HeldCause, has_held, held_ops, release_held

#: `append_http(tag=...)` of that write.
SWEEP_OVER_TAG = "output_sweep_over"
#: `meta.capture` of an output file (`capture/outputs/queue.py`, which loads after the outbox).
_CAPTURE = "outputs"


def is_waiting_for_outputs(journal: object, op: dict) -> bool:
    """Whether ``op`` says so and an output file of its run queued before it is still here. A refused one is not: the
    run has a row that says it failed."""
    if op.get("tag") != SWEEP_OVER_TAG:
        return False
    from probe.sdk.artifact.storage_handlers import multipart

    queued_at = str(op.get("enqueued_at") or "")
    # Not its own line: that is sent in order, so what stood before it has gone.
    waiting = [*multipart.pending(journal), *held_ops(journal.dir)]
    return any(
        other.get("run_ref") == op.get("run_ref")
        and ((other.get("upload") or {}).get("meta") or {}).get("capture") == _CAPTURE
        and str(other.get("enqueued_at") or "") <= queued_at
        for _path, other in waiting
    )


def release_sweep_ends(journal: object) -> int:
    """Put each write that waited for its files, and needs to no more, back in line: now, not at its next retry. One the
    server failed has its own retry. How many."""
    if not has_held(Path(journal.dir)):
        return 0
    return release_held(
        journal.dir, due_only=False,
        should_release=lambda op: op.get(HELD_CAUSE) == HeldCause.WAITS_FOR_OUTPUTS and not is_waiting_for_outputs(journal, op),
    )
