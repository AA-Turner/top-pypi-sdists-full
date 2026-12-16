"""Split each Turn's duration into model, tool, callback wait, self wait and platform time."""

import collections
import itertools
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from ...app_server.session.models.callbacks import CallbackKind
from ...core import protocol as core_protocol
from ..observability import (
    CallbackWaitFinished,
    ModelAttemptFinished,
    ObservabilityEvent,
    ToolOperationFinished,
    TurnTimeSplit,
)

# A client answers these tool calls, so their time is callback wait, not tool time.
_ANSWERED_BY_CLIENT: frozenset[CallbackKind] = frozenset({"client_tool", "auth"})

# A failed or cancelled Turn is forgotten before its last events arrive, and they add it
# again. A Session drives one Turn at a time, so keeping the latest few bounds that.
_MAX_TURNS = 8

type _Interval = tuple[int, int]


@dataclass(slots=True)
class _TurnIntervals:
    model: list[_Interval] = field(default_factory=list)
    # A later model call of the Turn may reuse a call id, so each call is kept, in order.
    tools: list[tuple[str, _Interval]] = field(default_factory=list)
    callback_wait: list[_Interval] = field(default_factory=list)
    self_wait: list[_Interval] = field(default_factory=list)
    answered_by_client: list[str] = field(default_factory=list)


class TurnTimes:
    """Collect each Turn's model, tool and wait intervals, and split the Turn into them.

    A Host builds one per run and puts it first in its sink. On the Workflows host it then
    sees replayed events too, so it rebuilds the same intervals. Its `emit` keeps state and
    exports nothing.

    Each interval ends when the Host learns of the result, and starts the reported duration
    earlier. Workflow code cannot time the work itself: its clock only advances between
    Workflow tasks. A Turn admitted before this run started has no split.
    """

    def __init__(self, time_unix_ms: Callable[[], int]) -> None:
        self._time_unix_ms = time_unix_ms
        self._run_started_unix_ms = time_unix_ms()
        self._turns: dict[str, _TurnIntervals] = {}

    def emit(self, event: ObservabilityEvent) -> None:
        match event:
            case ToolOperationFinished(executed_by_core=False):
                seconds = (
                    event.duration_seconds
                    if event.run_duration_seconds is None
                    else event.run_duration_seconds
                )
                if seconds is not None:
                    self._tool_ran(event.turn_id, event.call_id, event.tool_name, seconds)
            case CallbackWaitFinished():
                turn = self._turn(event.turn_id)
                turn.callback_wait.append(self._ending_now(event.duration_seconds))
                if event.kind in _ANSWERED_BY_CLIENT and event.call_id is not None:
                    turn.answered_by_client.append(event.call_id)
            case ModelAttemptFinished(turn_id=str() as turn_id, outcome="completed"):
                # Only the local Host emits this. A Workflow's model calls run in an
                # activity, so it reports them through `model_call_returned`. A failed
                # attempt counts as overhead on both, as the Workflow sees only the last one.
                self.model_call_returned(turn_id, event.duration_seconds)
            case _:
                return

    def model_call_returned(self, turn_id: str | None, duration_seconds: float) -> None:
        """Record a model call of `turn_id` that ran `duration_seconds` and just returned."""
        if turn_id is not None:
            self._turn(turn_id).model.append(self._ending_now(duration_seconds))

    def take_split(
        self, turn_id: str, started_unix_ms: int, ended_unix_ms: int
    ) -> TurnTimeSplit | None:
        """Split the Turn's span and forget the Turn; None when it started before this run."""
        turn = self._turns.pop(turn_id, _TurnIntervals())
        if started_unix_ms < self._run_started_unix_ms:
            return None
        # A client tool's call waited on its answer, which is callback wait: leave each one
        # out of tool time once.
        answered = collections.Counter(turn.answered_by_client)
        tools: list[_Interval] = []
        for call_id, interval in turn.tools:
            if answered[call_id] > 0:
                answered[call_id] -= 1
            else:
                tools.append(interval)
        model, tool, callback_wait, self_wait = (
            _clipped(part, started_unix_ms, ended_unix_ms)
            for part in (turn.model, tools, turn.callback_wait, turn.self_wait)
        )
        covered_ms = _covered_ms(itertools.chain(model, tool, callback_wait, self_wait))
        return TurnTimeSplit(
            model_seconds=_covered_ms(model) / 1000,
            tool_seconds=_covered_ms(tool) / 1000,
            callback_wait_seconds=_covered_ms(callback_wait) / 1000,
            self_wait_seconds=_covered_ms(self_wait) / 1000,
            platform_overhead_seconds=max(ended_unix_ms - started_unix_ms - covered_ms, 0) / 1000,
        )

    def forget(self, turn_id: str) -> None:
        self._turns.pop(turn_id, None)

    def _tool_ran(self, turn_id: str, call_id: str, tool_name: str, seconds: float) -> None:
        turn = self._turn(turn_id)
        if tool_name == core_protocol.SELF_WAIT_TOOL_NAME:
            turn.self_wait.append(self._ending_now(seconds))
        else:
            turn.tools.append((call_id, self._ending_now(seconds)))

    def _turn(self, turn_id: str) -> _TurnIntervals:
        turn = self._turns.get(turn_id)
        if turn is not None:
            return turn
        if len(self._turns) >= _MAX_TURNS:
            del self._turns[next(iter(self._turns))]
        return self._turns.setdefault(turn_id, _TurnIntervals())

    def _ending_now(self, seconds: float) -> _Interval:
        now = self._time_unix_ms()
        return now - round(seconds * 1000), now


def _clipped(intervals: Iterable[_Interval], start: int, end: int) -> list[_Interval]:
    return [
        (max(low, start), min(high, end))
        for low, high in intervals
        if min(high, end) > max(low, start)
    ]


def _covered_ms(intervals: Iterable[_Interval]) -> int:
    covered = 0
    reached: int | None = None
    for start, end in sorted(intervals):
        if reached is None or start > reached:
            covered += end - start
            reached = end
        elif end > reached:
            covered += end - reached
            reached = end
    return covered


__all__ = ["TurnTimes"]
