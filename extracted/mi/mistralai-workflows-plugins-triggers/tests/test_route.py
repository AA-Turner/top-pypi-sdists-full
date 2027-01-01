import json
from collections import deque
from collections.abc import Mapping, Sequence
from types import SimpleNamespace
from typing import Any, NamedTuple
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import urlencode

import pytest
from _events import message, trigger, untriggered
from pydantic import BaseModel
from pydantic_core import to_json
from temporalio.client import WorkflowFailureError
from temporalio.exceptions import ActivityError, ApplicationError
from temporalio.testing import WorkflowEnvironment

import mistralai.workflows as workflows
from mistralai.workflows.core.auth import RunAs
from mistralai.workflows.core.temporal.context_handler_interceptor import ContextHandlerInterceptor
from mistralai.workflows.models import PayloadWithContext, WorkflowContext
from mistralai.workflows.plugins.triggers import TriggerEvent, route
from mistralai.workflows.plugins.triggers.routing import _deliver_trigger_event
from mistralai.workflows.plugins.triggers.subscriber import EVENT_SIGNAL
from mistralai.workflows.testing import create_test_worker

with workflows.workflow.unsafe.imports_passed_through():
    from mistralai.client.errors import MistralError, NoResponseError

_CLIENT = "mistralai.workflows.plugins.triggers.routing.get_mistral_client"
_TARGET = "test-route-target"

_NO_MATCH = "No running execution"
_REJECTED = "rejected the trigger event"
_ON_BEHALF_OF = "on-behalf-of workflow"
_FORBIDDEN = "Not allowed to signal"

Error = int | Exception


class RouteScript(BaseModel):
    event: dict[str, Any]
    search_keys: Any = {"slack_thread": "C1.1.0"}
    retry_for: float = 0


@workflows.workflow.define(name="test-route-router")
class Router:
    @workflows.workflow.entrypoint
    async def run(self, script: RouteScript) -> int:
        event = TriggerEvent.model_validate(script.event)
        return await route(_TARGET, script.search_keys, event, retry_for=script.retry_for)


def _json_message() -> dict[str, Any]:
    event = message("ev-1")
    return {**event, "raw_body": json.dumps(event["body"])}


def _form_interaction() -> dict[str, Any]:
    payload = {"type": "block_actions", "actions": [{"type": "button", "action_id": "approve"}]}
    form = urlencode({"payload": json.dumps(payload)})
    return {"method": "POST", "raw_body": form, "trigger": trigger("ev-1", "slack")}


def _raw_json_only() -> dict[str, Any]:
    return {"method": "POST", "raw_body": '{"id": 1}', "trigger": trigger("ev-1", "custom")}


def _raise(error: Error) -> None:
    if isinstance(error, Exception):
        raise error
    raise MistralError("API error", MagicMock(status_code=error))


class FakeApi:
    """The Workflows API as the router sees it.

    Each lookup serves the next of `lookups`, a list of pages of execution ids; the last one is reused once the
    others are consumed. Queued errors are raised once each, in order.
    """

    def __init__(
        self,
        lookups: list[list[list[str]]],
        signal_errors: Mapping[str, Sequence[Error]] | None = None,
        list_errors: Sequence[Error] = (),
        registration_pages: Sequence[bool] = (False,),
        registration_error: Exception | None = None,
    ) -> None:
        self.lookups = deque(lookups)
        self.pages: list[list[str]] = []
        self.signal_errors = {execution_id: deque(errors) for execution_id, errors in (signal_errors or {}).items()}
        self.list_errors = deque(list_errors)
        self.registration_pages = registration_pages
        self.registration_error = registration_error
        self.signals: dict[str, dict[str, Any]] = {}
        self.client = MagicMock()
        self.client.workflows.runs.list_runs_async = AsyncMock(side_effect=self._list)
        self.client.workflows.executions.signal_workflow_execution_async = AsyncMock(side_effect=self._signal)
        self.client.workflows.get_workflow_async = AsyncMock(
            return_value=SimpleNamespace(workflow=SimpleNamespace(id="wf-1"))
        )
        self.client.workflows.get_workflow_registrations_async = AsyncMock(side_effect=self._registrations)
        self.get_client = MagicMock(return_value=self.client)

    async def _list(self, *, next_page_token: Any, **_: Any) -> Any:
        if self.list_errors:
            _raise(self.list_errors.popleft())
        if isinstance(next_page_token, str):
            index = int(next_page_token)
        else:
            index = 0
            self.pages = self.lookups.popleft() if len(self.lookups) > 1 else self.lookups[0]
        token = str(index + 1) if index + 1 < len(self.pages) else None
        executions = [SimpleNamespace(execution_id=execution_id) for execution_id in self.pages[index]]
        return SimpleNamespace(result=SimpleNamespace(executions=executions, next_page_token=token))

    async def _signal(self, *, execution_id: str, name: str, input: dict[str, Any]) -> None:
        errors = self.signal_errors.get(execution_id)
        if errors:
            _raise(errors.popleft())
        assert name == EVENT_SIGNAL
        self.signals[execution_id] = input

    async def _registrations(self, *, workflow_id: str, cursor: Any) -> Any:
        if self.registration_error is not None:
            raise self.registration_error
        index = int(cursor) if isinstance(cursor, str) else 0
        next_cursor = str(index + 1) if index + 1 < len(self.registration_pages) else None
        registration = SimpleNamespace(definition=SimpleNamespace(on_behalf_of=self.registration_pages[index]))
        return SimpleNamespace(workflow_registrations=[registration], next_cursor=next_cursor)

    @property
    def list_calls(self) -> int:
        return self.client.workflows.runs.list_runs_async.await_count


