"""Execute committed Actions through Workflow activities and sandbox handlers."""

import asyncio
from collections.abc import Awaitable, Callable, Mapping, Sequence

from pydantic import JsonValue
from temporalio.exceptions import ActivityError, ApplicationError

from ....core import protocol as core_protocol
from ...completion.config import (
    CORRELATION_ID_HEADER,
    CompletionConfig,
    completion_response_format,
    response_format_mapper,
)
from ...completion.execution import stream_timeout_failure, task_is_cancelling
from ...completion.metadata import with_host_completion_metadata
from ...completion.models import CompletionExecutionFailed, CompletionPurpose
from ...completion.policy import (
    DEFAULT_COMPLETION_REQUEST_POLICY,
    CompletionRequestPolicy,
    is_standalone_compaction,
)
from ...completion.profile.stream_guard import STREAM_IDLE_SECONDS, StreamStalledError
from ...completion.request import completion_history_head_after
from ...completion.route_catalogue import CompactionRoute
from ...completion.state import CompletionCatalogueSnapshot
from ...completion.structured_output import (
    OutputTypeUnsupportedError,
    agent_request_response_format,
    name_refused_output_type,
)
from ...logging import get_logger
from ...observability import (
    CompletionObservationContext,
    ObservationContext,
    observation_context_factory,
)
from ...sandbox import show_partial_results_at
from ...session.actions.execution import PendingLLMActionExecutor, execute_pending_action
from ...session.actions.executor import (
    ActionExecutor,
    ActionLiveOutputPublisher,
    CompletionRouteExecutor,
)
from ...session.actions.materialization import completion_outcome_to_action_result
from ...session.actions.models import ActionExecutionResult
from ...session.events.production import tool_result_entry_id
from ...session.events.state import CompletionEventState
from ...session.state import PendingAction, PendingLLMAction
from ...tools.handler import BuiltinToolHandler, FilesystemHandler
from .activity_failures import (
    build_completion_failure,
    build_completion_headers_failure,
    is_completion_history_unavailable,
)
from .completion_history import CompletionHistoryUnavailableError
from .session_events import (
    WorkflowCompletionEventTarget,
    WorkflowSessionEventPublisher,
    WorkflowStartedHistoryTask,
    WorkflowToolResultTarget,
)

logger = get_logger(__name__)


