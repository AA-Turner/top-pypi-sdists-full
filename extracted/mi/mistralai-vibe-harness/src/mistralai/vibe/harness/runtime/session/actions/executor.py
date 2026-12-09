"""Outbound interfaces for committed Action execution and transient output."""

from collections.abc import Callable
from typing import Literal, Protocol, runtime_checkable

from ....core import protocol as core_protocol
from ...capabilities.models import HookNotice
from ...capabilities.partial_results import ActionResultPublisher
from ...completion.config import CompletionConfig
from ...completion.models import ModelCompletionDelta
from ...completion.retry_notices import ModelCallRetry
from ...completion.route_catalogue import CompactionRoute
from ...completion.state import CompletionCatalogueSnapshot
from ..events.state import CompletionEventState
from ..state import PendingAction
from .models import ActionAbandonmentResult, ActionExecutionResult


class UnsupportedHarnessActionError(RuntimeError):
    """The configured executor has no handler for a Core-requested Action."""


class ActionLiveOutputPublisher(Protocol):
    """Publish best-effort deltas before the authoritative result commits."""

    def completion_event_state(self, action_id: str) -> CompletionEventState | None: ...

    async def publish(
        self,
        action_id: str,
        purpose: Literal["agent", "compaction"],
        delta: ModelCompletionDelta,
    ) -> None: ...


@runtime_checkable
class RestartableActionLiveOutputPublisher(ActionLiveOutputPublisher, Protocol):
    """A live publisher that can drop a failed attempt of one completion.

    A completion retried from the start must not continue the entries a failed
    attempt opened. After a restart the publisher tracks the retry's output
    from the reserved state again. Once an attempt has opened an entry it
    publishes none of the retry's output; after one that opened none, the
    retry is shown in its place.
    """

    def restart_completion(self, action_id: str) -> None: ...


@runtime_checkable
class RetryReportingActionLiveOutputPublisher(ActionLiveOutputPublisher, Protocol):
    """A live publisher that shows the retry a Turn's model call waits for.

    `retry` is None once no retry is pending: a later attempt answered, or the call ended.
    """

    async def publish_model_retry(
        self, action: core_protocol.LLMCallActionVariant, retry: ModelCallRetry | None
    ) -> None: ...


@runtime_checkable
class ActionResultLiveOutputPublisher(ActionLiveOutputPublisher, Protocol):
    """A live publisher that can show the partial results of a provided tool call it runs."""

    def action_result_publisher(self, action_id: str) -> ActionResultPublisher | None:
        """The publisher of the call's partial results, or None when its result has no place."""
        ...


@runtime_checkable
class HookNoticeLiveOutputPublisher(ActionLiveOutputPublisher, Protocol):
    """A live publisher that persists and streams notices emitted by a running hook."""

    async def publish_hook_notice(self, action_id: str, notice: HookNotice) -> None: ...


class ActionExecutor(Protocol):
    """Execute committed work and return the correlated command for Core."""

    async def execute(
        self,
        pending: PendingAction,
        live_output: ActionLiveOutputPublisher,
    ) -> ActionExecutionResult: ...

    async def abandon(self, pending: PendingAction) -> ActionAbandonmentResult | None:
        """Idempotently clean up Host state for a semantically removed Action."""
        ...


@runtime_checkable
class CompletionRouteExecutor(Protocol):
    """An executor whose completion route a refresh can move to another model."""

    def prepare_completion_route(
        self,
        config: CompletionConfig,
        catalogue: CompletionCatalogueSnapshot | None,
        *,
        compaction: CompactionRoute | None = None,
    ) -> Callable[[], None]:
        """Build the new route and return the step that switches to it.

        ``compaction`` is the separate route of compaction calls; ``None`` sends them
        to ``config``. Building can fail and runs before the refresh commits; the
        switch cannot fail, so the Session runs it only once its new model facts are
        committed.
        """
        ...


__all__ = [
    "ActionExecutor",
    "ActionLiveOutputPublisher",
    "ActionResultLiveOutputPublisher",
    "CompletionRouteExecutor",
    "HookNoticeLiveOutputPublisher",
    "RestartableActionLiveOutputPublisher",
    "UnsupportedHarnessActionError",
]
