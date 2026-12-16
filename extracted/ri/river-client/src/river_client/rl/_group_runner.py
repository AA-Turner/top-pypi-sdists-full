"""A trainer-facing rollout engine whose groups run somewhere else.

``AsyncTrainer`` uses an engine through a small set of methods: ``submit``,
``resubmit``, ``next_group``, ``accept``, ``acknowledge``, ``state_dict``,
``load_state_dict``, ``progress``, ``sampling_metrics`` and the engine's
configuration. ``_GroupRunnerEngine`` implements the group bookkeeping behind
those methods once, for engines that hand whole groups to a runner and receive
completed groups back: rollout worker processes today, and external group
producers later.

It keeps the groups, orders the ones waiting to start as the in-process engine
orders trajectory slots (priority, then admission order), and keeps delivered
results until the caller accepts them. A subclass decides where a group runs
(``_place``), forwards consumption (``_accepted``, ``_released``) and the
committed policy (``_bind_policy``), and owns checkpoints and metrics.
Configuration comes from a prototype ``RolloutEngine`` that never samples.
"""

from __future__ import annotations

import asyncio
import copy
import heapq
from dataclasses import dataclass

from .engine import CompletedGroup, RolloutEngine, _submission_id


@dataclass(eq=False)
class _RunnerGroup:
    id: str
    row: object
    size: int
    completion: object
    priority: int
    admission_order: int
    # Submission index that seeds the group; None once restored from state.
    index: int | None
    # Where the group runs, or None while it waits to start, and which start
    # there it was: a resubmitted stage reuses the group's id.
    runner: int | None = None
    placement: int = 0
    # The latest saved record, with live trajectories: where it resumes.
    saved: dict | None = None
    delivered: bool = False
    final: bool = False
    queued: bool = False

    def unfinished(self):
        """Members that still need a trajectory slot."""
        if self.saved is None:
            return self.size
        return sum(
            m["traj"] is None or not m["traj"].done for m in self.saved["members"]
        )


# Engine settings a caller or trainer may assign after building the engine.
# Assignments go to the prototype, from which runners take their settings.
_CONFIGURATION = frozenset(
    {
        "budget",
        "schedule",
        "sampling_policy",
        "kv_cache",
        "temperature",
        "top_p",
        "top_k",
        "seed",
        "sample_timeout",
        "environment_timeout",
        "return_expert_routing",
        "routing_chunks",
        "top_logprobs",
        "_retained_kv",
        "_latest_snapshot_sampling",
    }
)


class _GroupRunnerEngine:
    # Set by AsyncTrainer (RolloutEngine.policy_step_offset).
    policy_step_offset = None

    def __init__(self, prototype, model):
        self._prototype = prototype
        self.model = model
        self._groups: dict[str, _RunnerGroup] = {}
        self._counter = 0
        self.length_history: dict[str, float] = {}
        self._outbox: list[CompletedGroup] = []
        self._heap, self._heap_counter = [], 0
        self._dispatcher = None
        self._completed = None
        # Set by a trainer: readmits groups that rerun from reset and returns
        # the scheduling priority to give them, or None.
        self._readmit = None

    # Configuration is the prototype's, read and set through it.
    def __getattr__(self, name):
        if name.startswith("__") or name == "_prototype":
            raise AttributeError(name)
        return getattr(self._prototype, name)

    def __setattr__(self, name, value):
        if name in _CONFIGURATION:
            setattr(self._prototype, name, value)
        else:
            object.__setattr__(self, name, value)

    def _configuration(self):
        """The settings every runner must apply, as plain values."""
        return {name: getattr(self._prototype, name) for name in _CONFIGURATION}

    @property
    def recovery_metrics(self):
        return self._prototype.recovery_metrics

    rollout = RolloutEngine.rollout

    def _open(self):
        self._completed = asyncio.Queue()
        if not self._groups and not self._outbox:
            self._outbox, self._heap, self._heap_counter = [], [], 0
            return
        # Preserve outbox results and queued groups restored by load_state_dict()
        # before __aenter__ (matching RolloutEngine's restore-before-enter contract).
        for result in self._outbox:
            self._completed.put_nowait(result)
        self._heap, self._heap_counter = [], 0
        for group in self._groups.values():
            if not group.final and group.runner is None:
                self._push(group)

    # -- hooks ----------------------------------------------------------------

    def _place(self, group):
        """Start ``group`` and return True, or return False to keep it queued."""
        raise NotImplementedError

    def _accepted(self, result):
        """The caller consumed a delivered result."""

    def _released(self, group):
        """The caller acknowledged a finished group."""

    def _bind_policy(self):
        """Pass on the committed policy before groups admitted under it."""

    # -- scheduling -----------------------------------------------------------

    def _push(self, group):
        group.queued = True
        self._heap_counter += 1
        heapq.heappush(
            self._heap,
            (group.priority, group.admission_order, self._heap_counter, group.id),
        )

    def _dispatch(self):
        # Work restored or requeued without a new admission still follows
        # the latest committed policy.
        self._bind_policy()
        while self._heap:
            priority, order, _, group_id = self._heap[0]
            group = self._groups.get(group_id)
            if (
                group is None
                or not group.queued
                or (group.priority, group.admission_order) != (priority, order)
            ):
                heapq.heappop(self._heap)
                continue
            if not self._place(group):
                return
            heapq.heappop(self._heap)
            group.queued = False

    # -- the engine methods the trainer calls ---------------------------------

    def submit(
        self,
        row,
        *,
        group_size: int,
        completion,
        id: str | None = None,
        priority: int = 0,
    ):
        """Queue a rollout group; see ``RolloutEngine.submit``."""
        if self._dispatcher is None:
            raise RuntimeError("use 'async with engine' before submit")
        group_id = _submission_id(self, group_size, completion, id)
        index = self._counter
        self._counter += 1
        return self._queue(
            row, group_size, completion, group_id, priority, index, index
        )

    def _queue(self, row, size, completion, group_id, priority, index, order):
        self._bind_policy()
        group = _RunnerGroup(
            group_id, copy.deepcopy(row), size, completion, priority, order, index
        )
        self._groups[group_id] = group
        self._push(group)
        self._dispatch()
        return group_id

    def resubmit(self, group_id, row):
        """Start a fresh stage of a consumed group; see ``RolloutEngine.resubmit``."""
        previous = self._groups[group_id]
        if any(result.id == group_id for result in self._outbox):
            raise RuntimeError("cannot resubmit a group with unconsumed results")
        self.acknowledge(group_id)
        index = self._counter
        self._counter += 1
        return self._queue(
            row,
            previous.size,
            previous.completion,
            group_id,
            previous.priority,
            index,
            previous.admission_order,
        )

    async def next_group(self) -> CompletedGroup:
        """Wait for the next completed group or deadline partial result."""
        self._bind_policy()
        result = await self._completed.get()
        if isinstance(result, BaseException):
            raise result
        return result

    def _emit(self, result):
        self._outbox.append(result)
        if self._completed is not None:
            self._completed.put_nowait(result)

    def accept(self, result):
        """Mark a delivered result as consumed by the caller."""
        for i, item in enumerate(self._outbox):
            if item is result:
                del self._outbox[i]
                break
        else:
            raise ValueError("result is not awaiting acceptance")
        self._accepted(result)

    def acknowledge(self, group_id):
        """Release a group only after all of its emitted portions are consumed."""
        group = self._groups.get(group_id)
        if group is None:
            return
        if not group.final:
            raise RuntimeError("cannot acknowledge an unfinished group")
        del self._groups[group_id]
        self._released(group)
