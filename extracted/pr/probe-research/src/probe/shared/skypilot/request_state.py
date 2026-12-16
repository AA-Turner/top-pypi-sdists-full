"""Which task of its request the policy is looking at (D1). SkyPilot calls the policy once per task, in task order,
with no index (`admin_policy_utils._apply`): each call of one pass shares that pass's config object, so a new
object is a new pass (a retried request, another apply) and the count starts again at 0."""

from __future__ import annotations

import threading
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any

#: Requests remembered per API server process; the oldest is dropped first.
MAX_REQUESTS = 512


@dataclass
class RequestState:
    """One pass over one request's tasks."""

    #: The pass's config: held (never compared by id) so a new pass is never mistaken for this one.
    marker: Any
    next_position: int = 0
    #: Task 0's own PROBE_RUN_ID: a later task carrying the same one inherited it (`probe exec` sets every task's).
    first_incoming_run_id: str | None = None
    #: Task 0's run, once linked: later tasks' runs name it (`submit.job.run`).
    first_run_id: str | None = None
    #: A Probe failure seen by an earlier task: later tasks reuse it instead of waiting again.
    failure: Any = None
    #: `time.monotonic()` past which no task of this pass asks Probe: one 2 s budget per launch, not per task.
    deadline: float | None = None


class RequestStates:
    """A bounded LRU of `RequestState` by SkyPilot request id."""

    def __init__(self, max_size: int = MAX_REQUESTS) -> None:
        self._max_size = max_size
        self._states: OrderedDict[str, RequestState] = OrderedDict()
        self._lock = threading.Lock()

    def take_position(self, request_id: str | None, marker: Any) -> tuple[int, RequestState | None]:
        """This task's position in its request (0, 1, 2, ...) and the request's state; (0, None) with no id."""
        if not request_id:
            return 0, None
        with self._lock:
            state = self._states.get(request_id)
            if state is None or state.marker is not marker:
                state = RequestState(marker=marker)
                self._states[request_id] = state
            self._states.move_to_end(request_id)
            while len(self._states) > self._max_size:
                self._states.popitem(last=False)
            position = state.next_position
            state.next_position += 1
        return position, state


#: The one table each API server process keeps.
REQUEST_STATES = RequestStates()
