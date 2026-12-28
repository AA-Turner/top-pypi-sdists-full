"""Harness-native model completion activity for Workflow hosts.

`model_completion()` is registered as the durable `harness_model_completion` activity.
It builds one provider from serializable host configuration, calls the shared
`execute_completion()` behavior, publishes best-effort deltas through the
Workflow event context, and returns the authoritative outcome.

Our own limits end a call before any Temporal timeout does. The shared stream guard
fails a silent stream with `StreamStalledError`. The first stall of a model call before
its first output fails the attempt, so Temporal retries it with a new request, even when
the other failures
have spent the retry budget. A later stall returns a failed completion. So does a stall
or any other failure after the attempt showed live output: a retry could not continue
the entries already shown, and the Workflow closes them. A stream that breaks or stalls
mid-answer, one that ends there without its finished item, and a compaction reply with
no part, are retried inside the call (`CompletionRequestPolicy.stream_retries`); the
retry is not shown live, and the terminal events replace or close empty the entries of
the failed attempt. A temporary model failure that the call returns (a retryable failure other
than a timeout, the caller's own rate limit, or a 429 whose Retry-After the provider's
stream-open retries already waited for) fails the attempt while the retry budget lasts,
so Temporal runs the call again.
A live attempt that Temporal runs again for a temporary failure, a first stall or an
unclassified error, having given clients no live update, hands the call over in its
last heartbeat, and the next attempt is then shown live unless it carries tool calls an
earlier attempt showed; an attempt Temporal runs again after a
worker shutdown, a crash, a heartbeat or start-to-close timeout is not shown live, as the one
before may have shown text, nor is any attempt after it. An activity reset restarts at a first
attempt, which is shown live. An attempt whose retry inside the
call started a second provider call does not run again: any failure after it, a stall
included, returns a failed completion, so one Temporal attempt spends the retries of one
rate-limited activity execution. When the call deadline ends the backoff before the
retry's call starts, the activity handles the retried failure as it would without the
retry. A call that runs past its deadline returns a failed completion. The attempt's
usage covers every provider call it made.
Each fails only the Turn. The heartbeat follows the stream: it stops a short grace period
after the idle limit, so a stuck activity is also caught by its heartbeat timeout, but a
stalled attempt still ends with its own error first. The heartbeat details carry the
stall count to the next attempt.
"""

import asyncio
import contextlib
import itertools
import os
import time
from collections.abc import AsyncIterator, Callable, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Annotated, NoReturn, assert_never

import mistralai.workflows as workflows
import temporalio.activity
import temporalio.exceptions
import temporalio.workflow
from mistralai.workflows.core.config.config import config as workflows_config
from pydantic import (
    ConfigDict,
    Field,
    JsonValue,
    SerializerFunctionWrapHandler,
    TypeAdapter,
    ValidationError,
    field_serializer,
)
from temporalio.exceptions import ActivityError, ApplicationError

from ....app_server import session as harness_session
from ....app_server.session.models.configuration import WORKFLOW_COMPLETION_DEADLINE_SECONDS
from ....core import protocol as core_protocol
from ....session_values import EncryptedValue
from ...completion.config import (
    CompletionConfig,
    build_completion_provider,
    completion_config_type,
)
from ...completion.execution import (
    ProgressWatchedProvider,
    RestartableCompletionDeltaPublisher,
    execute_observed_completion,
)
from ...completion.history_metrics import (
    record_append_wait,
    record_fallback,
    record_input_message_bytes,
    record_plan,
    record_read_download_bytes,
    record_read_duration,
)
from ...completion.models import (
    CompletionExecutionFailed,
    CompletionExecutionResult,
    CompletionFailure,
    CompletionRequestVariant,
    CompletionStreamItem,
    CompletionToolDefinition,
    ModelCallProgress,
    ModelCompletionDelta,
)
from ...completion.policy import DEFAULT_COMPLETION_REQUEST_POLICY, CompletionRequestPolicy
from ...completion.profile.stream_guard import (
    STALL_RETRIES,
    STREAM_IDLE_SECONDS,
    StreamStalledError,
    should_retry_stall,
)
from ...completion.request import render_completion_messages
from ...completion.retry import (
    RETRY_STOPPED_BY,
    Http500Streak,
    RetryStopReason,
    failure_after_retries,
    http_500_streak,
    http_500_streak_failure,
)
from ...completion.retry_notices import ModelCallRetry, ModelCallRetryReporter
from ...completion.route_catalogue import record_refused_image_limit, refused_image_limit
from ...completion.state import (
    STORED_COMPLETION_HISTORY_RECORD_ADAPTER,
    CompletionCatalogueSnapshot,
    CompletionHistoryRef,
    CompletionHistoryRequest,
    StoredToolCatalogRecord,
)
from ...genai import GenAISpanParent
from ...http_pool import (
    DEFAULT_HTTP_TRANSPORT_POOL_POLICY,
    HttpTransportPool,
    HttpTransportPoolPolicy,
)
from ...logging import bound_log_ids, get_logger
from ...model import RuntimeModel
from ...observability import (
    ModelAttemptProgress,
    ModelAttemptStarted,
    ObservabilityEvent,
    ObservabilitySink,
    ObservationContext,
    fan_out,
    model_attempt_started,
)
from ...session.actions.materialization import CALLER_RATE_LIMITED_REASON
from ...session.events.completion import build_completion_delta_batch, restart_completion_events
from ...session.events.model_retries import build_model_retry_batch
from ...session.events.state import (
    CompletionEventState,
    CompletionHistoryEntry,
    CompletionMessageEntry,
    CompletionReasoningEntry,
    CompletionToolCallEntry,
    SessionEventBatch,
)
from .activity_failures import unclassified_completion_failure
from .completion_credentials import completion_credentials
from .completion_history import (
    CompletionHistoryMode,
    CompletionHistoryPayloadTooLargeError,
    CompletionHistoryUnavailableError,
    completion_history_mode,
    completion_history_store,
)
from .completion_input_metrics import (
    OversizedCompletionInputPath,
    record_oversized_completion_input,
)
from .content_encryption import (
    MAX_WORKFLOW_PAYLOAD_BYTES,
    activity_payloads_sealed,
    open_compact_from_codec,
    scheduled_argument_bytes,
    seal_compact_for_codec,
    sealable_activity,
    supports_encoded_payload_size_estimate,
)
from .session_events import (
    WorkflowCompletionEventTarget,
    WorkflowSessionEventPublisher,
    WorkflowStartedHistoryTask,
)

COMPLETION_ACTIVITY_NAME = "harness_model_completion"
_COMPLETION_TIMEOUT = timedelta(minutes=20)
# Below `_COMPLETION_TIMEOUT`, so our clear error ends a long call before Temporal cuts it.
# The Workflow host refuses, at Session start, a stream idle limit that is not below it.
COMPLETION_DEADLINE_SECONDS = WORKFLOW_COMPLETION_DEADLINE_SECONDS
_COMPLETION_DEADLINE_SECONDS = COMPLETION_DEADLINE_SECONDS
# Once the stream has yielded, this much silence means it is stalled, unless the
# request names its own limit.
_STREAM_IDLE_SECONDS = STREAM_IDLE_SECONDS
# Heartbeats go on this long after the idle limit, so that the stall error, not the
# heartbeat timeout, ends a stalled attempt.
_STALL_EXIT_GRACE_SECONDS = 30.0
# Below `_STALL_EXIT_GRACE_SECONDS`: a stalled stream that does not close is left behind.
_STREAM_CLOSE_TIMEOUT_SECONDS = 10.0
# Live updates are a side channel: a slow events endpoint must not hold the model call.
_LIVE_UPDATE_TIMEOUT_SECONDS = 5.0
# The retry budget of the other failures, a temporary model failure included; a stall's
# own retry comes on top of it. The Agents SDK declares the variable
# (`AppSettings.completion_max_attempts`); it is read here, when the worker imports the
# activity, because the activity's Temporal retry policy is fixed then. Read it as the SDK
# does: in any casing, and of two casings the last one in the environment counts.
_COMPLETION_MAX_ATTEMPTS_ENV = "AGENTS_SDK_COMPLETION_MAX_ATTEMPTS"


