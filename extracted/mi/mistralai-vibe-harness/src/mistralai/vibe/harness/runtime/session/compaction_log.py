"""Log one line when an automatic compaction starts, so a run shows why its context was compacted.

Core decides to compact when its input estimate or the last reported context reaches the
threshold, and keeps both numbers to itself. This line carries what the Runtime can see at that
moment: the threshold and image cost from the Session's model facts, the context size the model
last reported, and the Runtime's own estimate of the compaction request. The Runtime estimate
counts each image at a fixed size of its own, so it approximates Core's, never equals it.
"""

import contextlib
from collections.abc import Callable

from ...core import protocol as core_protocol
from ..completion.models import CompletionImageContentPart, CompletionRequest
from ..completion.policy import estimate_input_tokens
from ..logging import get_logger
from .actions.executor import ActionExecutor, ActionLiveOutputPublisher
from .actions.models import ActionAbandonmentResult, ActionExecutionResult
from .state import PendingAction, PendingLLMAction

COMPACTION_STARTED_EVENT = "harness.compaction_started"
COMPACTION_STARTED_LOG_FAILED_EVENT = "harness.compaction_started_log_failed"

logger = get_logger(__name__)


class CompactionStartLogExecutor:
    """Log each automatic compaction's first attempt, then delegate every Action unchanged.

    ``config`` reads the Session's current Core config. The module logger drops the line while
    a Workflow replays, so one compaction is logged once.
    """

    def __init__(
        self,
        delegate: ActionExecutor,
        *,
        session_id: str,
        config: Callable[[], core_protocol.HarnessConfig],
    ) -> None:
        self._delegate = delegate
        self._session_id = session_id
        self._config = config
        # Kept in memory only: after a restore it is unknown until the next model call reports it.
        self._reported_context_tokens: int | None = None

    async def execute(
        self, pending: PendingAction, live_output: ActionLiveOutputPublisher
    ) -> ActionExecutionResult:
        action = pending.action
        if (
            isinstance(pending, PendingLLMAction)
            and isinstance(action, core_protocol.AutomaticCompactionLLMCallAction)
            and action.attempt == 1
        ):
            self._log_started(action, pending.request)
        result = await self._delegate.execute(pending, live_output)
        if isinstance(action, core_protocol.AgentLLMCallAction):
            self._remember_reported_tokens(result)
        return result

    async def abandon(self, pending: PendingAction) -> ActionAbandonmentResult | None:
        return await self._delegate.abandon(pending)

    def _remember_reported_tokens(self, result: ActionExecutionResult) -> None:
        command = result.command
        if isinstance(command, core_protocol.CompletionSucceededEvent):
            self._reported_context_tokens = command.result.usage.total_tokens

    def _log_started(
        self,
        action: core_protocol.AutomaticCompactionLLMCallAction,
        request: CompletionRequest,
    ) -> None:
        # On a replay the line is dropped, but its fields are still computed: compactions are
        # rare, and one replay probe for the whole Runtime beats a guard per call site.
        try:
            facts = self._config().settings.context.model_facts
            logger.info(
                COMPACTION_STARTED_EVENT,
                session_id=self._session_id,
                turn_id=action.turn_id,
                compaction_id=action.compaction_id,
                token_threshold=facts.compaction_threshold,
                context_window=facts.context_window,
                reported_context_tokens=self._reported_context_tokens,
                runtime_estimated_input_tokens=estimate_input_tokens(request),
                image_count=count_images(request),
                image_token_cost=facts.image_cost.tokens,
            )
        except Exception as error:  # noqa: BLE001 - a diagnostic line never changes the Session.
            # The error type only: a failure building the line may echo request content.
            with contextlib.suppress(Exception):
                logger.warning(
                    COMPACTION_STARTED_LOG_FAILED_EVENT,
                    session_id=self._session_id,
                    turn_id=action.turn_id,
                    error_type=type(error).__name__,
                )


def count_images(request: CompletionRequest) -> int:
    """Count the image parts across every message of ``request``."""

    count = 0
    for message in request.messages:
        content = getattr(message, "content", None)
        if isinstance(content, list):
            count += sum(1 for part in content if isinstance(part, CompletionImageContentPart))
    return count


__all__ = [
    "COMPACTION_STARTED_EVENT",
    "COMPACTION_STARTED_LOG_FAILED_EVENT",
    "CompactionStartLogExecutor",
    "count_images",
]
