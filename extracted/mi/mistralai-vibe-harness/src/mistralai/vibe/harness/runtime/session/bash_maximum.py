"""Hold every bash call to the timeouts the Session's Host runs now.

Core gives a model's bash call without a timeout the declared default, and checks it
against the declared maximum, when the model makes it. A Session restored on a Host with
other timeouts still holds the bash calls it saved under the old ones, or saved unfilled
before Core filled them. Each goes through the same rules before it runs: one without a
timeout gets the current default, and one above the maximum fails alone, with the result
Core gives a fresh call, and the Session goes on.
"""

import json
from collections.abc import Callable

from ...core import protocol as core_protocol
from ...core._native import restored_bash_call
from .actions.executor import ActionExecutor, ActionLiveOutputPublisher
from .actions.models import ActionAbandonmentResult, ActionExecutionResult
from .state import PendingAction


class BashMaximumActionExecutor:
    """Give a bash call without a timeout the current default and refuse one above the
    current maximum; delegate every other Action unchanged.

    ``config`` reads the Session's current Core config, whose bash timeouts are the Host's.
    Core holds each call (``restored_bash_call``), as it does for the Vibe local harness.
    """

    def __init__(
        self,
        delegate: ActionExecutor,
        *,
        config: Callable[[], core_protocol.HarnessConfig],
    ) -> None:
        self._delegate = delegate
        self._config = config

    async def execute(
        self, pending: PendingAction, live_output: ActionLiveOutputPublisher
    ) -> ActionExecutionResult:
        action = pending.action
        if (
            isinstance(action, core_protocol.RuntimeBuiltinToolCallAction)
            and action.call.name == "file_system.bash"
        ):
            bash_timeout = self._config().settings.tools.bash_timeout
            filled, refusal = restored_bash_call(
                json.dumps(action.call.arguments),
                bash_timeout_json=None if bash_timeout is None else bash_timeout.model_dump_json(),
            )
            if refusal is not None:
                return ActionExecutionResult(
                    action_id=action.action_id,
                    command=core_protocol.ToolFailedEvent(
                        action_id=action.action_id,
                        call_id=action.call_id,
                        result=core_protocol.ToolFailureResult.model_validate_json(refusal),
                    ),
                )
            if filled is not None:
                call = action.call.model_copy(update={"arguments": json.loads(filled)})
                action = action.model_copy(update={"call": call})
                pending = pending.model_copy(update={"action": action})
        return await self._delegate.execute(pending, live_output)

    async def abandon(self, pending: PendingAction) -> ActionAbandonmentResult | None:
        return await self._delegate.abandon(pending)


__all__ = ["BashMaximumActionExecutor"]