def _worker_int_setting(name: str, *, ge: int, default: int) -> int:
    """Read the worker setting `name` as the Agents SDK does: in any casing, and of two casings
    the last one in the environment counts. Unset or empty, it is `default`."""
    return TypeAdapter(Annotated[int, Field(ge=ge)], config=ConfigDict(title=name)).validate_python(
        {key.upper(): value for key, value in os.environ.items()}.get(name) or default
    )


_COMPLETION_MAX_ATTEMPTS = _worker_int_setting(_COMPLETION_MAX_ATTEMPTS_ENV, ge=1, default=3)
_HEARTBEAT_INTERVAL_SECONDS = 5
# The activity attempts in a row the provider may fail with HTTP 500 before the call stops
# being run again (`http_500_streak_failure`), even with budget left: a 500 that a request keeps
# getting, as for a revived Session the provider cannot take, would otherwise spend the whole
# budget. The Agents SDK declares the variable (`AppSettings.completion_max_http_500_attempts`);
# it is read as `_COMPLETION_MAX_ATTEMPTS` is. 0 turns the check off.
_COMPLETION_MAX_HTTP_500_ATTEMPTS_ENV = "AGENTS_SDK_COMPLETION_MAX_HTTP_500_ATTEMPTS"
_COMPLETION_MAX_HTTP_500_ATTEMPTS = _worker_int_setting(
    _COMPLETION_MAX_HTTP_500_ATTEMPTS_ENV, ge=0, default=3
)
# Live batch ids are unique across a call's attempts: an attempt numbers its batches from
# its own block, far above what one attempt sends. An activity reset numbers from the first
# block again, and may repeat the ids of the attempts before it.
_LIVE_BATCHES_PER_ATTEMPT = 1_000_000
_HEARTBEAT_TIMEOUT = timedelta(seconds=15)
# Both stay below `_HEARTBEAT_TIMEOUT`, so store I/O fails or falls back instead of stalling the
# activity.
_HISTORY_READ_TIMEOUT_SECONDS = 10.0
_HISTORY_APPEND_WAIT_TIMEOUT_SECONDS = 5.0
_LLM_RATE_LIMIT_DEFAULT_KEY = "__AGENTS_COMPLETION_RATE_LIMIT_KEY"
logger = get_logger(__name__)
# The entries an attempt showed in its heartbeat details, after the stall count.
_SHOWN_ENTRIES = TypeAdapter(list[WorkflowStartedHistoryTask])
# The sinks installed by `add_workflow_activity_sink`, in installation order and distinct
# by identity.
_activity_sinks: tuple[ObservabilitySink, ...] = ()


class WorkflowCompletionActivityRequest(RuntimeModel):
    """Serializable inputs needed to execute one model Action in an activity."""

    request: CompletionRequestVariant
    provider: CompletionConfig
    http_headers: dict[str, str] | None = None
    event_target: WorkflowCompletionEventTarget | None = None
    observation_context: ObservationContext | None = None
    # Omitted when unset so workers that predate the field still accept the request.
    session_id: str | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    # Omitted when unset so workers that predate the field still accept the request.
    first_output_timeout_seconds: float | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    # Omitted when unset so workers that predate the field still accept the request.
    # Unset keeps the activity's own idle limit.
    stream_idle_timeout_seconds: float | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    # What the provider's catalogue said about the model, when the Session asked it.
    catalogue: CompletionCatalogueSnapshot | None = None
    genai_parent: GenAISpanParent | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    completion_policy: CompletionRequestPolicy = DEFAULT_COMPLETION_REQUEST_POLICY
    history: CompletionHistoryRequest | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    # Stalls and attempts already consumed by a prior activity that fell back to the full list
    # after a mid-retry history-read failure. Omitted when 0 so older workers still accept it.
    prior_stalls: Annotated[int, Field(ge=0)] = Field(
        default=0,
        exclude_if=lambda value: value == 0,
    )
    prior_attempts: Annotated[int, Field(ge=0)] = Field(
        default=0,
        exclude_if=lambda value: value == 0,
    )

    @field_serializer("completion_policy", mode="wrap")
    def _drop_host_only_policy_fields(
        self, policy: CompletionRequestPolicy, handler: SerializerFunctionWrapHandler
    ) -> object:
        # The Host resolves the stream idle limit before the activity and sends it as
        # `stream_idle_timeout_seconds`; workers that predate the policy's stream fields
        # forbid them, so a custom default or ceiling stays off the activity payload. The
        # sleep limit is read by the local Host only.
        data = handler(policy)
        if isinstance(data, dict):
            for name in _HOST_ONLY_POLICY_FIELDS:
                data.pop(name, None)
        return data


_HOST_ONLY_POLICY_FIELDS = (
    "stream_idle_timeout_seconds",
    "max_stream_idle_timeout_seconds",
    "max_time_with_sleep_seconds",
    "retry_seconds_after_sleep",
    "catalogue_credential_timeout_seconds",
)

# Temporal fails a Workflow task whose command carries more than 2 MiB of payloads and
# retries the task without end, so a model request above that would hang its Turn. The
# Host refuses a request above this size instead; the margin leaves room for the headers
# and the codec's overhead. When `PayloadEncoder.estimate_encoded_payload_size` is
# available, the Host sizes the post-compression / post-encryption / offloading payload
# and still refuses oversized payloads that remain inline (for example below an offload
# threshold or without offloading context); on older `mistralai` versions it falls back to
# pre-compression sizing and skips when offloading is configured.
#
# A history records a refusal as a compaction request where the agent request would be.
# Both are calls to the same activity, so Temporal would not notice a replay that decides
# otherwise: it would read the summary as the agent's answer. Workflow code is pinned
# (ADR 0017), so a history replays on the build that recorded it, which measures the same
# request against the same limit. Changing compression, encryption, offloading thresholds,
# or `mistralai` estimator availability on a running build is not supported: any of those
# changes what a replay decides, so they ship with a new build.
MAX_COMPLETION_INPUT_BYTES = MAX_WORKFLOW_PAYLOAD_BYTES
COMPLETION_INPUT_TOO_LARGE_REASON = "workflow_payload_too_large"


def oversized_completion_input(
    activity_request: WorkflowCompletionActivityRequest,
    *,
    path: OversizedCompletionInputPath,
) -> CompletionFailure | None:
    """Return the failure of a model request too large to schedule, or `None`.

    The failure is a `context_overflow`, so Core compacts the Session and sends a smaller
    request, or fails the Turn when it cannot. When ``PayloadEncoder`` exposes
    ``estimate_encoded_payload_size``, the size reflects Workflows compression, encryption,
    and offloading eligibility; otherwise falls back to pre-compression sizing and skips
    when offloading is configured.

    Workflow code is pinned (ADR 0017): a history replays on the build that recorded
    it, so the replay measures the same request against the same limit and decides as
    the run did.
    """

    if not temporalio.workflow.in_workflow():
        return None
    if (
        not supports_encoded_payload_size_estimate()
        and workflows_config.worker.temporal_payload_offloading is not None
    ):
        return None
    size = scheduled_argument_bytes(activity_request)
    if size <= MAX_COMPLETION_INPUT_BYTES:
        return None
    record_oversized_completion_input(size, path=path)
    logger.warning(
        "workflow_completion_input_too_large",
        request_bytes=size,
        limit_bytes=MAX_COMPLETION_INPUT_BYTES,
        path=path,
    )
    return CompletionFailure(
        kind="context_overflow",
        message=(
            f"The model request is {size} bytes, over the {MAX_COMPLETION_INPUT_BYTES} "
            "bytes a Workflow can send to a model call."
        ),
        details={
            "reason": COMPLETION_INPUT_TOO_LARGE_REASON,
            "request_bytes": size,
            "limit_bytes": MAX_COMPLETION_INPUT_BYTES,
        },
    )


