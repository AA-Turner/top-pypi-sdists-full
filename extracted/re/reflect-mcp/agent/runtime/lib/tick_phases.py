# @scry.entry
# id: code.tick-phase-timer~0d05d4f8
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:timing"
#   - "timing"
#   - "topic:observability"
#   - "observability"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   PhaseTimer adds up how long each phase of one dispatch tick takes.
#   The dispatcher calls enter("routing"), enter("starts") and so on as
#   it moves between steps; time spent goes to the phase that is open.
#   A phase entered many times (routing, once per track) is summed.
#   line() gives the text of the dispatch-tick-phases log line that
#   every tick prints at its end and that the watchdog prints when a
#   tick passes its deadline: total, then each phase in the order first
#   entered, then counts such as procs and planned. Also: tick phase
#   timings, dispatch-tick-phases, where did the tick spend its time,
#   routing planning-check starts planning-wait tick-wait, PhaseTimer,
#   enter, count, snapshot, slow dispatch tick, deadline exceeded phase.
# rationale: >
#   Three ticks passed the 300 s deadline on 2026-12-17 and the log
#   could only name the last phase, not how the time was split between
#   planning, process starts and the wait.
# applies: >
#   reading a dispatch-tick-phases line, adding a phase to the dispatch
#   tick, finding which phase made a tick slow, timing another
#   multi-step runtime loop
# seeded_questions:
#   - "How long does each phase of a dispatch tick take?"
#   - "What does the dispatch-tick-phases log line mean?"
#   - "Which phase made the dispatch tick slow?"
#   - "dispatch tick phase timing"
# @scry.entry.end
"""Per-phase timing for one dispatch tick."""
from __future__ import annotations

import time
from typing import Callable, Optional


class PhaseTimer:
    """Sum wall-clock seconds per named phase.

    Only one phase is open at a time; ``enter`` closes the open one.
    Not thread-safe: the dispatcher's main thread is the only caller.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._t0 = clock()
        self._seconds: dict[str, float] = {}
        self._counts: dict[str, object] = {}
        self._open: Optional[str] = None
        self._open_since = self._t0

    def enter(self, phase: str) -> None:
        now = self._clock()
        if self._open is not None:
            self._seconds[self._open] = (
                self._seconds.get(self._open, 0.0) + (now - self._open_since)
            )
        self._open = phase
        self._open_since = now
        self._seconds.setdefault(phase, 0.0)

    def stop(self) -> None:
        """Close the open phase without opening another."""
        now = self._clock()
        if self._open is not None:
            self._seconds[self._open] = (
                self._seconds.get(self._open, 0.0) + (now - self._open_since)
            )
        self._open = None
        self._open_since = now

    def current(self) -> Optional[str]:
        return self._open

    def count(self, name: str, value: object) -> None:
        """Attach a count or label to the line (procs=241, planned=2)."""
        self._counts[name] = value

    def total(self) -> float:
        return self._clock() - self._t0

    def snapshot(self) -> dict[str, float]:
        """Seconds per phase so far, the open phase included."""
        out = dict(self._seconds)
        if self._open is not None:
            out[self._open] = (
                out.get(self._open, 0.0) + (self._clock() - self._open_since)
            )
        return out

    def line(self) -> str:
        parts = [f"total={self.total():.1f}s"]
        parts += [f"{name}={secs:.1f}s" for name, secs in self.snapshot().items()]
        parts += [f"{name}={value}" for name, value in self._counts.items()]
        return " ".join(parts)
