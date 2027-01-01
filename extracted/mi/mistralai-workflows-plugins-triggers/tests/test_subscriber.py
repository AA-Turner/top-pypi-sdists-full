import asyncio
import json
import logging
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from typing import Any, NamedTuple
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
import temporalio.workflow
from _direct_import import DirectImportSubscriber
from _events import FIXTURES, message, slack_event, trigger, untriggered
from pydantic import BaseModel
from pydantic_core import to_json
from temporalio.api.enums.v1 import EventType
from temporalio.client import WorkflowFailureError
from temporalio.common import RetryPolicy
from temporalio.converter import DataConverter
from temporalio.exceptions import ApplicationError
from temporalio.testing import WorkflowEnvironment

import mistralai.workflows as workflows
from mistralai.workflows.core._registration.search_key_ingestion import SEARCH_KEYS_NOT_PERSISTED
from mistralai.workflows.core.temporal.context_handler_interceptor import ContextHandlerInterceptor
from mistralai.workflows.core.temporal.payload_codec import MistralWorkflowsPayloadCodec
from mistralai.workflows.core.temporal.payload_converter import MistralWorkflowsPayloadConverter
from mistralai.workflows.models import PayloadWithContext, WorkflowContext
from mistralai.workflows.plugins.triggers import Subscriber, TriggerEvent, github, slack
from mistralai.workflows.plugins.triggers.subscriber import EVENT_SIGNAL, MAX_QUEUED_EVENTS, MAX_SEEN_EVENT_IDS
from mistralai.workflows.testing import create_test_worker
from mistralai.workflows.worker_client.errors.sdkerror import SDKError
from mistralai.workflows.worker_client.sdk import PrivateWorkerClient

_TYPES: dict[str, type[TriggerEvent]] = {
    cls.__name__: cls for cls in (slack.MessagePosted, slack.ReactionAdded, github.PullRequestEvent)
}
_SEARCH_KEY_CLIENT = "mistralai.workflows.core._registration.search_key_ingestion.get_worker_client"

_DROPPED = "Dropped trigger event"
_RETURNED_WITH_EVENTS = "Workflow returned with"


class Script(BaseModel):
    waits: list[list[str]] = []
    timeout: float | None = None
    subscribe: dict[str, str] | None = None
    unsubscribe: list[str] | None = None
    continue_as_new: bool = False
    concurrent_waits: int = 0
    fail_once: bool = False


def _label(event: TriggerEvent) -> str:
    return f"{type(event).__name__}:{event.trigger.event_id if event.trigger else None}"


@workflows.workflow.define(name="test-subscriber")
class SubscriberHarness(Subscriber, events=list(_TYPES.values())):
    released = False

    @workflows.workflow.signal(name="release")
    def release(self) -> None:
        self.released = True

    @workflows.workflow.query(name="pending_count")
    def pending_count(self) -> int:
        return len(self.pending_events())

    @workflows.workflow.entrypoint
    async def run(self, script: Script) -> dict[str, Any]:
        if script.subscribe:
            await self.subscribe(script.subscribe)
        if script.unsubscribe:
            await self.unsubscribe(script.unsubscribe)
        if script.concurrent_waits:
            events = await asyncio.gather(*(self.next_event() for _ in range(script.concurrent_waits)))
            return {"received": [_label(event) for event in events], "pending": []}
        await workflows.workflow.wait_condition(lambda: self.released)
        received = []
        for names in script.waits:
            try:
                received.append(_label(await self.next_event(*(_TYPES[n] for n in names), timeout=script.timeout)))
            except asyncio.TimeoutError:
                received.append("timeout")
        info = temporalio.workflow.info()
        if script.fail_once and info.continued_run_id and info.attempt == 1:
            raise ApplicationError("retry me")
        if script.continue_as_new:
            workflows.workflow.continue_as_new(Script(fail_once=script.fail_once))
        return {
            "received": received,
            "pending": [_label(event) for event in self.pending_events()],
        }


