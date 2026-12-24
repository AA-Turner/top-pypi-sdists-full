"""The write that says a run's "not sent yet" mark is over (`probe_finish.undelivered`, D28): it goes out once nothing else
of the run is left in this outbox, waits in held/ until then, and is dropped when a write of the run never will arrive."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from probe.foundation.durable.durable import AppendLockBusy
from probe.sdk.delivery.outbox.held.held import HELD_CAUSE, HeldCause, has_held, held_ops, release_held

if TYPE_CHECKING:
    from probe.sdk.delivery.journal.journal import Journal

#: `append_http(tag=...)` of that write.
ALL_SENT_TAG = "run_all_sent"
#: The server knows it (`app/runs/delivery/undelivered.py`). An older one would drop the close's own facts too.
ALL_SENT_FEATURE = "run_all_sent"
#: How long a count waits on another queue's append lock.
_LOCK_SECONDS = 1.0


def queue_all_sent(client: object, run_id: str, session_id: str) -> None:
    """Queue it behind what the run still has here. Nothing for a server not known to read it, nor beside a worker of an
    older release, which sends it whatever is left: the mark stays."""
    from probe.sdk.delivery.outbox.lease import ALL_SENT_WORKER_FEATURE, live_worker_has
    from probe.sdk.routes import WriteOp, path_for

    if ALL_SENT_FEATURE not in (getattr(client, "_server_features_cache", None) or ()):
        return
    if live_worker_has(ALL_SENT_WORKER_FEATURE, str(client.journal.dir)) is False:
        return

    client.journal.append_http(
        "PATCH", path_for(WriteOp.RUN_PATCH, run_id),
        {"summary": {"probe_finish": {"undelivered": 0, "undelivered_session": session_id}}},
        run_ref=run_id, blocking=False, tag=ALL_SENT_TAG,
    )


def is_waiting_for_run(journal: "Journal", op: dict) -> bool:
    """Whether ``op`` says so and another write of its run is still to send, under any credential of this outbox."""
    return op.get("tag") == ALL_SENT_TAG and _count_left(journal, op)[0] > 0


def is_never_all_sent(journal: "Journal", op: dict) -> bool:
    """Whether ``op`` says so and a write of its run was refused or set aside: what it says will not be true."""
    return op.get("tag") == ALL_SENT_TAG and _count_left(journal, op)[1] > 0


def release_all_sent(journal: "Journal") -> int:
    """Put each one that waits for nothing any more back in line. How many."""
    if not has_held(Path(journal.dir)):
        return 0
    # Counted before the release: the count takes the append lock that the release holds.
    ready = {op.get("op_id") for _path, op in held_ops(journal.dir)
             if op.get(HELD_CAUSE) == HeldCause.WAITS_FOR_RUN and not is_waiting_for_run(journal, op)}
    return release_held(
        journal.dir, due_only=False, should_release=lambda op: op.get("op_id") in ready,
    ) if ready else 0


def _count_left(journal: "Journal", op: dict) -> tuple[int, int]:
    """(the run's other writes still to send, those that never will be)."""
    from probe.sdk.delivery.outbox.waiter.scan import count_run, worker_queues

    queues = worker_queues(journal)
    run_ref = op.get("run_ref")
    try:
        left = count_run(queues, run_ref, lock_timeout=_LOCK_SECONDS)
    except AppendLockBusy:
        return 1, 0  # not known now: asked again
    said = sum(other.get("run_ref") == run_ref and other.get("tag") == ALL_SENT_TAG
               for queue in queues for _path, other in [*queue.pending(), *held_ops(queue.dir)])
    return left.to_send - said, left.dead_letters + left.set_aside + left.discarded