async def _run(env: WorkflowEnvironment, api: FakeApi, script: RouteScript) -> int:
    context = WorkflowContext(namespace="test-ns", execution_id="placeholder", execution_token=None)
    with patch(_CLIENT, api.get_client):
        async with create_test_worker(
            env, workflows=[Router], activities=[_deliver_trigger_event], interceptors=[ContextHandlerInterceptor()]
        ):
            result = await env.client.execute_workflow(
                "test-route-router",
                PayloadWithContext(payload=to_json(script.model_dump()), context=context),
                id="test-route-router",
                task_queue="test-task-queue",
            )
    signalled: int = result.payload["result"]
    return signalled


def _warnings(caplog: pytest.LogCaptureFixture) -> set[str]:
    return {text for text in (_REJECTED, _ON_BEHALF_OF, _FORBIDDEN, _NO_MATCH) if text in caplog.text}


class PayloadCase(NamedTuple):
    event: dict[str, Any]
    keeps_raw_body: bool


class RetryCase(NamedTuple):
    lookups: list[list[list[str]]]
    retry_for: float
    signalled: int
    list_calls: int
    no_match_warning: bool
    signal_errors: Mapping[str, Sequence[Error]] | None = None


class RejectCase(NamedTuple):
    error: Error
    warning: str | None
    registration_pages: tuple[bool, ...] = (False,)
    registration_error: Exception | None = None


class TransientCase(NamedTuple):
    call: str
    error: Error


class InvalidCase(NamedTuple):
    event: dict[str, Any]
    search_keys: Any
    message: str