class WorkflowCompletionActivityResult(RuntimeModel):
    """Authoritative outcome returned to the Workflow."""

    outcome: CompletionExecutionResult
    completion_events: CompletionEventState | None = None
    started_history_tasks: list[WorkflowStartedHistoryTask] = Field(default_factory=list)
    completion_history_mode: CompletionHistoryMode = Field(
        default=CompletionHistoryMode.OFF,
        exclude_if=lambda mode: mode is CompletionHistoryMode.OFF,
    )
    history_ref: CompletionHistoryRef | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    duration_seconds: float | None = Field(
        default=None, ge=0, exclude_if=lambda value: value is None
    )
    """How long the attempt that returned this result ran in the activity."""


class _TemporaryCompletionError(Exception):
    """A retryable model failure before any output a retry could not continue.

    Temporal runs the call again.
    """


class _PublishCompletionDeltas(RestartableCompletionDeltaPublisher, ModelCallRetryReporter):
    def __init__(
        self,
        target: WorkflowCompletionEventTarget | None,
        shown: Sequence[WorkflowStartedHistoryTask] = (),
        *,
        live: bool,
        prior_attempts: int = 0,
    ) -> None:
        self._live = live
        self._offered_live = False
        self._reserved = target.completion_events if target is not None else None
        # The entries an earlier attempt showed; this attempt hands them back.
        self._carried = list(shown) if self._reserved is not None else []
        self._completion_events = (
            with_shown_entries(self._reserved, self._carried)
            if self._reserved is not None
            else None
        )
        self._publisher = (
            WorkflowSessionEventPublisher.for_completion_target(target)
            if target is not None
            else None
        )
        if self._publisher is not None:
            # Clients saw them, so this attempt completes them, or closes them when it is cancelled.
            self._publisher.adopt_started_history_tasks(self._carried)
            self._publisher.batch_live_updates(timeout_seconds=_LIVE_UPDATE_TIMEOUT_SECONDS)
        self._sequence = (prior_attempts + _activity_attempt() - 1) * _LIVE_BATCHES_PER_ATTEMPT
        self._live_updates_stopped = False
        self._showing_retry = False

    @property
    def completion_events(self) -> CompletionEventState | None:
        return self._completion_events

    @property
    def started_history_tasks(self) -> list[WorkflowStartedHistoryTask]:
        return self._publisher.started_history_tasks() if self._publisher is not None else []

    def showed_text_output(self) -> bool:
        """Whether this attempt showed clients output that a retry could not continue.

        That is every entry but a tool call's: a tool call entry shows only the call's name,
        and a retry completes it when it makes that call and closes it when it does not. An
        entry an earlier attempt showed does not count: a retry carries it as this one does.
        """
        carried = {task.entry.id for task in self._carried}
        return any(
            not isinstance(task.entry, harness_session.ToolCallHistoryEntry)
            and task.entry.id not in carried
            for task in self.started_history_tasks
        )

    def offered_live(self) -> bool:
        """Whether this attempt gave clients any live update: they may hold it."""
        return self._offered_live

    def restart(self) -> None:
        failed = self._completion_events
        if self._reserved is None or failed is None:
            return
        # Only entries whose task started reached clients.
        self._completion_events = restart_completion_events(
            self._reserved, failed, {task.entry.id for task in self.started_history_tasks}
        )

    async def publish(self, delta: ModelCompletionDelta) -> None:
        completion_events = self._completion_events
        if completion_events is None:
            return
        batch = build_completion_delta_batch(
            completion_events,
            delta=delta,
            emitted_at=time.time_ns() // 1_000_000,
            sequence=self._sequence,
        )
        self._sequence += 1
        if batch is None:
            return
        publisher = self._publisher
        # A retry after shown entries is not shown live (see `restart_completion_events`).
        if (
            publisher is None
            or not self._live
            or self._live_updates_stopped
            or completion_events.abandoned_entries
        ):
            return
        # Before the send: whatever happens to it, sent, failed, queued or in flight, clients may
        # hold it.
        self._offered_live = True
        try:
            # The publisher bounds each send by the live update timeout.
            await publisher.publish(batch)
        except Exception as error:  # noqa: BLE001 - live updates are observational.
            # Later patches would build on a baseline the consumer may not have. The Workflow
            # publishes the final entry state after the call, so stopping loses only live output.
            self._live_updates_stopped = True
            logger.warning(
                "Harness Workflow live update publication failed; live updates stop for this call",
                error_type=type(error).__name__,
                exc_info=error,
            )

    async def report_retry(self, retry: ModelCallRetry | None) -> None:
        """Show the retry the call waits for, or clear it, with the call's live updates.

        A retry state goes out like streamed output, in the order of the live output: the
        publisher first flushes earlier unsent output, then sends the state, each send bounded
        by the live update timeout. A slow events endpoint can therefore start the retry up to
        one live update timeout per unsent change after `retryAt`. A failed send
        stops the live updates, and no retry state goes out once they stopped. A retry already
        shown then stays in clients until the Turn ends; `end_retry` clears it when the attempt
        is cancelled.
        """
        publisher = self._publisher
        # An attempt not shown live shows no retry either: clients may hold an earlier one's.
        if publisher is None or not self._live or not publisher.live_updates_running:
            return
        batch = self._retry_batch(retry)
        if batch is None:
            return
        if retry is not None:
            # Set before the send: a send that fails or is cancelled may still reach clients.
            self._showing_retry = True
        try:
            # The publisher bounds each send by the live update timeout.
            await publisher.publish(batch)
        except Exception as error:
            # The publisher stopped the live updates.
            logger.warning(
                "model_call_retry_send_failed",
                clearing=retry is None,
                error_type=type(error).__name__,
                exc_info=error,
            )
            return
        if retry is None:
            self._showing_retry = False

    async def end_retry(self) -> None:
        """Clear the retry this attempt showed, when the attempt is cancelled.

        A cancelled call reports nothing more, and the attempt Temporal may run next is not
        shown live: without this, clients would keep the retry until the Turn ends. The clear goes
        out on its own, after the live updates end, bounded by the live update timeout. A
        failed clear is logged, so the attempt still ends cancelled.
        """
        publisher = self._publisher
        if not self._showing_retry or publisher is None:
            return
        batch = self._retry_batch(None)
        if batch is None:
            return
        try:
            await self.aclose(send_unsent=False)
            async with asyncio.timeout(_LIVE_UPDATE_TIMEOUT_SECONDS):
                await publisher.publish(batch)
        except Exception as error:
            logger.warning(
                "model_call_retry_send_failed",
                clearing=True,
                error_type=type(error).__name__,
                exc_info=error,
            )

    def _retry_batch(self, retry: ModelCallRetry | None) -> SessionEventBatch | None:
        completion_events = self._completion_events
        if completion_events is None:
            return None
        batch = build_model_retry_batch(
            action_id=completion_events.action_id,
            turn_id=completion_events.turn_id,
            retry=retry,
            emitted_at=time.time_ns() // 1_000_000,
            sequence=self._sequence,
        )
        self._sequence += 1
        return batch

    async def aclose(self, *, send_unsent: bool) -> None:
        if self._publisher is not None:
            await self._publisher.close_live_updates(send_unsent=send_unsent)

    async def complete_entries_left_open(self) -> None:
        """After a cancelled call: stop live updates, then complete the entries clients saw."""
        publisher = self._publisher
        if publisher is None:
            return
        await publisher.close_live_updates(send_unsent=False)
        if not activity_payloads_sealed():
            # The Agents API completes a plain Session's entries from the patches it relayed.
            return
        await complete_entries_of_stopped_call(publisher, publisher.started_history_tasks())


