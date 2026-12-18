"""`run.losses`: the one count of everything this process could not send, kept or cut on the way (D34). Every
place that loses data counts here; close reads it (harbor-turns-durable PR9 renders it)."""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any

from ...foundation.compat.compat import StrEnum


class LossKind(StrEnum):
    """WHAT was lost, as a reader would name it; WHY rides as the loss's `detail`."""

    SAMPLES = "samples"  # whole sample parts never sent
    SAMPLE_FIELDS = "sample_fields"  # a part went without (or with a cut) turns, text, log or tokens
    SAMPLE_FILES = "sample_files"  # a spilled text or bundle not stored or queued (kept on disk, or gone)
    FILES = "files"  # run files not stored yet (held in the outbox: storage full or locked)
    METRIC_POINTS = "metric_points"  # per-sample metrics, update records, and log() values a blind resume dropped
    PHASES = "phases"  # compute phase timings
    LIVE_PROGRESS = "live_progress"  # in-flight attempt beats
    TRIALS = "trials"  # Harbor trials not staged or exported
    WRITES = "writes"  # journaled writes the outbox dropped or the server refused
    RECORDINGS = "recordings"  # an adapter hook that raised: what it was recording rides as the detail


@dataclass(frozen=True)
class Loss:
    """One line of the count: `count` of `kind`, lost for `detail` (plain words, the same text for the same cause)."""

    kind: LossKind
    detail: str
    count: int


class RunLosses:
    """Counts by (kind, detail), safe from any thread; no I/O, so a count never costs the training loop."""

    def __init__(self) -> None:
        self._counts: dict[tuple[LossKind, str], int] = {}
        self._lock = threading.Lock()
        #: The client's dropped writes a caller counted as what they held (a samples op's parts), and those close
        #: counted as `writes`: each drop is counted once (`add_dropped_writes`).
        self._drops_counted = self._drops_added = 0

    def add(self, kind: LossKind, count: int = 1, detail: str = "") -> None:
        """Count ``count`` of ``kind`` lost for ``detail``; under 1 counts nothing."""
        if count < 1:
            return
        key = (LossKind(kind), str(detail))
        with self._lock:
            self._counts[key] = self._counts.get(key, 0) + int(count)

    def get_losses(self) -> list[Loss]:
        """Every count so far, biggest first."""
        with self._lock:
            found = [Loss(kind, detail, count) for (kind, detail), count in self._counts.items()]
        return sorted(found, key=lambda loss: (-loss.count, loss.kind, loss.detail))

    def get_total(self, kind: LossKind | None = None) -> int:
        """How many of ``kind`` (every kind when None) were lost."""
        with self._lock:
            return sum(count for (found, _), count in self._counts.items() if kind is None or found == kind)

    def mark_drops_counted(self, count: int) -> None:
        """``count`` writes the client dropped before its outbox were already counted here as what they held."""
        with self._lock:
            self._drops_counted += max(0, int(count))

    def add_dropped_writes(self, dropped: int) -> None:
        """Close: ``dropped`` writes the client dropped since the run opened; those no caller counted go on `writes`
        once, however often close asks (D34: they showed as `probe_finish.dropped_writes` beside their parts too)."""
        with self._lock:
            new = int(dropped) - self._drops_counted - self._drops_added
            if new < 1:
                return
            self._drops_added += new
        self.add(LossKind.WRITES, new, DROPPED_DETAIL)


#: The `writes` line of a write the client dropped before its outbox that no caller counted.
DROPPED_DETAIL = ("dropped before the outbox (full or unwritable, or logged while the run was still opening; counted "
                  "in this process only)")
#: The `metric_points` line of a `log()` the resume guard dropped while the run's series catalog was unread: it
#: floors every key at the resume step, so a key the first execution never logged may be among them (N19).
BLIND_RESUME_DROP_DETAIL = ("logged at or below the resume step while the run's metric list could not be read; "
                            "keys the earlier attempt never logged may be among them")
#: `probe_finish.losses` carries at most this many lines, biggest first; the rest fold into one line per kind.
MAX_FINISH_LINES = 20
#: A detail is cut to this many characters on the wire.
MAX_DETAIL_CHARS = 200


def to_finish_lines(losses: list[Loss]) -> list[dict]:
    """``losses`` as `probe_finish.losses`: `{kind, count, detail}` per line, bounded (S6)."""
    lines = [{"kind": str(loss.kind), "count": loss.count, "detail": loss.detail[:MAX_DETAIL_CHARS]}
             for loss in losses[:MAX_FINISH_LINES]]  # fmt: skip
    rest: dict[str, list[int]] = {}
    for loss in losses[MAX_FINISH_LINES:]:
        folded = rest.setdefault(str(loss.kind), [0, 0])
        folded[0] += loss.count
        folded[1] += 1
    lines += [{"kind": kind, "count": count, "detail": f"{causes} more causes"}
              for kind, (count, causes) in rest.items()]
    return lines


def render_finish_lines(lines: list[dict]) -> str:
    """`to_finish_lines`' lines as one sentence for the close line: `3 samples (why); 12 metric points (why)`."""
    return "; ".join(f"{line['count']:,} {str(line['kind']).replace('_', ' ')}"
                     + (f" ({line['detail']})" if line.get("detail") else "") for line in lines)  # fmt: skip


def find_run_losses(handle: Any) -> Any:
    """``handle``'s `RunLosses`: a run's own, or the run behind a `run.samples` view; None for a stand-in."""
    losses = getattr(handle, "losses", None)
    if losses is None:
        losses = getattr(getattr(handle, "_run", None), "losses", None)  # a `RunSamples` view keeps its run there
    return losses if callable(getattr(losses, "add", None)) else None


class HeldLosses:
    """An adapter's counts before its run is known (a worker's slow join): held by (kind, detail), then sent to the
    run's `RunLosses` once `bind` names it. Thread-safe; never raises."""

    def __init__(self) -> None:
        self._losses: Any = None
        self._held: dict[tuple[LossKind, str], int] = {}
        self._lock = threading.Lock()

    def add(self, kind: LossKind, count: int = 1, detail: str = "") -> None:
        if count < 1:
            return
        with self._lock:
            losses = self._losses
            if losses is None:
                self._held[(kind, detail)] = self._held.get((kind, detail), 0) + count
                return
        losses.add(kind, count, detail)

    def bind(self, handle: Any) -> None:
        """Count on ``handle``'s losses (a run, or its samples view) from now on, held counts first. The first bind
        wins: one adapter writes one run."""
        losses = find_run_losses(handle)
        if losses is None:
            return
        with self._lock:
            if self._losses is not None:
                return
            self._losses, held, self._held = losses, self._held, {}
        for (kind, detail), count in held.items():
            losses.add(kind, count, detail)

    @property
    def is_bound(self) -> bool:
        return self._losses is not None


#: The one detail a superseded write is counted under (B-2).
SUPERSEDED_DETAIL = "refused: a newer attempt of the run took it over (a later write epoch)"


def count_superseded_write(run_ref: str) -> None:
    """One write of ``run_ref`` the server refuses for good because a newer attempt owns the run (B-2), counted on
    that run's handle when one is open in this process (the attempt that sent it, or its relaunch beside it)."""
    from .launch.open_runs import find_open

    losses = getattr(find_open(run_ref), "losses", None)
    if isinstance(losses, RunLosses):
        losses.add(LossKind.WRITES, detail=SUPERSEDED_DETAIL)