@workflows.workflow.define(name="test-subscriber-early-peek")
class EarlyPeekSubscriber(Subscriber, events=[slack.Event, github.PullRequestEvent, TriggerEvent]):
    def __init__(self) -> None:
        # Reads the queue before the worker restores the carried state, as a handler of the first task can.
        self.pending_events()

    @workflows.workflow.entrypoint
    async def run(self, script: Script) -> str:
        try:
            return _label(await self.next_event(timeout=60))
        except asyncio.TimeoutError:
            return "timeout"


def _invalid_message(event_id: str) -> dict[str, Any]:
    return slack_event(event_id, {"type": "message", "text": "hi", "blocks": "not a list"})


def _reaction(event_id: str) -> dict[str, Any]:
    item = {"type": "message", "channel": "C1", "ts": "1.0"}
    return slack_event(event_id, {"type": "reaction_added", "reaction": "+1", "item": item})


def _pr_opened(event_id: str) -> dict[str, Any]:
    body = json.loads((FIXTURES / "github" / "pull_request_opened.json").read_text())
    return {
        "method": "POST",
        "headers": {"x-github-event": "pull_request"},
        "body": body,
        "trigger": trigger(event_id, "github"),
    }


def _input(script: Script) -> PayloadWithContext:
    context = WorkflowContext(namespace="test-ns", execution_id="placeholder", execution_token=None)
    return PayloadWithContext(payload=to_json(script.model_dump()), context=context)


@asynccontextmanager
async def _worker(env: WorkflowEnvironment) -> AsyncIterator[None]:
    async with create_test_worker(
        env,
        workflows=[SubscriberHarness, EarlyPeekSubscriber],
        activities=[],
        interceptors=[ContextHandlerInterceptor()],
    ):
        yield


async def _drive(
    env: WorkflowEnvironment,
    script: Script,
    workflow_id: str,
    *runs: list[Any],
    retry_policy: RetryPolicy | None = None,
) -> dict[str, Any]:
    """Run the harness, sending each run its events then releasing it, and return the last run's result."""
    handle = await env.client.start_workflow(
        "test-subscriber",
        _input(script),
        id=workflow_id,
        task_queue="test-task-queue",
        retry_policy=retry_policy,
    )
    latest = env.client.get_workflow_handle(workflow_id)
    run_id = handle.result_run_id
    for index, events in enumerate(runs):
        if index:
            run_id = await _next_run(latest, run_id)
        for event in events:
            await latest.signal(EVENT_SIGNAL, event)
        await latest.signal("release")
    result = await handle.result()
    return result.payload["result"]


async def _next_run(handle: Any, previous_run_id: str | None) -> str:
    while (run_id := (await handle.describe()).run_id) == previous_run_id:
        await asyncio.sleep(0.05)
    return run_id


async def _workflow_tasks_ended(handle: Any, count: int) -> None:
    ended = (EventType.EVENT_TYPE_WORKFLOW_TASK_COMPLETED, EventType.EVENT_TYPE_WORKFLOW_TASK_FAILED)
    while len([event async for event in handle.fetch_history_events() if event.event_type in ended]) < count:
        await asyncio.sleep(0.05)


def _markers(caplog: pytest.LogCaptureFixture) -> set[str]:
    return {marker for marker in (_DROPPED, _RETURNED_WITH_EVENTS) if marker in caplog.text}


@contextmanager
def _search_keys_rejected() -> Iterator[None]:
    response = AsyncMock()
    response.status_code = 422
    client = AsyncMock(spec=PrivateWorkerClient)
    client.__aenter__ = AsyncMock(return_value=client)
    client.upsert_execution_metadata_async.side_effect = SDKError("Unprocessable Entity", response)
    client.delete_execution_metadata_async.side_effect = SDKError("Unprocessable Entity", response)
    with patch(_SEARCH_KEY_CLIENT, return_value=client):
        yield


