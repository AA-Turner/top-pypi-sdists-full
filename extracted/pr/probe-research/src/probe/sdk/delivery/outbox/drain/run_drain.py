"""`probe outbox drain --run RUN`: send everything one run left in this outbox, and wait for it: its large files and the
writes set aside for a later retry too."""

from __future__ import annotations

import time

from probe.sdk.delivery.journal.failures.discards import DiscardCounts
from probe.sdk.delivery.journal.journal import Journal
from probe.sdk.delivery.outbox.drain.report import DrainReport
from probe.sdk.delivery.outbox.held import release_all_sent, release_held, release_sweep_ends

#: How long the command waits on the server (a large file it verifies, a close behind data it stores) with nothing sent.
WAIT_SECONDS = 600.0
#: The most it sleeps between two looks at such a wait.
_POLL_SECONDS = 15.0


def drain_run(journal: Journal, run_ref: str) -> DrainReport:
    """Pass after pass until nothing of the run is left here or nothing moves. The report is the last pass's, with every
    pass's counts, and ``remaining`` counts this run alone."""
    queues = [queue for queue in journal.namespaces() if not queue.receipt_enabled]
    for queue in queues:
        release_held(queue.dir, due_only=False, run_ref=run_ref)
    report: DrainReport | None = None
    left = _count_left(queues, run_ref)
    quiet_since = time.monotonic()
    while True:
        latest = _drain_once(journal, queues, run_ref)
        released = sum(release_sweep_ends(queue) + release_all_sent(queue) for queue in queues)
        report = latest if report is None else _add_counts(report, latest)
        report.remaining = _count_left(queues, run_ref)
        if not report.remaining or report.auth_blocked:
            return report
        has_moved, left = report.remaining != left, report.remaining
        if has_moved:
            quiet_since = time.monotonic()
        wait = _get_server_wait(latest, run_ref)
        if has_moved or released or (latest.in_progress and wait is None):
            continue
        if wait is None or time.monotonic() - quiet_since > WAIT_SECONDS:
            return report
        time.sleep(min(wait, _POLL_SECONDS))


def _drain_once(journal: Journal, queues: list, run_ref: str) -> DrainReport:
    """The run's own line, then its large files, which a run's own pass leaves alone."""
    from probe.sdk.artifact.storage_handlers import multipart
    from probe.sdk.delivery.outbox.drain.drain import drain

    report = drain(journal, run_ref=run_ref, should_use_kept_keys=True)
    large = {op.get("op_id") for queue in queues for _path, op in multipart.pending(queue) if op.get("run_ref") == run_ref}
    if not large or report.auth_blocked:
        return report
    return _add_counts(report, drain(journal, only_ops=large, should_use_kept_keys=True), should_keep_stalls=True)


def _add_counts(earlier: DrainReport, latest: DrainReport, *, should_keep_stalls: bool = False) -> DrainReport:
    """``latest`` with what ``earlier`` sent and lost added; why ``earlier`` stopped is over, unless the two are one pass."""
    latest.delivered += earlier.delivered
    latest.dead_lettered += earlier.dead_lettered
    latest.delivered_ops |= earlier.delivered_ops
    latest.dead_letter_records[:0] = earlier.dead_letter_records
    for reason, counts in earlier.set_aside.items():
        latest.set_aside.setdefault(reason, DiscardCounts()).merge(counts)
    if should_keep_stalls:
        latest.in_progress += earlier.in_progress
        latest.errors[:0] = earlier.errors
        latest.stopped_transient |= earlier.stopped_transient
        latest.stalled_runs = {**earlier.stalled_runs, **latest.stalled_runs}
        latest.lane_refs = {**earlier.lane_refs, **latest.lane_refs}
        latest.credential_held += earlier.credential_held
        latest.close_held += earlier.close_held
        latest.permanently_held += earlier.permanently_held
        latest.held_reasons[:0] = earlier.held_reasons
    return latest


def _get_server_wait(report: DrainReport, run_ref: str) -> float | None:
    """Seconds until the server is worth asking again for this run, None when nothing of it waits on the server."""
    waits = [stall.retry_after for lane, stall in report.stalled_runs.items()
             if report.lane_refs.get(lane, lane) == run_ref and stall.retry_after is not None
             and not stall.failing and not stall.held]
    return max(1.0, min(waits)) if waits else None


def _count_left(queues: list, run_ref: str) -> int:
    from probe.sdk.delivery.outbox.waiter.scan import count_run

    left = count_run(queues, run_ref)
    return left.to_send + left.after_finish