async def complete_entries_of_stopped_call(
    publisher: WorkflowSessionEventPublisher, tasks: Sequence[WorkflowStartedHistoryTask]
) -> None:
    """Complete the entries a stopped model call started, within the live-update cap.

    Best effort: nothing reads a stopped call's error, so a failure only logs a warning.
    """

    try:
        async with asyncio.timeout(_LIVE_UPDATE_TIMEOUT_SECONDS):
            await publisher.complete_started_entries(tasks)
    except Exception as error:  # noqa: BLE001 - the cancellation must still propagate.
        logger.warning(
            "Harness Workflow could not complete the entries of a stopped model call",
            error_type=type(error).__name__,
            exc_info=error,
        )


class _StreamProgress(ModelAttemptProgress):
    """How the provider calls of one activity attempt progress.

    When the stream last yielded tells a working call from a stalled one. The call count
    tells whether the attempt retried inside the call, and the usage covers every call.
    """

    def __init__(
        self,
        started: ModelAttemptStarted,
        idle_seconds: float,
        *,
        completion_history_mode: CompletionHistoryMode = CompletionHistoryMode.OFF,
    ) -> None:
        super().__init__(started, completion_history_mode=completion_history_mode)
        self._idle_seconds = idle_seconds
        self._last_output_at: float | None = None

    @property
    def is_recent(self) -> bool:
        # Before the first output the model may think without streaming; the first-output
        # timeout and the call deadline bound that wait.
        if self._last_output_at is None:
            return True
        silence = asyncio.get_running_loop().time() - self._last_output_at
        return silence < self._idle_seconds + _STALL_EXIT_GRACE_SECONDS

    def record_call(self) -> None:
        # A call retried from the start waits for its first output, as the first call does.
        self._last_output_at = None
        super().record_call()

    def record_item(self, item: CompletionStreamItem) -> None:
        # A new model call waits for its first output under the stream guard's first-output
        # limit.
        if isinstance(item, ModelCallProgress) and item.event == "call_started":
            self._last_output_at = None
        super().record_item(item)

    def record_output(self) -> None:
        self._last_output_at = asyncio.get_running_loop().time()
        super().record_output()


def _llm_rate_limit() -> workflows.RateLimit | None:
    rate_limit = workflows_config.worker.agent.llm_rate_limit
    if rate_limit is None:
        return None
    return rate_limit.model_copy(update={"key": rate_limit.key or _LLM_RATE_LIMIT_DEFAULT_KEY})


@sealable_activity(
    name=COMPLETION_ACTIVITY_NAME,
    retry_policy_max_attempts=_COMPLETION_MAX_ATTEMPTS + STALL_RETRIES,
    start_to_close_timeout=_COMPLETION_TIMEOUT,
    heartbeat_timeout=_HEARTBEAT_TIMEOUT,
    rate_limit=_llm_rate_limit(),
    # A stop waits for the call to complete the sealed entries clients saw, before the Session ends.
    sealed_cancellation_type=temporalio.workflow.ActivityCancellationType.WAIT_CANCELLATION_COMPLETED,
)
async def model_completion(
    activity_request: WorkflowCompletionActivityRequest,
) -> WorkflowCompletionActivityResult:
    """Execute the shared completion behavior inside one retryable activity."""

    # The activity runs outside the Workflow's task, so the Turn scope's log ids are rebound.
    with bound_log_ids(**_log_ids(activity_request)):
        return await _model_completion(activity_request)


def _log_ids(activity_request: WorkflowCompletionActivityRequest) -> dict[str, str | None]:
    request = activity_request.request
    return {
        "action_id": request.action_id,
        "turn_id": request.turn_id,
        "session_id": _session_id(activity_request),
    }


def _session_id(activity_request: WorkflowCompletionActivityRequest) -> str | None:
    target = activity_request.event_target
    context = activity_request.observation_context
    return (
        activity_request.session_id
        or (target.session_id if target is not None else None)
        or (context.attributes.get("session_id") if context is not None else None)
    )