class WorkflowActionExecutor(ActionExecutor, PendingLLMActionExecutor, CompletionRouteExecutor):
    """Schedule completions as activities and use Workflow-aware tool handlers.

    The optional header provider runs before each completion is scheduled. Its
    failures propagate so a request cannot proceed with stale privacy headers.
    A refresh can move it to another completion route; the next activity then
    calls the new model with the catalogue snapshot the refresh looked up.
    ``compaction`` sends the compaction calls to a separate model; None sends them
    to ``completion``.
    ``on_model_call_scheduled`` is called with the Action's Turn id and the call's
    purpose in Workflow code just before each model call is scheduled, after the
    checks that can refuse it, also while Workflow code replays, so a listener that
    keeps state rebuilds it; one that raises is logged and never changes the call.
    ``on_model_call_returned`` is called the same way when the call's activity returns
    a result, with the Turn id and how long its last attempt ran in the activity.
    """

    def __init__(
        self,
        *,
        completion: CompletionConfig,
        completion_http_headers: Mapping[str, str] | None = None,
        completion_http_headers_provider: Callable[[], Awaitable[Mapping[str, str]]] | None = None,
        completion_metadata: Mapping[str, JsonValue] | None = None,
        runtime_builtin_tools: Mapping[
            core_protocol.RuntimeBuiltinToolName,
            BuiltinToolHandler,
        ]
        | None = None,
        filesystem: FilesystemHandler | None = None,
        session_event_publisher: WorkflowSessionEventPublisher | None = None,
        session_id: str | None = None,
        completion_observation_context: CompletionObservationContext | None = None,
        first_output_timeout_seconds: float | None = None,
        stream_idle_timeout_seconds: float = STREAM_IDLE_SECONDS,
        completion_catalogue: CompletionCatalogueSnapshot | None = None,
        completion_policy: CompletionRequestPolicy = DEFAULT_COMPLETION_REQUEST_POLICY,
        compaction: CompactionRoute | None = None,
        on_model_call_scheduled: Callable[[str | None, CompletionPurpose], None] | None = None,
        on_model_call_returned: Callable[[str | None, float], None] | None = None,
    ) -> None:
        self._completion = completion
        self._on_model_call_scheduled = on_model_call_scheduled
        self._on_model_call_returned = on_model_call_returned
        self._compaction = compaction
        self._completion_http_headers = (
            dict(completion_http_headers) if completion_http_headers is not None else None
        )
        self._completion_metadata = dict(completion_metadata or {})
        self._completion_http_headers_provider = completion_http_headers_provider
        self._runtime_builtin_tools = dict(runtime_builtin_tools or {})
        self._filesystem = filesystem
        self._session_event_publisher = session_event_publisher
        self._session_id = (
            session_id
            if session_id is not None
            else (
                session_event_publisher.session_id if session_event_publisher is not None else None
            )
        )
        self._observation_context_for_turn = observation_context_factory(
            completion_observation_context
        )
        self._first_output_timeout_seconds = first_output_timeout_seconds
        self._stream_idle_timeout_seconds = stream_idle_timeout_seconds
        self._completion_catalogue = completion_catalogue
        self._completion_policy = completion_policy

    async def execute(
        self,
        pending: PendingAction,
        live_output: ActionLiveOutputPublisher,
    ) -> ActionExecutionResult:
        with show_partial_results_at(self._partial_result_target(pending)):
            return await execute_pending_action(
                pending,
                live_output,
                llm_executor=self,
                runtime_builtin_tools=self._runtime_builtin_tools,
                filesystem=self._filesystem,
            )

    def _partial_result_target(self, pending: PendingAction) -> WorkflowToolResultTarget | None:
        """Where a built-in tool call shows its partial results, once clients see its entry."""

        if self._session_event_publisher is None or not isinstance(
            pending.action, core_protocol.RuntimeBuiltinToolCallAction
        ):
            return None
        return self._session_event_publisher.tool_result_target(
            tool_result_entry_id(pending.action.action_id)
        )

    async def execute_llm_action(
        self,
        pending: PendingLLMAction,
        live_output: ActionLiveOutputPublisher,
    ) -> ActionExecutionResult:
        # Importing this module registers the activity in worker processes and
        # schedules it through the Workflows wrapper inside Workflow code.
        from .completion import (
            WorkflowCompletionActivityRequest,
            decode_history_unavailable_fallback,
            model_completion,
            oversized_completion_input,
            with_carried_text,
            with_shown_entries,
            without_carried_text,
        )

        completion_events = live_output.completion_event_state(pending.action.action_id)
        completion_request = pending.request
        if completion_request.purpose == "agent":
            try:
                response_format = agent_request_response_format(
                    pending.action.output_type,
                    config_response_format=completion_response_format(self._completion),
                    mapper=response_format_mapper(self._completion),
                    model=self._completion.model,
                    structured_outputs=(
                        self._completion_catalogue.structured_output
                        if self._completion_catalogue is not None
                        else None
                    ),
                )
            except OutputTypeUnsupportedError as error:
                return completion_outcome_to_action_result(
                    pending.action,
                    CompletionExecutionFailed(failure=error.failure),
                    completion_events=completion_events,
                )
            completion_request = completion_request.model_copy(
                update={"response_format": response_format}
            )
        provider, catalogue = self._completion, self._completion_catalogue
        if completion_request.purpose == "compaction" and self._compaction is not None:
            provider, catalogue = self._compaction.config, self._compaction.catalogue
        observation_context = self._observation_context_for_turn(pending.action.turn_id)
        completion_request = with_host_completion_metadata(
            completion_request, self._completion_metadata, observation_context
        )
        current_headers = dict(self._completion_http_headers or {})
        if self._completion_http_headers_provider is not None:
            try:
                current_headers.update(await self._completion_http_headers_provider())
            except ActivityError as error:
                return completion_outcome_to_action_result(
                    pending.action,
                    CompletionExecutionFailed(failure=build_completion_headers_failure(error)),
                    completion_events=completion_events,
                )
        history = pending.completion_history
        # Completion history runs only on pinned workers (vibe.code, vibe.bot; ADR 0017), so
        # workflow and activity stay on the same build. Strip workflow-only reconciliation fields
        # from `base` anyway so the activity payload stays small and carries only `base.ref`.
        activity_history = (
            history.model_copy(
                update={
                    "base": history.base.model_copy(
                        update={"prefix": None, "tool_catalog_sha256": None}
                    )
                }
            )
            if history is not None and history.base is not None
            else history
        )
        omit_tools = history is not None and (
            history.tool_catalog == "read" or is_standalone_compaction(completion_request)
        )
        event_target = (
            self._session_event_publisher.completion_event_target(completion_events)
            if self._session_event_publisher is not None
            else None
        )
        activity_request = WorkflowCompletionActivityRequest(
            request=(
                completion_request.model_copy(
                    update={"messages": [], **({"tools": []} if omit_tools else {})}
                )
                if history is not None
                else completion_request
            ),
            provider=provider,
            http_headers=_action_completion_http_headers(current_headers, pending.action.action_id),
            event_target=event_target,
            observation_context=observation_context,
            # Omit when `event_target` already carries the same Session id so normal live
            # completions stay wire-compatible with pre-0.1.39 workers and avoid duplicating
            # the UUID in Temporal history.
            session_id=_activity_session_id(event_target, self._session_id),
            first_output_timeout_seconds=self._first_output_timeout_seconds,
            # The default stays unset, so workers that predate the field accept it.
            stream_idle_timeout_seconds=(
                None
                if self._stream_idle_timeout_seconds == STREAM_IDLE_SECONDS
                else self._stream_idle_timeout_seconds
            ),
            catalogue=catalogue,
            genai_parent=pending.genai_parent,
            completion_policy=self._completion_policy,
            history=activity_history,
        )
        # Temporal would retry a Workflow task that schedules a too-large request forever.
        oversized = oversized_completion_input(activity_request, path="primary")
        if oversized is not None:
            return completion_outcome_to_action_result(
                pending.action,
                CompletionExecutionFailed(failure=oversized),
                completion_events=completion_events,
            )
        self._model_call_scheduled(pending.action.turn_id, completion_request.purpose)
        # The entries an earlier attempt showed, which a resend carries without showing them again.
        carried: Sequence[WorkflowStartedHistoryTask] = ()
        started: Sequence[WorkflowStartedHistoryTask] = ()
        try:
            try:
                activity_result = await model_completion(activity_request)
            except (CompletionHistoryUnavailableError, ApplicationError, ActivityError) as error:
                if history is None or not is_completion_history_unavailable(error):
                    raise
                fallback = decode_history_unavailable_fallback(error)
                carried = fallback.shown_entries
                if task_is_cancelling():
                    # The Session retired this Action while the call read its history.
                    raise asyncio.CancelledError from None
                history = None
                fallback_event_target = activity_request.event_target
                fallback_observation_context = activity_request.observation_context
                if fallback.shown_entries:
                    if self._session_event_publisher is not None:
                        self._session_event_publisher.adopt_started_history_tasks(
                            fallback.shown_entries
                        )
                    if completion_events is not None:
                        completion_events = with_shown_entries(
                            completion_events, fallback.shown_entries
                        )
                        fallback_event_target = (
                            self._session_event_publisher.completion_event_target(
                                without_carried_text(completion_events)
                            )
                            if self._session_event_publisher is not None
                            else None
                        )
                elif not fallback.live:
                    if (
                        fallback_event_target is not None
                        and fallback_event_target.session_id is not None
                        and (
                            fallback_observation_context is None
                            or "session_id" not in fallback_observation_context.attributes
                        )
                    ):
                        fallback_observation_context = ObservationContext(
                            attributes={
                                **(
                                    fallback_observation_context.attributes
                                    if fallback_observation_context is not None
                                    else {}
                                ),
                                "session_id": fallback_event_target.session_id,
                            }
                        )
                    fallback_event_target = None
                fallback_request = activity_request.model_copy(
                    update={
                        "request": completion_request,
                        "history": None,
                        "event_target": fallback_event_target,
                        "observation_context": fallback_observation_context,
                        "session_id": _activity_session_id(fallback_event_target, self._session_id),
                        "prior_stalls": fallback.prior_stalls,
                        "prior_attempts": fallback.prior_attempts,
                    }
                )
                oversized = oversized_completion_input(fallback_request, path="fallback")
                if oversized is not None:
                    return completion_outcome_to_action_result(
                        pending.action,
                        CompletionExecutionFailed(failure=oversized),
                        completion_events=completion_events,
                    )
                activity_result = await model_completion(fallback_request)
                if completion_events is not None and activity_result.completion_events is not None:
                    # A discard closes the carried entries with the text clients saw.
                    activity_result = activity_result.model_copy(
                        update={
                            "completion_events": with_carried_text(
                                activity_result.completion_events, completion_events
                            )
                        }
                    )
            started = activity_result.started_history_tasks
            self._model_call_returned(pending.action.turn_id, activity_result.duration_seconds)
        except StreamStalledError as error:
            # Outside Temporal, the activity wrapper re-raises the last attempt's error.
            return _stream_timeout_result(pending, str(error), completion_events)
        except ActivityError as error:
            return completion_outcome_to_action_result(
                pending.action,
                CompletionExecutionFailed(failure=build_completion_failure(error)),
                completion_events=completion_events,
            )
        finally:
            if task_is_cancelling() and (carried or started):
                # Nothing reads a retired Action's result, so the entries its call started complete
                # here, with the carried ones: a resend never learns of them. The call may also
                # have finished before the cancel reached it (an activity sees a cancel only on a
                # heartbeat). A result the Runtime took just before the stop committed is not
                # covered.
                await self._complete_entries_of_retired_call([*carried, *started])
        if not task_is_cancelling() and self._session_event_publisher is not None:
            self._session_event_publisher.adopt_started_history_tasks(started)
        completion_history = (
            completion_history_head_after(
                history,
                activity_result.history_ref,
                tools=completion_request.tools,
            )
            if history is not None and activity_result.history_ref is not None
            else None
        )
        return completion_outcome_to_action_result(
            pending.action,
            name_refused_output_type(
                activity_result.outcome,
                completion_request.response_format,
                pending.action.output_type,
            ),
            completion_events=activity_result.completion_events,
            completion_history=completion_history,
            completion_history_mode=activity_result.completion_history_mode,
        )

    def _model_call_returned(self, turn_id: str | None, duration_seconds: float | None) -> None:
        if self._on_model_call_returned is None or duration_seconds is None:
            return
        try:
            self._on_model_call_returned(turn_id, duration_seconds)
        except Exception as error:
            logger.warning(
                "Model call listener failed", turn_id=turn_id, error_type=type(error).__name__
            )

    def _model_call_scheduled(self, turn_id: str | None, purpose: CompletionPurpose) -> None:
        if self._on_model_call_scheduled is None:
            return
        try:
            self._on_model_call_scheduled(turn_id, purpose)
        except Exception as error:
            logger.warning(
                "Model call listener failed", turn_id=turn_id, error_type=type(error).__name__
            )

    def prepare_completion_route(
        self,
        config: CompletionConfig,
        catalogue: CompletionCatalogueSnapshot | None,
        *,
        compaction: CompactionRoute | None = None,
    ) -> Callable[[], None]:
        def switch() -> None:
            self._completion = config
            self._completion_catalogue = catalogue
            self._compaction = compaction

        return switch

    async def abandon(self, pending: PendingAction) -> None:
        """Base Workflow Actions have no route-specific semantic cleanup."""

        del pending

    async def _complete_entries_of_retired_call(
        self, tasks: Sequence[WorkflowStartedHistoryTask]
    ) -> None:
        """Complete the entries a retired Action's model call started: nothing reads its result."""

        publisher = self._session_event_publisher
        if publisher is None:
            return
        from .completion import complete_entries_of_stopped_call

        publisher.adopt_started_history_tasks(tasks)
        await complete_entries_of_stopped_call(publisher, tasks)