class QueueCase(NamedTuple):
    events: list[Any]
    waits: list[list[str]]
    received: list[str]
    pending: list[str]
    warning: str | None = None
    timeout: float | None = None


_QUEUE_CASES = [
    pytest.param(
        QueueCase(
            [message("m1"), _reaction("r1"), message("m2")],
            [["ReactionAdded"], ["MessagePosted"]],
            ["ReactionAdded:r1", "MessagePosted:m1"],
            ["MessagePosted:m2"],
            _RETURNED_WITH_EVENTS,
        ),
        id="oldest_match_first_others_stay_queued",
    ),
    pytest.param(
        QueueCase(
            [_reaction("r1"), message("m1")], [[]], ["ReactionAdded:r1"], ["MessagePosted:m1"], _RETURNED_WITH_EVENTS
        ),
        id="no_types_match_any_declared",
    ),
    pytest.param(
        QueueCase([_pr_opened("p1")], [["PullRequestEvent"]], ["PullRequestOpened:p1"], []),
        id="family_class_matches_its_events",
    ),
    pytest.param(
        QueueCase([{**message("m1"), "self": 1}], [[]], ["MessagePosted:m1"], []),
        id="self_key_is_delivered",
    ),
    *(
        pytest.param(QueueCase([dropped, message("m1")], [[]], ["MessagePosted:m1"], [], _DROPPED), id=case_id)
        for case_id, dropped in [
            ("invalid_body_is_dropped", _invalid_message("bad")),
            ("undeclared_type_is_dropped", slack_event("undeclared", {"type": "app_mention", "text": "hi"})),
            ("other_provider_is_dropped", message("other", provider="github")),
        ]
    ),
    pytest.param(
        QueueCase([message("m1"), message("huge", "x" * 1_100_000)], [[]], ["MessagePosted:m1"], [], _DROPPED, 60),
        id="event_larger_than_the_queue_is_dropped",
    ),
    pytest.param(
        QueueCase(["not an event", message("m1")], [[]], ["MessagePosted:m1"], [], _DROPPED),
        id="non_dict_payload_is_dropped",
    ),
    pytest.param(
        QueueCase(
            [message("m1"), message("m1", text="retry"), message("m2")],
            [[], []],
            ["MessagePosted:m1", "MessagePosted:m2"],
            [],
        ),
        id="duplicates_are_dropped",
    ),
    pytest.param(
        QueueCase([untriggered(), message("m1")], [[]], ["MessagePosted:m1"], [], _DROPPED),
        id="event_without_provider_is_dropped",
    ),
    pytest.param(
        QueueCase(
            [_reaction("r1")], [["MessagePosted"]], ["timeout"], ["ReactionAdded:r1"], _RETURNED_WITH_EVENTS, timeout=60
        ),
        id="timeout",
    ),
]


