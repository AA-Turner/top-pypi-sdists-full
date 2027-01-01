# <!-- @scry.entry
# id: code.dashboard-core-thread-progress~a0943fdc
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:threads", "threads", "topic:turns-remaining", "turns-remaining", "scope:dashboard", "dashboard"]
# summary: >
#   The Threads card's progress figure (weblab threads-remaining-ring): the
#   running wakes' turns per thread and the finished threads from the
#   Threads snapshot, and the ring of one row, turns so far against similar
#   threads. A finished thread is full. Also: progress ring, live turns,
#   similar threads range, ThreadProgress, GET /api/v1/threads progress.
# rationale: >
#   The list's ETag and its rows must use the same live turn counts.
# applies: >
#   changing which threads show a progress ring, debugging a ring's numbers
# seeded_questions:
#   - "Why does a thread show no progress ring?"
#   - "threads progress ring live turns"
# @scry.entry.end -->
"""The Threads card's progress figure, from the snapshot's ledger rows."""
from __future__ import annotations

import os

from agent.dashboard.core import threads as core
from agent.runtime.benchmark import remaining
from agent.runtime.benchmark.bmk5_attribution import linked_stems
from agent.runtime.holders import running_instances

FLAG = "threads-remaining-ring"

# The last results and what they were worked out from. A snapshot is a new
# object exactly when the ledger or a followup folder moved, so it stands for
# those inputs.
_live: tuple[core.Snapshot, tuple, dict[str, float]] | None = None
_finished: tuple[core.Snapshot, list] | None = None


def _wake_stamps(snap: core.Snapshot) -> tuple:
    """What the running wakes' turns move with: each instance's lock and
    turn-budget.json times. Stats only; no file is opened."""
    out = []
    for track, running in sorted(snap.running.items()):
        if not running:
            continue
        for n, started in sorted(running_instances(snap.dirs[track]).items()):
            try:
                st = os.stat(remaining.instance_base(snap.dirs[track], n) / "turn-budget.json")
                budget = (st.st_mtime_ns, st.st_size)
            except OSError:
                budget = None
            out.append((track, n, started, budget))
    return tuple(out)


def live(snap: core.Snapshot) -> dict[str, float]:
    """{thread id: turns of the running wakes} for every track with one.
    Worked out again only when the snapshot or a running wake's files move."""
    global _live
    stamps = _wake_stamps(snap)
    if _live is not None and _live[0] is snap and _live[1] == stamps:
        return _live[2]
    out = _live_turns(snap)
    _live = (snap, stamps, out)
    return out


def _live_turns(snap: core.Snapshot) -> dict[str, float]:
    out: dict[str, float] = {}
    for track, running in snap.running.items():
        if not running:
            continue
        owned = {core.PREFIX + tid: led["extras"] for tid, led in snap.ledger.items()
                 if led["extras"].get("owning_track") == track and linked_stems(led["extras"])}
        for did, turns in remaining.live_turns(snap.dirs[track], owned).items():
            out[did[len(core.PREFIX):]] = turns
    return out


def finished(snap: core.Snapshot) -> list[remaining.Past]:
    """The finished threads of the snapshot, what a ring is compared with."""
    global _finished
    if _finished is None or _finished[0] is not snap:
        _finished = (snap, remaining.corpus(led["extras"] for led in snap.ledger.values()))
    return _finished[1]


def of(snap: core.Snapshot, row: dict, past: list[remaining.Past],
       live_now: dict[str, float]) -> dict | None:
    """One row's ring. A finished thread is full, and has a ring only when
    its Wakes step is done; a thread with no turns and nothing to compare
    with has none."""
    led = snap.ledger.get(row["id"])
    if led is None:
        return None
    done = row["state"] == "done"
    if done and row["steps"]["wakes"]["marker"] != "done":
        return None
    return remaining.figure(led["extras"], past, live_now.get(row["id"], 0.0), done=done)