async def _model_completion(
    activity_request: WorkflowCompletionActivityRequest,
) -> WorkflowCompletionActivityResult:
    prior_stalls = max(_prior_stalls(), activity_request.prior_stalls)
    prior_http_500s = _prior_http_500_streak()

    def effective_attempt() -> int:
        return activity_request.prior_attempts + _activity_attempt()

    prior_shown = _prior_shown_entries()
    # A silent attempt hands the call over silent: the text an earlier attempt showed is still
    # shown.
    live = _live_in_this_attempt() and not (
        activity_request.event_target is not None
        and bool(activity_request.event_target.completion_events.abandoned_entries)
    )
    session_id = _session_id(activity_request)
    history_mode = await completion_history_mode(session_id)
    history = activity_request.history
    store = completion_history_store() if history is not None else None
    request = activity_request.request
    history_records: list[str] | None = None
    if history is None:
        record_plan("full", mode=history_mode)
    else:
        history_records = [message.model_dump_json(by_alias=True) for message in history.messages]
        history_message_bytes = sum(len(record.encode()) for record in history_records)
        if history.base is not None:
            # First: without a store the mode is always `off`, and this names why.
            if store is None:
                record_fallback("no_store")
                _raise_history_unavailable(
                    "Completion history store is not installed",
                    live=live,
                    prior_shown=prior_shown,
                    prior_stalls=prior_stalls,
                    prior_attempts=effective_attempt() - 1,
                )
            if history_mode is not CompletionHistoryMode.ON:
                record_fallback("mode_changed")
                _raise_history_unavailable(
                    f"Completion history mode is {history_mode.value}",
                    live=live,
                    prior_shown=prior_shown,
                    prior_stalls=prior_stalls,
                    prior_attempts=effective_attempt() - 1,
                )
            read_started_at = asyncio.get_running_loop().time()
            read_recorded = False
            read_failure_reason: str | None = None
            try:
                async with _heartbeat_during_history_io(prior_stalls, lambda: prior_shown):
                    async with asyncio.timeout(_HISTORY_READ_TIMEOUT_SECONDS):
                        read_result = await store.read(history.base.ref, session_id=session_id)
                read_duration = asyncio.get_running_loop().time() - read_started_at
                read_recorded = True
                if not read_result.records:
                    record_read_duration(
                        read_duration, outcome="error", cache_outcome=read_result.cache_outcome
                    )
                    record_read_download_bytes(
                        read_result.download_bytes, cache_outcome=read_result.cache_outcome
                    )
                    read_failure_reason = "empty_records"
                    raise CompletionHistoryUnavailableError(
                        "Completion history read returned no records"
                    )
                record_read_duration(
                    read_duration, outcome="ok", cache_outcome=read_result.cache_outcome
                )
                record_read_download_bytes(
                    read_result.download_bytes, cache_outcome=read_result.cache_outcome
                )
                stored_messages: list[core_protocol.Message] = []
                stored_tools: list[CompletionToolDefinition] | None = None
                stored_message_bytes = 0
                for record in read_result.records:
                    parsed = STORED_COMPLETION_HISTORY_RECORD_ADAPTER.validate_json(record)
                    if isinstance(parsed, StoredToolCatalogRecord):
                        stored_tools = parsed.tools
                    else:
                        stored_messages.append(parsed)
                        stored_message_bytes += len(record.encode())
                if history.tool_catalog == "read" and not stored_tools:
                    read_failure_reason = "tool_catalog_missing"
                    raise CompletionHistoryUnavailableError(
                        "Completion history read has no stored tool catalog"
                    )
                rendered_messages = render_completion_messages(
                    [*stored_messages, *history.messages], history.connectors
                )
                record_plan("delta", mode=history_mode)
                record_input_message_bytes(history_message_bytes, kind="delta", mode=history_mode)
                record_input_message_bytes(
                    stored_message_bytes + history_message_bytes, kind="full", mode=history_mode
                )
            except Exception as error:
                if temporalio.exceptions.is_cancelled_exception(error):
                    raise
                if not read_recorded:
                    record_read_duration(
                        asyncio.get_running_loop().time() - read_started_at, outcome="error"
                    )
                record_fallback("read_error")
                error_type = type(error).__name__
                logger.warning(
                    "Completion history read failed; falling back to full message list",
                    error_type=error_type,
                    **({"reason": read_failure_reason} if read_failure_reason is not None else {}),
                )
                # Never include raw exception text: ValidationError embeds stored message JSON.
                _raise_history_unavailable(
                    f"Completion history read failed ({error_type})",
                    live=live,
                    prior_shown=prior_shown,
                    prior_stalls=prior_stalls,
                    prior_attempts=effective_attempt() - 1,
                )
        else:
            stored_tools = None
            rendered_messages = render_completion_messages(history.messages, history.connectors)
            record_plan("full", mode=history_mode)
            record_input_message_bytes(history_message_bytes, kind="full", mode=history_mode)
        request = request.model_copy(
            update={
                "messages": rendered_messages,
                **(
                    {"tools": stored_tools}
                    if history.tool_catalog == "read" and stored_tools is not None
                    else {}
                ),
            }
        )
    started = model_attempt_started(
        request,
        model=activity_request.provider.model,
        provider=completion_config_type(activity_request.provider),
        context=activity_request.observation_context,
    )
    idle_seconds = (
        activity_request.stream_idle_timeout_seconds
        if activity_request.stream_idle_timeout_seconds is not None
        else _STREAM_IDLE_SECONDS
    )
    progress = _StreamProgress(started, idle_seconds, completion_history_mode=history_mode)

    def hands_over() -> bool:
        # Only an attempt that gave clients nothing live: what they hold, recorded or not, would
        # be shown again.
        return live and (delta_publisher is None or not delta_publisher.offered_live())

    delta_publisher: _PublishCompletionDeltas | None = None
    append_task: asyncio.Task[CompletionHistoryRef] | None = None
    completed_result: WorkflowCompletionActivityResult | None = None

    def shown_entries() -> list[WorkflowStartedHistoryTask]:
        if delta_publisher is None:
            return prior_shown
        return delta_publisher.started_history_tasks or prior_shown

    heartbeat_task = (
        asyncio.create_task(_heartbeat_while_progressing(progress, prior_stalls, shown_entries))
        if temporalio.activity.in_activity()
        else None
    )
    # The sinks installed when the attempt starts receive all of its events.
    sink = fan_out(*_activity_sinks)
    # The attempt starts before provider construction so setup failures count.
    # Model operations start below, after a concrete provider exists.
    _emit(sink, started)
    try:
        # Created first, so an attempt that fails in any later step still hands back the entries
        # an earlier attempt showed.
        delta_publisher = _PublishCompletionDeltas(
            activity_request.event_target,
            prior_shown,
            live=live,
            prior_attempts=activity_request.prior_attempts,
        )
        credentials = completion_credentials(
            activity_request.provider, activity_request.http_headers
        )
        provider = ProgressWatchedProvider(
            build_completion_provider(
                activity_request.provider,
                http_headers=credentials.http_headers or None,
                authorization=credentials.authorization,
                catalogue=(
                    activity_request.catalogue.entry()
                    if activity_request.catalogue is not None
                    else None
                ),
                http_transport_pool=_MODEL_HTTP_POOLS.get(asyncio.get_running_loop()),
            ),
            progress,
            close_timeout_seconds=_STREAM_CLOSE_TIMEOUT_SECONDS,
            # A close failure after a completed call must not fail the activity and trigger
            # Temporal retries; log it and keep the completed reply, matching the local host.
            close_errors="log",
        )
        stall_retry_left = should_retry_stall(prior_stalls)
        publisher = delta_publisher

        def stall_ends_call() -> bool:
            return not stall_retry_left or publisher.showed_text_output() or progress.calls > 1

        # A call past its deadline returns a failed outcome: a retry would likely run as long.
        # So does a stall with no retry left, or one after live text was shown (also in a
        # later model call of a provider that makes several): a retry could not continue that
        # output. A tool call entry shown live does not stop a retry: the next attempt gets it
        # through the heartbeat, and completes or closes it. A stream that breaks or ends
        # without its finished item mid-answer, and a compaction reply with no part, are
        # retried in the call; the checks below decide whether a failure the call returns
        # runs the call again, and not after live text was shown or a retry in the call. Any
        # other exception the provider raises unclassified reruns the activity on the same
        # conditions.
        append_records = list(history_records or ())
        if (
            history is not None
            and history.tool_catalog == "store"
            and history_mode is CompletionHistoryMode.ON
            and request.tools
        ):
            append_records.append(
                StoredToolCatalogRecord(tools=request.tools).model_dump_json(by_alias=True)
            )
        if (
            history is not None
            and append_records
            and store is not None
            and history_mode is not CompletionHistoryMode.OFF
            and history.append
        ):
            append_task = asyncio.create_task(
                store.append(
                    base=history.base.ref if history.base is not None else None,
                    records=append_records,
                    sequence_key=history.sequence_key,
                    session_id=session_id,
                )
            )
        outcome = await execute_observed_completion(
            request,
            provider,
            delta_publisher,
            sink=sink,
            provider_name=completion_config_type(activity_request.provider),
            model=activity_request.provider.model,
            # An activity attempt makes at most 1 + `stream_retries` provider calls, so every
            # call of the action gets its own number across activity attempts.
            next_attempt=itertools.count(
                (effective_attempt() - 1) * (activity_request.completion_policy.stream_retries + 1)
                + 1
            ).__next__,
            on_finished=progress.record_finished,
            first_output_timeout_seconds=activity_request.first_output_timeout_seconds,
            idle_timeout_seconds=idle_seconds,
            call_deadline_seconds=_COMPLETION_DEADLINE_SECONDS,
            showed_live_output=stall_ends_call,
            genai_parent=activity_request.genai_parent,
            # Temporal retries the activity itself: the sleep limits are the local Host's, and the
            # wire carries neither (see `_HOST_ONLY_POLICY_FIELDS`), so a worker never gives
            # retries back for a sleep, whatever its Host configured.
            policy=activity_request.completion_policy.model_copy(
                update={"max_time_with_sleep_seconds": 0.0}
            ),
            retry_reporter=delta_publisher,
            # Authorization must use the explicit Session id, never optional telemetry.
            session_id=activity_request.session_id
            or (
                activity_request.event_target.session_id
                if activity_request.event_target is not None
                else None
            ),
        )
        # A temporary failure that Temporal would retry by running the call again, while its
        # attempts last.
        temporary_failure = (
            outcome.failure
            if isinstance(outcome, CompletionExecutionFailed)
            and outcome.failure.retryable
            # A timeout is the call deadline's or a stall's, each already bounded above.
            and outcome.failure.kind != "timeout"
            # `details` is free-form JSON; the Mistral provider puts the gateway's reason there.
            and not (
                isinstance(outcome.failure.details, dict)
                and outcome.failure.details.get("reason") == CALLER_RATE_LIMITED_REASON
            )
            # The provider's stream-open retries ran out on a rate limit, each after its
            # Retry-After: running the call again would multiply those waits. Any other failure
            # (a connection error, a 5xx, also with a Retry-After) runs again, after the
            # activity's backoff.
            and not (
                outcome.failure.status_code == 429
                and isinstance(outcome.failure.details, dict)
                and "retry_after_seconds" in outcome.failure.details
            )
            # They spent the agent's total wait: running the call again would wait it again.
            and not (
                isinstance(outcome.failure.details, dict)
                and outcome.failure.details.get(RETRY_STOPPED_BY) == RetryStopReason.MAX_TOTAL_WAIT
            )
            and not delta_publisher.showed_text_output()
            # An attempt that retried in the call has spent the retries of its execution.
            and progress.calls == 1
            and temporalio.activity.in_activity()
            else None
        )
        http_500s: Http500Streak | None = None
        # Counted before the budget applies, so the last allowed attempt names the run too.
        if temporary_failure is not None:
            http_500s = http_500_streak(temporary_failure, prior_http_500s, _activity_attempt())
            stopped = http_500_streak_failure(
                temporary_failure, http_500s, _COMPLETION_MAX_HTTP_500_ATTEMPTS
            )
            if stopped is not None:
                # Another attempt would most likely fail the same way, after as long.
                logger.warning(
                    "Model provider failed the call with HTTP 500 on attempts in a row; not"
                    " running it again",
                    model=activity_request.provider.model,
                    attempts=http_500s.attempts if http_500s is not None else None,
                    messages=len(request.messages),
                    tools=len(request.tools or []),
                )
                outcome = CompletionExecutionFailed(failure=stopped)
                temporary_failure = None
        retried_failure = (
            temporary_failure
            if temporary_failure is not None
            and effective_attempt() - prior_stalls < _COMPLETION_MAX_ATTEMPTS
            else None
        )
        if retried_failure is None:
            if isinstance(outcome, CompletionExecutionFailed):
                # When Temporal ran the call again, its last failure says so, as a retry in the
                # call does. A first attempt's message stays as it is.
                outcome = CompletionExecutionFailed(
                    failure=failure_after_retries(outcome.failure, effective_attempt())
                )
            # The result lists the started history tasks, so the unsent live text goes out first.
            await delta_publisher.aclose(send_unsent=True)
        finished = progress.finished(outcome)
        _emit(sink, finished)
        if retried_failure is not None:
            # The next attempt reads the entries shown, and the HTTP 500s in a row, from the
            # last heartbeat.
            _heartbeat(prior_stalls, shown_entries(), hands_over=hands_over(), http_500s=http_500s)
            raise _TemporaryCompletionError(retried_failure.message)
        if (refused := refused_image_limit(request.purpose, outcome)) is not None:
            record_refused_image_limit(activity_request.provider, refused)
        completed_result = WorkflowCompletionActivityResult(
            outcome=outcome,
            completion_events=delta_publisher.completion_events,
            started_history_tasks=delta_publisher.started_history_tasks,
            completion_history_mode=history_mode,
            duration_seconds=finished.duration_seconds,
        )
    except asyncio.CancelledError:
        if delta_publisher is not None:
            # The attempt Temporal may run next is not shown live, so clear what this one showed.
            await delta_publisher.end_retry()
        _emit(sink, progress.cancelled())
        if delta_publisher is not None and _cancelled_by_the_workflow():
            await delta_publisher.complete_entries_left_open()
        raise
    except _TemporaryCompletionError:
        # Its attempt was already reported as a failed completion.
        raise
    except Exception as error:
        raised = progress.raised()
        _emit(sink, raised)
        if isinstance(error, StreamStalledError):
            # The next attempt reads the count, and the entries shown, from the last
            # heartbeat's details.
            _heartbeat(prior_stalls + 1, shown_entries(), hands_over=hands_over())
            raise
        budget_spent = (
            temporalio.activity.in_activity()
            and effective_attempt() - prior_stalls >= _COMPLETION_MAX_ATTEMPTS
        )
        if delta_publisher is not None and (
            delta_publisher.showed_text_output()
            or progress.calls > 1
            # The last attempt returns the tool call entries shown, for the Workflow to close.
            or (budget_spent and delta_publisher.started_history_tasks)
        ):
            # A retry could not continue the entries already shown, as for a stall. An
            # attempt that retried in the call has spent the retries of its execution.
            await delta_publisher.aclose(send_unsent=True)
            return WorkflowCompletionActivityResult(
                outcome=CompletionExecutionFailed(
                    failure=unclassified_completion_failure(str(error))
                ),
                completion_events=delta_publisher.completion_events,
                started_history_tasks=delta_publisher.started_history_tasks,
                completion_history_mode=history_mode,
                duration_seconds=raised.duration_seconds,
            )
        if budget_spent:
            # The retry budget is spent; only a stall gets an attempt past it.
            raise ApplicationError(
                str(error), type=type(error).__name__, non_retryable=True
            ) from error
        _heartbeat(prior_stalls, shown_entries(), hands_over=hands_over())
        raise
    finally:
        # First: a periodic heartbeat sent later would replace the details handed to the next
        # attempt.
        if heartbeat_task is not None:
            heartbeat_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await heartbeat_task
        if completed_result is None and append_task is not None:
            if not append_task.done():
                append_task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await append_task
        if delta_publisher is not None:
            await delta_publisher.aclose(send_unsent=False)

    if completed_result is None:
        raise RuntimeError("Completion activity exited without a result")
    history_ref: CompletionHistoryRef | None = None
    if append_task is not None:
        wait_started_at: float | None = None
        wait_timeout: asyncio.Timeout | None = None
        try:
            if append_task.done():
                history_ref = append_task.result()
                record_append_wait(0.0, outcome="ok")
            else:
                wait_started_at = asyncio.get_running_loop().time()
                async with _heartbeat_during_history_io(prior_stalls, shown_entries):
                    async with asyncio.timeout(
                        _HISTORY_APPEND_WAIT_TIMEOUT_SECONDS
                    ) as wait_timeout:
                        history_ref = await append_task
                record_append_wait(
                    asyncio.get_running_loop().time() - wait_started_at, outcome="ok"
                )
        except asyncio.CancelledError:
            if delta_publisher is not None and _cancelled_by_the_workflow():
                await delta_publisher.complete_entries_left_open()
            raise
        except Exception as error:
            if temporalio.exceptions.is_cancelled_exception(error):
                if delta_publisher is not None and _cancelled_by_the_workflow():
                    await delta_publisher.complete_entries_left_open()
                raise
            wait_seconds = (
                0.0
                if wait_started_at is None
                else asyncio.get_running_loop().time() - wait_started_at
            )
            if (
                isinstance(error, TimeoutError)
                and wait_timeout is not None
                and wait_timeout.expired()
            ):
                record_append_wait(wait_seconds, outcome="timeout")
                record_fallback("append_error")
            else:
                record_append_wait(wait_seconds, outcome="error")
                record_fallback(
                    "too_big"
                    if isinstance(error, CompletionHistoryPayloadTooLargeError)
                    else "append_error"
                )
            logger.warning(
                "Completion history append failed; keeping previous head",
                error_type=type(error).__name__,
            )
            history_ref = None
        finally:
            if not append_task.done():
                append_task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await append_task
    if history_ref is None:
        return completed_result
    return completed_result.model_copy(update={"history_ref": history_ref})