class TestSubscriber:
    @pytest.mark.parametrize("case", _QUEUE_CASES)
    async def test_queue(
        self,
        temporal_env_with_converter: WorkflowEnvironment,
        case: QueueCase,
        caplog: pytest.LogCaptureFixture,
        request: pytest.FixtureRequest,
    ) -> None:
        with caplog.at_level(logging.WARNING, logger="temporalio.workflow"):
            async with _worker(temporal_env_with_converter):
                result = await _drive(
                    temporal_env_with_converter,
                    Script(waits=case.waits, timeout=case.timeout),
                    f"test-subscriber-{request.node.callspec.id}",
                    case.events,
                )

        assert (result["received"], result["pending"]) == (case.received, case.pending)
        assert _markers(caplog) == ({case.warning} if case.warning else set())

    async def test_full_queue_drops_the_oldest(
        self, temporal_env_with_converter: WorkflowEnvironment, caplog: pytest.LogCaptureFixture
    ) -> None:
        events = [message(f"m{i}") for i in range(MAX_QUEUED_EVENTS + 1)]

        with caplog.at_level(logging.WARNING, logger="temporalio.workflow"):
            async with _worker(temporal_env_with_converter):
                result = await _drive(temporal_env_with_converter, Script(), "test-subscriber-full-queue", events)

        assert result["pending"] == [f"MessagePosted:m{i}" for i in range(1, MAX_QUEUED_EVENTS + 1)]
        assert "dropped the oldest: MessagePosted (event id m0)" in caplog.text

    async def test_concurrent_waits_each_get_one_event(self, temporal_env_with_converter: WorkflowEnvironment) -> None:
        env = temporal_env_with_converter
        async with _worker(env):
            handle = await env.client.start_workflow(
                "test-subscriber",
                _input(Script(concurrent_waits=2)),
                id="test-subscriber-concurrent-waits",
                task_queue="test-task-queue",
            )
            # Each event gets its own workflow task, so the first one wakes both blocked waits.
            await _workflow_tasks_ended(handle, 1)
            await handle.signal(EVENT_SIGNAL, message("m1"))
            await _workflow_tasks_ended(handle, 2)
            await handle.signal(EVENT_SIGNAL, message("m2"))
            result = await handle.result()

        assert result.payload["result"]["received"] == ["MessagePosted:m1", "MessagePosted:m2"]

    async def test_an_event_still_queued_is_not_queued_again(
        self, temporal_env_with_converter: WorkflowEnvironment
    ) -> None:
        # Enough consumed events in between for the queued reaction's id to leave the dedup window.
        consumed = [message(f"m{i}") for i in range(MAX_SEEN_EVENT_IDS + 1)]
        events = [_reaction("r1"), *consumed, _reaction("r1")]

        env = temporal_env_with_converter
        async with _worker(env):
            handle = await env.client.start_workflow(
                "test-subscriber",
                _input(Script(waits=[["MessagePosted"]] * len(consumed))),
                id="test-subscriber-queued-dedup",
                task_queue="test-task-queue",
            )
            await handle.signal("release")
            # In batches consumed before the next one, so the queue never reaches its 100-event cap.
            for start in range(0, len(events), 50):
                for event in events[start : start + 50]:
                    await handle.signal(EVENT_SIGNAL, event)
                while (await handle.query("pending_count")).payload > 1:
                    await asyncio.sleep(0.01)
            result = await handle.result()

        assert result.payload["result"]["pending"] == ["ReactionAdded:r1"]

    @pytest.mark.parametrize(
        ("event", "received"),
        [
            pytest.param(message("m1"), "MessagePosted:m1", id="kept_when_read_before_restore"),
            pytest.param(
                {key: value for key, value in _pr_opened("p1").items() if key != "trigger"},
                "TriggerEvent:None",
                id="without_provider_only_plain_types_match",
            ),
        ],
    )
    async def test_first_event(
        self,
        temporal_env_with_converter: WorkflowEnvironment,
        event: dict[str, Any],
        received: str,
        request: pytest.FixtureRequest,
    ) -> None:
        env = temporal_env_with_converter
        async with _worker(env):
            handle = await env.client.start_workflow(
                "test-subscriber-early-peek",
                _input(Script()),
                id=f"test-subscriber-{request.node.callspec.id}",
                task_queue="test-task-queue",
                start_signal=EVENT_SIGNAL,
                start_signal_args=[event],
            )
            result = await handle.result()

        assert result.payload["result"] == received


class TestSubscription:
    @pytest.mark.parametrize(
        "script",
        [
            pytest.param(Script(subscribe={"slack_thread": "C1.1.0"}), id="subscribe"),
            pytest.param(Script(unsubscribe=["slack_thread"]), id="unsubscribe"),
        ],
    )
    async def test_unsaved_keys_fail_the_execution(
        self, temporal_env_with_converter: WorkflowEnvironment, script: Script, request: pytest.FixtureRequest
    ) -> None:
        with _search_keys_rejected():
            async with _worker(temporal_env_with_converter):
                with pytest.raises(WorkflowFailureError) as exc_info:
                    await _drive(temporal_env_with_converter, script, f"test-subscriber-{request.node.callspec.id}", [])

        assert isinstance(exc_info.value.cause, ApplicationError)
        assert exc_info.value.cause.type == SEARCH_KEYS_NOT_PERSISTED


