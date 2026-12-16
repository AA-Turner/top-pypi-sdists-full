"""Reconcile committed Actions with live execution tasks.

The scheduler starts work only from committed `PendingAction` values. It
cancels work that Core abandons, reports completed work in observed order, and
uses `action_id` to order results that become observable in the same event-loop
turn.
"""

import asyncio
from collections.abc import Sequence
from contextlib import AbstractContextManager

from ...core import protocol as core_protocol
from ..errors import HarnessTurnFailedError
from ..logging import bound_log_ids
from .actions.executor import ActionExecutor, ActionLiveOutputPublisher
from .actions.models import ActionAbandonmentResult, ActionExecutionResult
from .state import PendingAction


class _ActionFinished:
    def __init__(
        self,
        *,
        sequence: int,
        action_id: str,
        result: ActionExecutionResult | None = None,
        error: BaseException | None = None,
    ) -> None:
        self.sequence = sequence
        self.action_id = action_id
        self.result = result
        self.error = error


class SessionActionScheduler:
    """Own live tasks for the Actions in the committed Session aggregate."""

    def __init__(self, executor: ActionExecutor) -> None:
        self._executor = executor
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._retired_tasks: dict[asyncio.Task[None], str] = {}
        self._scheduled: dict[str, PendingAction] = {}
        self._finished: asyncio.Queue[_ActionFinished | None] = asyncio.Queue()
        self._next_finish_sequence = 0
        self._close_lock = asyncio.Lock()
        self._closing = False
        self._closed = False

    def reconcile(
        self,
        pending_actions: Sequence[PendingAction],
        live_output: ActionLiveOutputPublisher,
        *,
        suspended_action_ids: set[str] | None = None,
        start_new_actions: bool = True,
    ) -> None:
        """Start, keep, refresh, or cancel tasks to match committed Actions."""

        if self._closing or self._closed:
            return
        suspended = suspended_action_ids or set()
        desired = {
            pending.action.action_id: pending
            for pending in pending_actions
            if pending.action.action_id not in suspended
        }
        changed = False
        for action_id, task in list(self._tasks.items()):
            if desired.get(action_id) == self._scheduled[action_id]:
                continue
            self._retire(action_id, task)
            self._tasks.pop(action_id)
            self._scheduled.pop(action_id)
            changed = True
        for action_id, pending in desired.items():
            if action_id in self._tasks:
                continue
            if not start_new_actions:
                continue
            self._scheduled[action_id] = pending
            self._tasks[action_id] = asyncio.create_task(
                self._execute(pending, live_output),
                name=f"harness-action:{action_id}",
            )
            changed = True
        if changed:
            self._finished.put_nowait(None)

    @property
    def has_live_work(self) -> bool:
        """Report Action execution and cancellation cleanup still owned here."""

        return bool(self._tasks or self._retired_tasks)

    @property
    def non_quiescent_action_ids(self) -> frozenset[str]:
        """Snapshot Action IDs whose execution or cancellation cleanup is live."""

        return frozenset((*self._tasks, *self._retired_tasks.values()))

    async def wait_for_retired_tasks(self) -> None:
        """Wait until cancellation cleanup already requested by reconciliation ends."""

        while self._retired_tasks:
            retired = tuple(self._retired_tasks)
            await asyncio.gather(*retired, return_exceptions=True)
            for task in retired:
                if task.done():
                    self._retired_tasks.pop(task, None)

    async def wait_for_result(self) -> ActionExecutionResult | None:
        """Return the next non-stale result, or `None` when no work remains."""

        while self._tasks:
            first = await self._finished.get()
            if first is None:
                continue
            finished = [first]
            while not self._finished.empty():
                candidate = self._finished.get_nowait()
                if candidate is not None:
                    finished.append(candidate)
            finished.sort(key=lambda item: (item.sequence, item.action_id))
            for index, item in enumerate(finished):
                task = self._tasks.pop(item.action_id, None)
                self._scheduled.pop(item.action_id, None)
                if task is None:
                    continue
                for deferred in finished[index + 1 :]:
                    self._finished.put_nowait(deferred)
                if item.error is not None:
                    raise item.error
                if item.result is None:
                    raise RuntimeError(f"Action {item.action_id!r} finished without a result")
                if item.result.action_id != item.action_id:
                    raise RuntimeError("action executor returned a mismatched action_id")
                return item.result
        return None

    async def abandon(self, pending: PendingAction) -> ActionAbandonmentResult | None:
        """Deliver one durable semantic cleanup through the Action executor."""

        with _action_log_ids(pending):
            return await self._executor.abandon(pending)

    def begin_close(self) -> None:
        """Synchronously stop scheduling and request cancellation of live Actions."""

        if self._closing or self._closed:
            return
        self._closing = True
        for task in self._tasks.values():
            task.cancel()
        self._finished.put_nowait(None)

    async def close(self) -> None:
        """Cancel every owned Action and wait for executor cleanup to finish."""

        async with self._close_lock:
            if self._closed:
                return
            self.begin_close()
            active_tasks = list(self._tasks.values())
            tasks = [*active_tasks, *self._retired_tasks]
            try:
                if tasks:
                    await asyncio.gather(*tasks, return_exceptions=True)
                self._tasks.clear()
                self._retired_tasks.clear()
                self._scheduled.clear()
                self._finished.put_nowait(None)
                self._closed = True
            finally:
                self._closing = False

    async def _execute(
        self,
        pending: PendingAction,
        live_output: ActionLiveOutputPublisher,
    ) -> None:
        action_id = pending.action.action_id
        try:
            with _action_log_ids(pending):
                result = await self._executor.execute(pending, live_output)
        except asyncio.CancelledError:
            return
        except HarnessTurnFailedError as error:
            failed = _failed_turn(pending, error)
            finished = _ActionFinished(
                sequence=self._claim_finish_sequence(),
                action_id=action_id,
                result=failed,
                error=error if failed is None else None,
            )
        except BaseException as error:
            finished = _ActionFinished(
                sequence=self._claim_finish_sequence(),
                action_id=action_id,
                error=error,
            )
        else:
            finished = _ActionFinished(
                sequence=self._claim_finish_sequence(),
                action_id=action_id,
                result=result,
            )
        self._finished.put_nowait(finished)

    def _claim_finish_sequence(self) -> int:
        sequence = self._next_finish_sequence
        self._next_finish_sequence += 1
        return sequence

    def _retire(self, action_id: str, task: asyncio.Task[None]) -> None:
        task.cancel()
        self._retired_tasks[task] = action_id
        task.add_done_callback(lambda completed: self._retired_tasks.pop(completed, None))


def _failed_turn(
    pending: PendingAction, error: HarnessTurnFailedError
) -> ActionExecutionResult | None:
    turn_id = pending.action.turn_id
    if not isinstance(turn_id, str):
        return None
    return ActionExecutionResult(
        action_id=pending.action.action_id,
        command=core_protocol.FailTurnEvent(
            expected_turn_id=turn_id, action_id=pending.action.action_id, error=error.error
        ),
    )


def _action_log_ids(pending: PendingAction) -> AbstractContextManager[None]:
    """Bind the Action's own ids, so it never logs as the Turn whose scope runs it.

    The Action's Turn may have ended, and a Session-level Action logs as no Turn.
    """
    return bound_log_ids(turn_id=pending.action.turn_id, action_id=pending.action.action_id)


__all__ = ["SessionActionScheduler"]