async def _heartbeat_while_progressing(
    progress: _StreamProgress,
    stalls: int,
    shown: Callable[[], list[WorkflowStartedHistoryTask]],
) -> None:
    # A heartbeat on a timer alone would keep a stuck call alive until StartToClose.
    while True:
        if progress.is_recent:
            _heartbeat(stalls, shown())
        await asyncio.sleep(_HEARTBEAT_INTERVAL_SECONDS)


@contextlib.asynccontextmanager
async def _heartbeat_during_history_io(
    stalls: int,
    shown: Callable[[], list[WorkflowStartedHistoryTask]],
) -> AsyncIterator[None]:
    """Heartbeat on a timer while bounded completion history store I/O runs."""

    if not temporalio.activity.in_activity():
        yield
        return

    async def beat() -> None:
        while True:
            _heartbeat(stalls, shown())
            await asyncio.sleep(_HEARTBEAT_INTERVAL_SECONDS)

    beating = asyncio.create_task(beat())
    try:
        yield
    finally:
        beating.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await beating


def _heartbeat(
    stalls: int,
    shown: Sequence[WorkflowStartedHistoryTask] = (),
    *,
    hands_over: bool = False,
    http_500s: Http500Streak | None = None,
) -> None:
    """Record the stalls so far and the entries clients saw, for the next attempt.

    `hands_over` marks a live attempt that ends for Temporal to run the call again having given
    clients no live update. So the next attempt may show the call live, unless it carries
    entries an earlier attempt showed, which keep it silent. A silent attempt never sets it:
    what an earlier attempt showed may still be on screen.

    `http_500s`, the attempts in a row the provider failed with HTTP 500, goes only in the last
    heartbeat of an attempt that ends for Temporal to run the call again: the next attempt
    continues the run only when the attempt just before it set it (`http_500_streak`).
    """
    if not temporalio.activity.in_activity():
        return
    if not shown and not hands_over and http_500s is None:
        workflows.activity_heartbeat(stalls)
        return
    shown_details: JsonValue = _SHOWN_ENTRIES.dump_python(list(shown), mode="json")
    if activity_payloads_sealed():
        # Model output, which Temporal keeps; compressed, as it holds all the text streamed so far.
        shown_details = seal_compact_for_codec(shown_details).model_dump()
    if http_500s is not None:
        workflows.activity_heartbeat(
            stalls,
            shown_details,
            _activity_attempt() if hands_over else None,
            http_500s.model_dump(mode="json"),
        )
        return
    if hands_over:
        # The attempt, so only the next one reads it: details stay until an attempt heartbeats.
        workflows.activity_heartbeat(stalls, shown_details, _activity_attempt())
        return
    workflows.activity_heartbeat(stalls, shown_details)