_CARRY_CASES = [
    pytest.param(
        Script(waits=[["MessagePosted"]], continue_as_new=True),
        [[message("m1"), message("m2")], [message("m1"), message("m2"), message("m3")]],
        ["MessagePosted:m2", "MessagePosted:m3"],
        id="queue_and_dedup_ids_are_carried",
    ),
    pytest.param(
        Script(waits=[["MessagePosted"]], continue_as_new=True, fail_once=True),
        [[message("m1"), message("m2")], [], []],
        ["MessagePosted:m2"],
        id="queue_is_carried_into_a_retry",
    ),
]


@pytest_asyncio.fixture(scope="class", loop_scope="session")
async def dev_server() -> AsyncIterator[WorkflowEnvironment]:
    # The dev server, not the time-skipping one, which resets the execution timeout on continue-as-new. The codec
    # is the workers' one: it must keep the carried state.
    data_converter = DataConverter(
        payload_converter_class=MistralWorkflowsPayloadConverter,
        payload_codec=MistralWorkflowsPayloadCodec(None, None),
    )
    async with await WorkflowEnvironment.start_local(data_converter=data_converter) as env:
        yield env


@pytest.mark.asyncio(loop_scope="session")
class TestContinueAsNew:
    @pytest.mark.parametrize(("script", "runs", "pending"), _CARRY_CASES)
    async def test_state_survives_continue_as_new(
        self,
        dev_server: WorkflowEnvironment,
        script: Script,
        runs: list[list[Any]],
        pending: list[str],
        caplog: pytest.LogCaptureFixture,
        request: pytest.FixtureRequest,
    ) -> None:
        with caplog.at_level(logging.WARNING, logger="temporalio.workflow"):
            async with _worker(dev_server):
                result = await _drive(
                    dev_server,
                    script,
                    f"test-subscriber-{request.node.callspec.id}",
                    *runs,
                    retry_policy=RetryPolicy(maximum_attempts=2),
                )

        assert result["pending"] == pending
        # Only the last run returns: continuing as new with queued events doesn't warn.
        assert caplog.text.count(_RETURNED_WITH_EVENTS) == 1


class TestDirectImport:
    async def test_a_workflow_subscribes_with_the_models_of_mistralai_webhook_events(
        self, temporal_env_with_converter: WorkflowEnvironment
    ) -> None:
        async with create_test_worker(
            temporal_env_with_converter,
            workflows=[DirectImportSubscriber],
            activities=[],
            interceptors=[ContextHandlerInterceptor()],
        ):
            handle = await temporal_env_with_converter.client.start_workflow(
                "test-subscriber-direct-import",
                _input(Script()),
                id="test-subscriber-direct-import",
                task_queue="test-task-queue",
            )
            await handle.signal(EVENT_SIGNAL, _pr_opened("p1"))
            result = await handle.result()

        assert result.payload["result"] == "mistralai.webhook_events.github.PullRequestOpened, True"


class TestDeclaration:
    @pytest.mark.parametrize(
        "events",
        [pytest.param(None, id="missing"), pytest.param([], id="empty"), pytest.param([str], id="not_an_event")],
    )
    def test_invalid_events_raise(self, events: Any) -> None:
        kwargs = {} if events is None else {"events": events}

        with pytest.raises(TypeError):
            type("Invalid", (Subscriber,), {}, **kwargs)

    async def test_undeclared_type_raises_in_a_subclass(self) -> None:
        class Child(SubscriberHarness):
            pass

        with pytest.raises(TypeError, match="doesn't declare"):
            await Child().next_event(slack.AppMentioned)