class TestRoute:
    @pytest.mark.parametrize(
        "case",
        [
            pytest.param(PayloadCase(_json_message(), keeps_raw_body=False), id="json_body_drops_raw_body"),
            pytest.param(PayloadCase(_form_interaction(), keeps_raw_body=True), id="form_body_keeps_raw_body"),
            pytest.param(PayloadCase(_raw_json_only(), keeps_raw_body=True), id="raw_body_without_body_is_kept"),
        ],
    )
    async def test_sends_the_event_as_subscribers_expect_it(
        self, temporal_env_with_converter: WorkflowEnvironment, case: PayloadCase
    ) -> None:
        api = FakeApi([[["a"]]])

        await _run(temporal_env_with_converter, api, RouteScript(event=case.event))

        payload = api.signals["a"]
        assert payload["trigger"] == case.event["trigger"]
        assert ("raw_body" in payload) is case.keeps_raw_body

    async def test_signals_every_execution_matching_all_keys(
        self, temporal_env_with_converter: WorkflowEnvironment
    ) -> None:
        api = FakeApi([[["a", "b"], ["c"]]])
        keys = {"k1": "x", "k2": "y", "k3": "z"}

        signalled = await _run(temporal_env_with_converter, api, RouteScript(event=message("ev-1"), search_keys=keys))

        assert signalled == 3
        assert sorted(api.signals) == ["a", "b", "c"]
        lookup = api.client.workflows.runs.list_runs_async.await_args_list[0].kwargs
        assert lookup["workflow_identifier"] == _TARGET
        assert lookup["status"] == "RUNNING"
        assert lookup["search_key"] == ["k1==:x", "k2==:y", "k3==:z"]
        api.get_client.assert_called_with(run_as=RunAs.DEPLOYMENT)

    @pytest.mark.parametrize(
        "case",
        [
            pytest.param(
                RetryCase(lookups=[[[]], [["a"]]], retry_for=5, signalled=1, list_calls=2, no_match_warning=False),
                id="match_within_the_window",
            ),
            pytest.param(
                RetryCase(lookups=[[[]]], retry_for=2.5, signalled=0, list_calls=4, no_match_warning=True),
                id="window_runs_out",
            ),
            pytest.param(
                RetryCase(
                    lookups=[[["a"]]],
                    retry_for=5,
                    signalled=0,
                    list_calls=1,
                    no_match_warning=False,
                    signal_errors={"a": [403]},
                ),
                id="rejected_matches_are_not_retried",
            ),
        ],
    )
    async def test_retries_while_nothing_matches(
        self, temporal_env_with_converter: WorkflowEnvironment, caplog: pytest.LogCaptureFixture, case: RetryCase
    ) -> None:
        api = FakeApi(case.lookups, signal_errors=case.signal_errors)

        signalled = await _run(
            temporal_env_with_converter, api, RouteScript(event=message("ev-1"), retry_for=case.retry_for)
        )

        assert signalled == case.signalled
        assert api.list_calls == case.list_calls
        assert (_NO_MATCH in caplog.text) is case.no_match_warning

    @pytest.mark.parametrize(
        "case",
        [
            pytest.param(RejectCase(error=404, warning=None), id="ended_execution_is_skipped"),
            pytest.param(RejectCase(error=422, warning=_REJECTED), id="invalid_event"),
            pytest.param(
                RejectCase(error=403, warning=_ON_BEHALF_OF, registration_pages=(False, True)),
                id="on_behalf_of_target",
            ),
            pytest.param(RejectCase(error=403, warning=_FORBIDDEN), id="other_forbidden"),
            pytest.param(
                RejectCase(
                    error=403, warning=_FORBIDDEN, registration_error=MistralError("x", MagicMock(status_code=500))
                ),
                id="on_behalf_of_check_rejected",
            ),
            pytest.param(
                RejectCase(error=403, warning=_FORBIDDEN, registration_error=NoResponseError()),
                id="on_behalf_of_check_unanswered",
            ),
        ],
    )
    async def test_skips_executions_that_reject_the_signal(
        self, temporal_env_with_converter: WorkflowEnvironment, caplog: pytest.LogCaptureFixture, case: RejectCase
    ) -> None:
        api = FakeApi(
            [[["a", "b", "c"]]],
            signal_errors={"a": [case.error], "b": [case.error]},
            registration_pages=case.registration_pages,
            registration_error=case.registration_error,
        )

        signalled = await _run(temporal_env_with_converter, api, RouteScript(event=message("ev-1"), retry_for=5))

        assert signalled == 1
        assert list(api.signals) == ["c"]
        assert _warnings(caplog) == ({case.warning} if case.warning else set())

    @pytest.mark.parametrize(
        "case",
        [
            pytest.param(TransientCase(call="list", error=408), id="list_timeout"),
            pytest.param(TransientCase(call="list", error=429), id="list_rate_limited"),
            pytest.param(TransientCase(call="list", error=503), id="list_unavailable"),
            pytest.param(TransientCase(call="signal", error=503), id="signal_unavailable"),
        ],
    )
    async def test_retries_transient_api_errors(
        self, temporal_env_with_converter: WorkflowEnvironment, case: TransientCase
    ) -> None:
        if case.call == "list":
            api = FakeApi([[["a"]]], list_errors=[case.error])
        else:
            api = FakeApi([[["a"]]], signal_errors={"a": [case.error]})

        signalled = await _run(temporal_env_with_converter, api, RouteScript(event=message("ev-1")))

        assert signalled == 1
        assert list(api.signals) == ["a"]

    async def test_unparsed_signal_response_counts_as_signalled(
        self, temporal_env_with_converter: WorkflowEnvironment, caplog: pytest.LogCaptureFixture
    ) -> None:
        api = FakeApi([[["a"]]], signal_errors={"a": [200]})

        signalled = await _run(temporal_env_with_converter, api, RouteScript(event=message("ev-1")))

        assert signalled == 1
        assert _warnings(caplog) == set()

    async def test_rejected_lookup_fails_the_router(self, temporal_env_with_converter: WorkflowEnvironment) -> None:
        api = FakeApi([[["a"]]], list_errors=[400])

        with pytest.raises(WorkflowFailureError) as exc_info:
            await _run(temporal_env_with_converter, api, RouteScript(event=message("ev-1")))

        assert isinstance(exc_info.value.cause, ActivityError)
        cause = exc_info.value.cause.cause
        assert isinstance(cause, ApplicationError)
        assert cause.non_retryable
        assert "failed with status 400" in str(cause)

    @pytest.mark.parametrize(
        "case",
        [
            pytest.param(InvalidCase(message("ev-1"), {}, "1 to 3 search keys"), id="no_keys"),
            pytest.param(
                InvalidCase(message("ev-1"), {f"k{i}": "v" for i in range(4)}, "1 to 3 search keys"),
                id="too_many_keys",
            ),
            pytest.param(InvalidCase(message("ev-1"), ["slack_thread"], "expects a mapping"), id="not_a_mapping"),
            pytest.param(InvalidCase(message("ev-1"), {"slack_thread": None}, "has no value"), id="none_value"),
            pytest.param(InvalidCase(message("ev-1"), {"slack:thread": "v"}, "must not contain ':'"), id="invalid_key"),
            pytest.param(InvalidCase(untriggered(), {"slack_thread": "v"}, "needs a trigger event"), id="no_trigger"),
        ],
    )
    async def test_invalid_input_fails_the_router(
        self, temporal_env_with_converter: WorkflowEnvironment, case: InvalidCase
    ) -> None:
        api = FakeApi([[["a"]]])

        with pytest.raises(WorkflowFailureError) as exc_info:
            await _run(temporal_env_with_converter, api, RouteScript(event=case.event, search_keys=case.search_keys))

        assert isinstance(exc_info.value.cause, ApplicationError)
        assert case.message in str(exc_info.value.cause)
        assert "add_search_keys" not in str(exc_info.value.cause)
        assert api.list_calls == 0