def _prior_stalls() -> int:
    """Return how many earlier attempts of this call ended with a stall."""
    if not temporalio.activity.in_activity():
        return 0
    details = temporalio.activity.info().heartbeat_details
    if not details or not isinstance(details[0], int):
        return 0
    return details[0]


def _prior_http_500_streak() -> Http500Streak | None:
    """The HTTP 500s in a row before this attempt, from its last heartbeat (`_heartbeat`)."""
    if not temporalio.activity.in_activity():
        return None
    details = temporalio.activity.info().heartbeat_details
    if len(details) < 4 or details[3] is None:
        return None
    try:
        return Http500Streak.model_validate(details[3])
    except ValidationError as error:
        # Heartbeat details from another build: the run starts again.
        logger.warning(
            "Harness model call cannot read the HTTP 500s in a row of earlier attempts",
            error_type=type(error).__name__,
        )
        return None


def _live_in_this_attempt() -> bool:
    """Whether this attempt shows the call live: the first one does, and a later one only when
    the attempt just before it handed the call over (`_heartbeat`).

    Temporal also runs the call again after a worker shutdown, a crash, a heartbeat or
    start-to-close timeout; that attempt may have shown text, which a live retry would show
    again on top of it.
    """
    if not temporalio.activity.in_activity() or _activity_attempt() == 1:
        return True
    details = temporalio.activity.info().heartbeat_details
    return len(details) > 2 and details[2] == _activity_attempt() - 1


def _prior_shown_entries() -> list[WorkflowStartedHistoryTask]:
    """The entries an earlier attempt of this call showed, from its last heartbeat."""
    if not temporalio.activity.in_activity():
        return []
    details = temporalio.activity.info().heartbeat_details
    if len(details) < 2:
        return []
    shown = details[1]
    try:
        if activity_payloads_sealed():
            shown = open_compact_from_codec(EncryptedValue.model_validate(shown))
        return _SHOWN_ENTRIES.validate_python(shown)
    except ValidationError as error:
        # Heartbeat details from another build. The Workflow never learns of those entries, so
        # they stay open until the Session API server closes them when the turn ends.
        logger.warning(
            "Harness model call cannot read the entries an earlier attempt showed",
            error_type=type(error).__name__,
        )
        return []


def with_shown_entries(
    reserved: CompletionEventState, shown: Sequence[WorkflowStartedHistoryTask]
) -> CompletionEventState:
    """The state an attempt starts from: `reserved`, with the entries an earlier attempt showed.

    They become `abandoned_entries`, which the commit completes in place, at the index and date
    clients first saw, when the call makes them again, and closes empty otherwise, as after a
    retry inside the call.
    """
    if not shown:
        return reserved.model_copy(deep=True)
    return restart_completion_events(
        reserved,
        reserved.model_copy(update={"entries": [_completion_entry(task.entry) for task in shown]}),
        {task.entry.id for task in shown},
    )


def without_carried_text(completion: CompletionEventState) -> CompletionEventState:
    """`completion` without the text of its carried entries, for a model call to start from.

    The Workflow keeps that text and puts it back on the result (`with_carried_text`), so it
    does not count toward the model call's input limit.
    """
    return completion.model_copy(
        update={
            "abandoned_entries": [_without_text(entry) for entry in completion.abandoned_entries]
        }
    )


def with_carried_text(
    completion: CompletionEventState, kept: CompletionEventState
) -> CompletionEventState:
    """`completion`, a model call's result, with the carried entries the Workflow kept in `kept`.

    The call hands them back unchanged but for their text. An entry the call showed itself, then
    parked for a retry in the call, stays as it is.
    """
    kept_by_id = {entry.entry_id: entry for entry in kept.abandoned_entries}
    return completion.model_copy(
        update={
            "abandoned_entries": [
                kept_by_id.get(entry.entry_id, entry) for entry in completion.abandoned_entries
            ]
        }
    )


def _without_text(entry: CompletionHistoryEntry) -> CompletionHistoryEntry:
    match entry:
        case CompletionReasoningEntry():
            return entry.model_copy(update={"summary": [], "text": ""})
        case CompletionMessageEntry():
            return entry.model_copy(update={"text": ""})
        case CompletionToolCallEntry():
            return entry
        case _:
            assert_never(entry)


def _completion_entry(entry: harness_session.HistoryEntry) -> CompletionHistoryEntry:
    """The completion entry a model call shows as `entry`, with the text clients saw as of the
    last heartbeat.

    A discard closes a carried entry with it, as after a retry inside the call.
    """
    if isinstance(entry, harness_session.ToolCallHistoryEntry):
        return CompletionToolCallEntry(
            entry_id=entry.id,
            entry_index=entry.index,
            created_at=entry.created_at,
            call_id=entry.tool_call_id,
            name=entry.name,
            tool_kind=entry.tool_kind,
        )
    if isinstance(entry, harness_session.ReasoningHistoryEntry):
        return CompletionReasoningEntry(
            entry_id=entry.id,
            entry_index=entry.index,
            created_at=entry.created_at,
            summary=list(entry.summary),
            text=entry.text,
        )
    if isinstance(entry, harness_session.MessageHistoryEntry) and entry.role == "assistant":
        return CompletionMessageEntry(
            entry_id=entry.id,
            entry_index=entry.index,
            created_at=entry.created_at,
            text="".join(
                block.text
                for block in entry.content
                if isinstance(block, harness_session.TextContentBlock)
            ),
        )
    raise RuntimeError(f"Harness cannot carry entry {entry.id!r}, which a model call never shows")