def _activity_session_id(
    event_target: WorkflowCompletionEventTarget | None,
    session_id: str | None,
) -> str | None:
    """Return an explicit Session id only when `event_target` does not already carry it.

    Omitting `session_id` when `event_target` already holds the identical value keeps normal
    live completions wire-compatible with pre-0.1.39 workers and avoids duplicating the UUID
    in Temporal history.
    """

    if event_target is not None and event_target.session_id == session_id:
        return None
    return session_id


def _action_completion_http_headers(
    host_headers: Mapping[str, str] | None,
    action_id: str,
) -> dict[str, str] | None:
    """Scope the Host's completion headers to one Action.

    The Host decides whether a call carries gateway headers. When it supplies
    none, none is added: a gateway may reject an unknown `x-internal-*` header.
    """

    if not host_headers:
        return None
    # The durable action ID is stable across activity retries and unique
    # per Action, so it replaces any session-level correlation.
    headers = {
        name: value for name, value in host_headers.items() if name.lower() != CORRELATION_ID_HEADER
    }
    headers[CORRELATION_ID_HEADER] = action_id
    return headers


def _stream_timeout_result(
    pending: PendingLLMAction,
    message: str,
    completion_events: CompletionEventState | None,
) -> ActionExecutionResult:
    """Fail only this Turn once every completion attempt timed out, so the Session stays usable."""

    return completion_outcome_to_action_result(
        pending.action,
        CompletionExecutionFailed(failure=stream_timeout_failure(message)),
        completion_events=completion_events,
    )


__all__ = ["WorkflowActionExecutor"]