@dataclass(frozen=True, slots=True)
class HistoryUnavailableFallback:
    """State carried across a full-list resend after a mid-retry completion history read failure."""

    live: bool = True
    shown_entries: tuple[WorkflowStartedHistoryTask, ...] = ()
    prior_stalls: int = 0
    prior_attempts: int = 0


def _raise_history_unavailable(
    message: str,
    *,
    live: bool,
    prior_shown: Sequence[WorkflowStartedHistoryTask],
    prior_stalls: int = 0,
    prior_attempts: int = 0,
) -> NoReturn:
    if temporalio.activity.in_activity():
        if not live or prior_shown or prior_stalls > 0 or prior_attempts > 0:
            # Carry the prior attempt's live state, shown entries, and consumed retry counters
            # across the full-list fallback so the new activity stays silent, never orphans shown
            # entries nor moves or redates them, and preserves the stall and attempt budgets.
            details: dict[str, JsonValue] = {
                "live": live,
                "shown_entries": _SHOWN_ENTRIES.dump_python(list(prior_shown), mode="json"),
                "prior_stalls": prior_stalls,
                "prior_attempts": prior_attempts,
            }
            raise ApplicationError(
                message,
                details,
                type=CompletionHistoryUnavailableError.__name__,
                non_retryable=True,
            ) from None
        raise ApplicationError(
            message,
            type=CompletionHistoryUnavailableError.__name__,
            non_retryable=True,
        ) from None
    raise CompletionHistoryUnavailableError(message) from None


def decode_history_unavailable_fallback(
    error: BaseException,
) -> HistoryUnavailableFallback:
    """Read live, shown-entry, and retry-budget state attached by `_raise_history_unavailable`."""
    app_error = (
        error
        if isinstance(error, ApplicationError)
        else error.cause
        if isinstance(error, ActivityError) and isinstance(error.cause, ApplicationError)
        else None
    )
    if app_error is None or not app_error.details:
        return HistoryUnavailableFallback()
    payload = app_error.details[0]
    if not isinstance(payload, dict):
        return HistoryUnavailableFallback()
    live = payload.get("live") is not False
    raw_shown = payload.get("shown_entries")
    try:
        shown = tuple(_SHOWN_ENTRIES.validate_python(raw_shown)) if raw_shown is not None else ()
    except ValidationError as error:
        # Details from another build. Those entries stay open until the Session API server closes
        # them when the turn ends.
        logger.warning(
            "Harness model call cannot read the entries a failed attempt showed",
            error_type=type(error).__name__,
        )
        shown = ()
    raw_stalls = payload.get("prior_stalls")
    prior_stalls = (
        raw_stalls
        if isinstance(raw_stalls, int) and not isinstance(raw_stalls, bool) and raw_stalls > 0
        else 0
    )
    raw_attempts = payload.get("prior_attempts")
    prior_attempts = (
        raw_attempts
        if isinstance(raw_attempts, int) and not isinstance(raw_attempts, bool) and raw_attempts > 0
        else 0
    )
    return HistoryUnavailableFallback(
        live=live,
        shown_entries=shown,
        prior_stalls=prior_stalls,
        prior_attempts=prior_attempts,
    )


def _cancelled_by_the_workflow() -> bool:
    """Whether the Workflow cancelled this call, so no other attempt runs it.

    After a worker shutdown, a heartbeat timeout or a pause, Temporal runs the call again with the
    same entry ids.
    """
    if not temporalio.activity.in_activity():
        return True
    details = temporalio.activity.cancellation_details()
    return details is not None and details.cancel_requested


def is_first_activity_attempt() -> bool:
    return _activity_attempt() == 1


def _activity_attempt() -> int:
    if not temporalio.activity.in_activity():
        return 1
    return temporalio.activity.info().attempt


def add_workflow_activity_sink(sink: ObservabilitySink) -> Callable[[], None]:
    """Install a process-wide sink for the events of Workflow completion activities.

    Every installed sink receives each `model_attempt.*` and `model.*` event, in
    installation order, so a library can add its own sink without taking over the
    host's. Adding the same object again changes nothing. A sink must be stateless
    or process-wide: it must not capture per-session or per-tenant state. Install
    it once during worker startup. An activity does not replay, so no event is
    dropped here. An error a sink raises is logged as a warning once per process for
    each event type and error type (see `guarded_sink`).

    Returns a function that removes the sink, for a worker that stops or replaces
    its sink. Calling it again does nothing, even after the sink is added again. A
    sink added twice is installed once, so either returned function removes it.
    """

    global _activity_sinks
    if not any(installed is sink for installed in _activity_sinks):
        _activity_sinks = (*_activity_sinks, sink)
    removed = False

    def remove() -> None:
        # Once called, this function never removes a later installation of the sink.
        nonlocal removed
        global _activity_sinks
        if removed:
            return
        removed = True
        _activity_sinks = tuple(installed for installed in _activity_sinks if installed is not sink)

    return remove


# The pool of each event loop whose model calls share their connections, and how many
# `sharing_model_http` blocks that loop is in: only `sharing_model_http` changes them. Two
# workers of one process can share a loop, and a pool serves the loop that opened its
# connections only.
_MODEL_HTTP_POOLS: dict[asyncio.AbstractEventLoop, HttpTransportPool] = {}
_MODEL_HTTP_BLOCKS: dict[asyncio.AbstractEventLoop, int] = {}


@contextlib.asynccontextmanager
async def sharing_model_http(
    *,
    policy: HttpTransportPoolPolicy = DEFAULT_HTTP_TRANSPORT_POOL_POLICY,
) -> AsyncIterator[None]:
    """Let the model calls of the completion activities on this event loop share one
    `HttpTransportPool`, so a call reuses the connections of earlier ones, until the block
    ends; then close it.

    A worker enters it around its run: it runs its activities on its event loop. Blocks on
    one loop share one pool, which the last block to end closes. Outside a block, each model
    call opens a client and connections of its own.

    ``policy`` is the operator's pool policy: its limits, such as how many idle connections
    the pool keeps and for how long. A block that enters a loop whose pool has another
    policy raises ``ValueError``, since that loop's model calls cannot follow both.
    """

    loop = asyncio.get_running_loop()
    blocks = _MODEL_HTTP_BLOCKS.get(loop, 0)
    if not blocks:
        _MODEL_HTTP_POOLS[loop] = HttpTransportPool(policy=policy)
    elif _MODEL_HTTP_POOLS[loop].policy != policy:
        raise ValueError(
            "The model calls of this event loop already share an HTTP transport pool "
            "with another policy"
        )
    _MODEL_HTTP_BLOCKS[loop] = blocks + 1
    try:
        yield
    finally:
        _MODEL_HTTP_BLOCKS[loop] -= 1
        if not _MODEL_HTTP_BLOCKS[loop]:
            del _MODEL_HTTP_BLOCKS[loop]
            await _close_model_http(_MODEL_HTTP_POOLS.pop(loop))


async def _close_model_http(pool: HttpTransportPool) -> None:
    """Close `pool`, out of the table already: a cancelled worker stop does not stop the
    closing, which goes on in the background, and a failed close is only logged."""

    try:
        await asyncio.shield(pool.aclose())
    except Exception as error:
        logger.warning(
            "Failed to close the model calls' HTTP transport pool",
            error_type=type(error).__name__,
        )


def _emit(sink: ObservabilitySink | None, event: ObservabilityEvent) -> None:
    if sink is not None:
        sink.emit(event)


__all__ = [
    "COMPLETION_ACTIVITY_NAME",
    "COMPLETION_DEADLINE_SECONDS",
    "COMPLETION_INPUT_TOO_LARGE_REASON",
    "MAX_COMPLETION_INPUT_BYTES",
    "WorkflowCompletionActivityRequest",
    "WorkflowCompletionActivityResult",
    "add_workflow_activity_sink",
    "model_completion",
    "oversized_completion_input",
]
