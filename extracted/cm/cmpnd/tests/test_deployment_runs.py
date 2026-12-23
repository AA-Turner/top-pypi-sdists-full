"""The SDK submits once and follows durable run state without resubmission."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

import cmpnd
from cmpnd import configuration, deployment_runs

RUN_ID = "dr_RUNIDENTITY1"
DEPLOYMENT_ID = "d_ready"
STATUS_URL = f"/api/v1/deployments/runs/{RUN_ID}"
CANCEL_TIME = "2026-12-22T08:30:00.123456Z"


def _run(status: str, result: object = None, *, available: bool = False) -> dict:
    return {
        "deployment_run_id": RUN_ID,
        "deployment_id": DEPLOYMENT_ID,
        "status": status,
        "status_url": STATUS_URL,
        "result_url": STATUS_URL + "/result",
        "result_available": available,
        "result": result,
    }


@pytest.fixture(autouse=True)
def _no_global_configuration():
    """Runs use only their client's account, so no test configures the SDK globally."""
    configuration._config = None
    yield
    configuration._config = None


def _client() -> cmpnd.Client:
    return cmpnd.Client(api_key="test", endpoint="https://example.test")


def _transport(monkeypatch: pytest.MonkeyPatch, handler: Callable[[httpx.Request], httpx.Response]) -> None:
    original = httpx.Client
    monkeypatch.setattr(
        deployment_runs.httpx,
        "Client",
        lambda *args, **kwargs: original(*args, transport=httpx.MockTransport(handler), **kwargs),
    )


def _clock(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """A fake monotonic clock that sleeping advances."""
    now = [0.0]
    monkeypatch.setattr(deployment_runs, "_now", lambda: now[0])
    monkeypatch.setattr(deployment_runs, "_sleep", lambda delay: now.__setitem__(0, now[0] + delay))
    return now


def test_shared_post_statuses_use_one_parser_and_nullable_result():
    fixture = Path(__file__).resolve().parents[2] / "docs/contracts/deployment-run-responses.json"
    scenarios = json.loads(fixture.read_text())
    envelopes = {name: body for name, body in scenarios.items() if isinstance(body, dict) and "status_url" in body}
    assert {"open", "completed", "failed"} <= set(envelopes)
    for name, body in envelopes.items():
        parsed = deployment_runs._validate_run(body, submitted=True)
        assert parsed["deployment_run_id"] == RUN_ID
        assert parsed["status_url"] == STATUS_URL
        assert parsed["result"] is None or isinstance(parsed["result"], dict), name
        if parsed["status"] in {"queued", "running"}:
            assert parsed["result"] is None, name


def test_submit_returns_handle_without_prefer_or_poll(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(202, json=_run("queued"), request=req)

    _transport(monkeypatch, answer)
    handle = _client().submit_deployment_run(DEPLOYMENT_ID, {"question": "hi"}, tags={"kind": "smoke"})
    assert handle["deployment_run_id"] == RUN_ID
    assert len(seen) == 1
    assert seen[0].method == "POST"
    assert "Prefer" not in seen[0].headers
    assert seen[0].headers["X-API-Key"] == "test"
    assert seen[0].read() == b'{"inputs":{"question":"hi"},"tags":{"kind":"smoke"}}'


def test_submit_sends_selectors_beside_inputs_and_refuses_serve_owned_keys(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(202, json=_run("queued"), request=req)

    _transport(monkeypatch, answer)
    _client().submit_deployment_run(
        DEPLOYMENT_ID, {"question": "hi"}, entrypoint="answer", lm={"model": "openai/gpt-4o-mini"}
    )
    assert json.loads(seen[0].content) == {
        "inputs": {"question": "hi"},
        "program_name": "answer",
        "lm": {"model": "openai/gpt-4o-mini"},
    }
    with pytest.raises(TypeError, match="deployment_run_id is reserved for serve"):
        _client().submit_deployment_run(DEPLOYMENT_ID, {"deployment_run_id": RUN_ID})
    assert len(seen) == 1


def test_submit_sends_inputs_named_lm_and_program_name_as_inputs(monkeypatch: pytest.MonkeyPatch):
    """A program may name an input lm or program_name. submit_deployment_run's dict holds
    only inputs, and the model and module have their own arguments."""
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(202, json=_run("queued"), request=req)

    _transport(monkeypatch, answer)
    _client().submit_deployment_run(
        DEPLOYMENT_ID, {"lm": "which model?", "program_name": "triage"}, lm={"model": "openai/gpt-4o-mini"}
    )
    assert json.loads(seen[0].content) == {
        "inputs": {"lm": "which model?", "program_name": "triage"},
        "lm": {"model": "openai/gpt-4o-mini"},
    }


def test_the_cli_body_moves_a_flat_selector_beside_the_inputs_once():
    body = deployment_runs.run_request_body({"question": "hi", "program_name": "answer"})
    assert body == {"inputs": {"question": "hi"}, "program_name": "answer"}
    with pytest.raises(TypeError, match="program_name was given twice"):
        deployment_runs.run_request_body({"program_name": "a"}, program_name="b")


@pytest.mark.parametrize(
    ("timeout", "prefer"),
    [(30, "wait=5"), (7.5, "wait=5"), (6.9, "wait=4"), (4, "wait=2"), (2.9, None), (1, None)],
)
def test_server_wait_fits_the_budget_and_the_transport_outlasts_it(
    monkeypatch: pytest.MonkeyPatch, timeout: float, prefer: str | None
):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_run("completed", {"output": {"answer": "yes"}}, available=True), request=req)

    _transport(monkeypatch, answer)
    _clock(monkeypatch)
    assert _client().run_deployment(DEPLOYMENT_ID, timeout=timeout, question="hi").answer == "yes"
    assert seen[0].headers.get("Prefer") == prefer
    read_timeout = seen[0].extensions["timeout"]["read"]
    assert read_timeout == timeout
    if prefer is not None:
        assert read_timeout >= int(prefer.removeprefix("wait=")) + 2


def test_server_wait_is_chosen_from_the_budget_left_when_the_post_is_sent(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_run("completed", {"output": {"answer": "yes"}}, available=True), request=req)

    _transport(monkeypatch, answer)
    now = _clock(monkeypatch)
    deadline = deployment_runs._deadline(10)
    now[0] = 6.5
    with deployment_runs.client_for(_client()._config) as client:
        client.submit(DEPLOYMENT_ID, {"inputs": {}}, deadline, wait=True)
    assert seen[0].headers["Prefer"] == "wait=1"
    assert seen[0].extensions["timeout"]["read"] == 3.5


def test_execute_inline_answer_uses_one_request(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_run("completed", {"output": {"answer": "yes"}}, available=True), request=req)

    _transport(monkeypatch, answer)
    prediction = _client().run_deployment(DEPLOYMENT_ID, question="hi")
    assert prediction.answer == "yes"
    assert _client().deployment_run_id(prediction) == RUN_ID
    assert len(seen) == 1
    assert seen[0].headers["Prefer"] == "wait=5"


def test_malformed_accepted_reply_keeps_its_discoverable_run_id(monkeypatch: pytest.MonkeyPatch):
    def answer(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={**_run("completed"), "status": "invalid"}, request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(RuntimeError, match="runs show") as caught:
        _client().run_deployment(DEPLOYMENT_ID)
    assert _client().deployment_run_id(caught.value) == RUN_ID


@pytest.mark.parametrize("failure", ["timeout", "server"])
def test_execute_never_repeats_uncertain_post(monkeypatch: pytest.MonkeyPatch, failure: str):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        if failure == "timeout":
            raise httpx.ReadTimeout("reply lost", request=req)
        return httpx.Response(503, json={"error": "acceptance uncertain"}, request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(deployment_runs.RunSubmissionUncertain, match="list") as caught:
        _client().run_deployment(DEPLOYMENT_ID, question="hi")
    assert caught.value.status_code == (None if failure == "timeout" else 503)
    assert [req.method for req in seen] == ["POST"]


@pytest.mark.parametrize(
    ("failure", "cause"),
    [
        (httpx.ConnectError, "[Errno 61] Connection refused"),
        (httpx.ConnectTimeout, "timed out"),
    ],
)
def test_a_connection_that_never_opened_submitted_nothing(
    monkeypatch: pytest.MonkeyPatch, failure: type[httpx.TransportError], cause: str
):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        raise failure(cause, request=req)

    _transport(monkeypatch, answer)
    _clock(monkeypatch)
    with pytest.raises(deployment_runs.RunNotSubmitted) as caught:
        _client().run_deployment(DEPLOYMENT_ID, question="hi")
    error = caught.value
    assert str(error) == (
        f"Deployment {DEPLOYMENT_ID} was not submitted: no connection to https://example.test opened "
        f"in {len(seen)} attempt(s) ({cause}). Nothing was sent, so submitting again is safe."
    )
    assert error.endpoint == "https://example.test"
    assert error.deployment_id == DEPLOYMENT_ID
    assert error.status_code is None
    assert isinstance(error.__cause__, failure)
    assert _client().deployment_run_id(error) is None
    # A caller that already handles the uncertain outcome still catches it: inspecting
    # the run list before resubmitting is unnecessary here, never wrong.
    assert isinstance(error, deployment_runs.RunSubmissionUncertain)
    assert cmpnd.RunNotSubmitted is deployment_runs.RunNotSubmitted
    assert [req.method for req in seen] == ["POST"] * deployment_runs._CONNECT_ATTEMPTS


def test_a_connection_that_opens_on_a_later_attempt_submits_once(monkeypatch: pytest.MonkeyPatch):
    seen: list[str] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req.method)
        if len(seen) == 1:
            raise httpx.ConnectError("[Errno 61] Connection refused", request=req)
        if req.method == "POST":
            return httpx.Response(200, json=_run("completed", {"output": {"answer": "ready"}}), request=req)
        raise AssertionError(f"unexpected {req.method}")

    _transport(monkeypatch, answer)
    _clock(monkeypatch)
    assert _client().run_deployment(DEPLOYMENT_ID, question="hi").answer == "ready"
    assert seen == ["POST", "POST"]


def test_a_refused_connection_is_not_retried_past_the_budget(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []
    now = _clock(monkeypatch)

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        now[0] += 1.0
        raise httpx.ConnectError("[Errno 61] Connection refused", request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(deployment_runs.RunNotSubmitted, match="in 1 attempt"):
        _client().run_deployment(DEPLOYMENT_ID, timeout=1.2, question="hi")
    assert len(seen) == 1


@pytest.mark.parametrize(
    "failure",
    [httpx.ReadTimeout, httpx.ReadError, httpx.WriteError, httpx.WriteTimeout, httpx.RemoteProtocolError],
)
def test_a_failure_after_the_connection_opened_stays_uncertain(
    monkeypatch: pytest.MonkeyPatch, failure: type[httpx.TransportError]
):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        raise failure("lost", request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(deployment_runs.RunSubmissionUncertain, match="uncertain") as caught:
        _client().run_deployment(DEPLOYMENT_ID, question="hi")
    assert not isinstance(caught.value, deployment_runs.RunNotSubmitted)
    assert len(seen) == 1


def test_wait_polls_after_accepted_response_without_resubmitting(monkeypatch: pytest.MonkeyPatch):
    seen: list[str] = []
    replies = [
        (202, _run("queued")),
        (200, _run("completed", available=True)),
        (200, {"output": {"answer": "ready"}}),
    ]

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req.method + " " + req.url.path)
        status, body = replies.pop(0)
        return httpx.Response(status, json=body, request=req)

    _transport(monkeypatch, answer)
    monkeypatch.setattr(deployment_runs, "_sleep", lambda _: None)
    result = _client().run_deployment(DEPLOYMENT_ID, question="hi")
    assert result.answer == "ready"
    assert seen == [
        f"POST /api/v1/deployments/{DEPLOYMENT_ID}/runs",
        f"GET {STATUS_URL}",
        f"GET {STATUS_URL}/result",
    ]


def test_wait_respects_poll_hint_with_bounded_jitter(monkeypatch: pytest.MonkeyPatch):
    replies = [
        (202, _run("queued")),
        (200, _run("completed", {"output": {"answer": "ready"}}, available=True)),
    ]
    delays = []

    def answer(req: httpx.Request) -> httpx.Response:
        status, body = replies.pop(0)
        headers = {"Retry-After": "2"} if status == 202 else {}
        return httpx.Response(status, headers=headers, json=body, request=req)

    _transport(monkeypatch, answer)
    monkeypatch.setattr(deployment_runs, "_sleep", delays.append)
    assert _client().run_deployment(DEPLOYMENT_ID, question="hi").answer == "ready"
    assert len(delays) == 1 and 2 <= delays[0] <= 2.5


@pytest.mark.parametrize("operation", ["run", "wait", "result"])
def test_pending_retention_polls_only_the_result(monkeypatch: pytest.MonkeyPatch, operation: str):
    now = _clock(monkeypatch)
    pending = {**_run("completed"), "result_state": "pending"}
    output = {"output": {"answer": "ready"}}
    seen = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append((req.method, req.url.path))
        if not req.url.path.endswith("/result"):
            return httpx.Response(200, json=pending)
        if now[0] == 0:
            return httpx.Response(202, headers={"Retry-After": "2"}, json=pending)
        return httpx.Response(200, json=output)

    _transport(monkeypatch, answer)
    if operation == "run":
        assert _client().run_deployment(DEPLOYMENT_ID, question="hi").answer == "ready"
        assert seen.pop(0) == ("POST", f"/api/v1/deployments/{DEPLOYMENT_ID}/runs")
    elif operation == "wait":
        run = _client().wait_deployment_run(RUN_ID)
        assert run["result"] == output
        assert run["result_available"] and run["result_state"] == "available"
        assert seen.pop(0) == ("GET", STATUS_URL)
    else:
        assert _client().get_deployment_run_result(RUN_ID) == output
    assert seen == [("GET", STATUS_URL + "/result")] * 2
    assert 2 <= now[0] <= 2.5


def test_pending_retention_spends_only_remaining_budget(monkeypatch: pytest.MonkeyPatch):
    now = _clock(monkeypatch)
    pending = {**_run("completed"), "result_state": "pending"}

    def answer(req: httpx.Request) -> httpx.Response:
        if req.method == "POST":
            assert now[0] == 0
            now[0] += 3
            return httpx.Response(200, json=pending)
        assert req.extensions["timeout"]["read"] == 1
        return httpx.Response(202, headers={"Retry-After": "5"}, json=pending)

    _transport(monkeypatch, answer)
    with pytest.raises(cmpnd.RunWaitTimeout, match="result") as caught:
        _client().run_deployment(DEPLOYMENT_ID, timeout=4, question="hi")
    assert now[0] == 4 and caught.value.status == "completed"
    assert "cancel" not in str(caught.value)


@pytest.mark.parametrize("state", ["pending", "lost", "expired", "erased"])
def test_unavailable_result_distinguishes_loss_from_expiry(monkeypatch: pytest.MonkeyPatch, state: str):
    def answer(req: httpx.Request) -> httpx.Response:
        if req.url.path == STATUS_URL:
            return httpx.Response(200, json={**_run("failed"), "result_state": state})
        assert state == "pending" and req.url.path == STATUS_URL + "/result"
        return httpx.Response(410, json={"error_code": "run_result_lost"})

    _transport(monkeypatch, answer)
    expected = cmpnd.RunResultExpired if state in {"expired", "erased"} else cmpnd.RunResultLost
    with pytest.raises(expected) as caught:
        _client().wait_deployment_run(RUN_ID)
    assert _client().deployment_run_id(caught.value) == RUN_ID


def test_wait_reports_expiry_between_status_and_result(monkeypatch: pytest.MonkeyPatch):
    replies = [
        (200, _run("completed", available=True)),
        (410, {"error": "deployment run result expired or erased", "error_code": "run_result_expired"}),
    ]

    def answer(req: httpx.Request) -> httpx.Response:
        status, body = replies.pop(0)
        return httpx.Response(status, json=body, request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(deployment_runs.RunResultExpired) as caught:
        _client().wait_deployment_run(RUN_ID, timeout=5)
    assert _client().deployment_run_id(caught.value) == RUN_ID


def test_wait_timeout_retains_run_id(monkeypatch: pytest.MonkeyPatch):
    def answer(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_run("running"), request=req)

    _transport(monkeypatch, answer)
    _clock(monkeypatch)
    with pytest.raises(deployment_runs.RunWaitTimeout, match="wait") as caught:
        _client().wait_deployment_run(RUN_ID, timeout=2)
    assert _client().deployment_run_id(caught.value) == RUN_ID
    assert caught.value.trace_id is None
    assert "trace" not in str(caught.value)


def test_wait_timeout_names_the_trace_the_run_is_streaming(monkeypatch: pytest.MonkeyPatch):
    trace_id = "0b9c6f2e-4f1d-4c3a-9e2b-7a1d5c3e8f00"

    def answer(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={**_run("running"), "trace_id": trace_id}, request=req)

    _transport(monkeypatch, answer)
    _clock(monkeypatch)
    with pytest.raises(deployment_runs.RunWaitTimeout) as caught:
        _client().wait_deployment_run(RUN_ID, timeout=2)
    assert caught.value.trace_id == trace_id
    assert _client().get_trace_id(caught.value) == trace_id
    assert caught.value.status == "running"
    assert f"cmpnd traces show {trace_id}" in str(caught.value)


def test_wait_timeout_from_a_released_constructor_keeps_its_shape():
    """Callers that build the exception themselves, as some tests and wrappers do, still can."""
    timeout = deployment_runs.RunWaitTimeout(RUN_ID, status="queued", status_reason="worker_capacity")
    assert timeout.trace_id is None
    assert "queued: worker_capacity" in str(timeout)


def test_execute_uses_one_deadline_after_acceptance(monkeypatch: pytest.MonkeyPatch):
    seen = []
    now = [0.0]

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        now[0] = 29.75
        return httpx.Response(202, json=_run("queued"), request=req)

    _transport(monkeypatch, answer)
    monkeypatch.setattr(deployment_runs, "_now", lambda: now[0])
    monkeypatch.setattr(deployment_runs, "_sleep", lambda delay: now.__setitem__(0, now[0] + delay))
    with pytest.raises(deployment_runs.RunWaitTimeout) as caught:
        _client().run_deployment(DEPLOYMENT_ID, timeout=30, question="hi")
    assert _client().deployment_run_id(caught.value) == RUN_ID
    assert [req.method for req in seen] == ["POST"]
    assert now[0] == 30


def test_wait_without_a_local_limit_polls_until_settled(monkeypatch: pytest.MonkeyPatch):
    replies = [(200, _run("running"))] * 40 + [(200, _run("completed", {"output": {"answer": "late"}}))]

    def answer(req: httpx.Request) -> httpx.Response:
        status, body = replies.pop(0)
        return httpx.Response(status, json=body, request=req)

    _transport(monkeypatch, answer)
    now = _clock(monkeypatch)
    result = _client().wait_deployment_run(RUN_ID, timeout=None)
    assert result["result"]["output"]["answer"] == "late"
    assert now[0] > 30


def test_discovery_paginates_and_reads_retained_result(monkeypatch: pytest.MonkeyPatch):
    seen = []
    replies = [
        (200, {"deployment_runs": [_run("completed", available=True)], "next_cursor": "next-page"}),
        (200, {"deployment_runs": [], "next_cursor": None}),
        (200, _run("completed", available=True)),
        (200, {"output": {"answer": "yes"}}),
    ]

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        status, body = replies.pop(0)
        return httpx.Response(status, json=body, request=req)

    _transport(monkeypatch, answer)
    first = _client().list_deployment_runs(DEPLOYMENT_ID, limit=1, status="completed")
    with pytest.warns(DeprecationWarning, match="page with offset"):
        second = _client().list_deployment_runs(cursor=first["next_cursor"], limit=1)
    header = _client().get_deployment_run(RUN_ID)
    result = _client().get_deployment_run_result(RUN_ID)
    assert first["deployment_runs"][0]["deployment_run_id"] == RUN_ID
    assert second["deployment_runs"] == []
    assert header["status"] == "completed" and result["output"]["answer"] == "yes"
    assert seen[0].url.path == f"/api/v1/deployments/{DEPLOYMENT_ID}/runs"
    assert seen[0].url.params["limit"] == "1" and seen[0].url.params["status"] == "completed"
    assert seen[1].url.path == "/api/v1/deployments/runs" and seen[1].url.params["cursor"] == "next-page"
    assert "offset" not in seen[1].url.params


def _offset_page(offset: int, *, has_more: bool) -> dict:
    return {
        "deployment_runs": [_run("completed", available=True)],
        "limit": 1,
        "offset": offset,
        "total": 2,
        "has_more": has_more,
        "next_cursor": "deprecated" if has_more else None,
    }


def test_list_pages_by_offset(monkeypatch: pytest.MonkeyPatch):
    seen = []
    replies = [_offset_page(0, has_more=True), _offset_page(1, has_more=False)]

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=replies.pop(0), request=req)

    _transport(monkeypatch, answer)
    first = _client().list_deployment_runs(DEPLOYMENT_ID, limit=1)
    second = _client().list_deployment_runs(DEPLOYMENT_ID, limit=1, offset=1)
    assert first["has_more"] is True and second["has_more"] is False
    assert dict(seen[0].url.params) == {"limit": "1", "offset": "0"}
    assert dict(seen[1].url.params) == {"limit": "1", "offset": "1"}


def test_list_refuses_a_server_that_ignored_the_offset(monkeypatch: pytest.MonkeyPatch):
    # A serve from before offset paging ignores the parameter and returns the
    # first page. The SDK must not hand that page back as the one asked for.
    def answer(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"deployment_runs": [_run("completed")], "next_cursor": "c"}, request=req)

    _transport(monkeypatch, answer)
    assert _client().list_deployment_runs(limit=1)["deployment_runs"]
    with pytest.raises(RuntimeError, match="does not page deployment runs by offset"):
        _client().list_deployment_runs(limit=1, offset=1)


def test_list_rejects_bad_paging_before_any_request(monkeypatch: pytest.MonkeyPatch):
    def answer(req: httpx.Request) -> httpx.Response:
        raise AssertionError(f"unexpected request {req.url}")

    _transport(monkeypatch, answer)
    with pytest.raises(ValueError, match="offset"):
        _client().list_deployment_runs(offset=-1)
    with pytest.raises(ValueError, match="offset or cursor"), pytest.warns(DeprecationWarning):
        _client().list_deployment_runs(offset=2, cursor="next-page")


def test_wait_retries_read_failures_without_resubmission(monkeypatch: pytest.MonkeyPatch):
    seen = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        if len(seen) == 1:
            raise httpx.ReadTimeout("status read failed", request=req)
        if len(seen) == 2:
            return httpx.Response(503, json={"error": "temporary"}, request=req)
        if len(seen) == 3:
            return httpx.Response(200, json=_run("completed", available=True), request=req)
        return httpx.Response(200, json={"output": {"answer": "yes"}}, request=req)

    _transport(monkeypatch, answer)
    now = _clock(monkeypatch)
    result = _client().wait_deployment_run(RUN_ID, timeout=8)
    assert result["result"]["output"]["answer"] == "yes"
    assert [req.method for req in seen] == ["GET"] * 4
    assert 0 < now[0] < 8


@pytest.mark.parametrize("status", [408, 429, 500, 502, 503, 504])
def test_wait_retries_a_retryable_read_honoring_its_hint(monkeypatch: pytest.MonkeyPatch, status: int):
    seen: list[httpx.Request] = []
    delays: list[float] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        if len(seen) == 1:
            return httpx.Response(status, headers={"Retry-After": "3"}, json={"error": "busy"}, request=req)
        return httpx.Response(200, json=_run("completed", {"output": {"answer": "yes"}}, available=True), request=req)

    _transport(monkeypatch, answer)
    now = _clock(monkeypatch)
    monkeypatch.setattr(deployment_runs, "_sleep", lambda d: (delays.append(d), now.__setitem__(0, now[0] + d)))
    result = _client().wait_deployment_run(RUN_ID, timeout=30)
    assert result["result"]["output"]["answer"] == "yes"
    assert [req.method for req in seen] == ["GET", "GET"]
    assert len(delays) == 1 and 3 <= delays[0] <= 3.75


def test_wait_retries_a_failed_result_read_without_rereading_status(monkeypatch: pytest.MonkeyPatch):
    seen: list[str] = []
    replies = [
        (200, _run("completed", available=True)),
        (503, {"error": "storage busy"}),
        (202, _run("completed", available=True)),
        (200, {"output": {"answer": "yes"}}),
    ]

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req.url.path)
        status, body = replies.pop(0)
        return httpx.Response(status, json=body, request=req)

    _transport(monkeypatch, answer)
    _clock(monkeypatch)
    result = _client().wait_deployment_run(RUN_ID, timeout=30)
    assert result["result"] == {"output": {"answer": "yes"}}
    assert seen == [STATUS_URL] + [STATUS_URL + "/result"] * 3


@pytest.mark.parametrize("status", [401, 403, 404])
def test_wait_raises_at_once_when_the_run_cannot_be_read(monkeypatch: pytest.MonkeyPatch, status: int):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(status, json={"error": "not yours"}, request=req)

    _transport(monkeypatch, answer)
    _clock(monkeypatch)
    with pytest.raises(httpx.HTTPStatusError, match="not yours") as caught:
        _client().wait_deployment_run(RUN_ID, timeout=30)
    assert caught.value.response.status_code == status
    assert _client().deployment_run_id(caught.value) == RUN_ID
    assert len(seen) == 1


def test_wait_retries_stop_at_the_budget(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(503, json={"error": "down"}, request=req)

    _transport(monkeypatch, answer)
    now = _clock(monkeypatch)
    with pytest.raises(deployment_runs.RunWaitTimeout):
        _client().wait_deployment_run(RUN_ID, timeout=10)
    assert now[0] == 10
    assert 2 <= len(seen) <= 6


def test_execute_after_202_reads_status_then_raises_a_refused_read(monkeypatch: pytest.MonkeyPatch):
    seen: list[str] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req.method)
        if req.method == "POST":
            return httpx.Response(202, json=_run("queued"), request=req)
        return httpx.Response(403, json={"error": "forbidden"}, request=req)

    _transport(monkeypatch, answer)
    _clock(monkeypatch)
    with pytest.raises(httpx.HTTPStatusError) as caught:
        _client().run_deployment(DEPLOYMENT_ID, question="hi")
    assert _client().deployment_run_id(caught.value) == RUN_ID
    assert seen == ["POST", "GET"]


def test_failure_summary_names_code_message_and_provider_status():
    failed = _run(
        "failed",
        {
            "error": {"type": "EgressFailed", "message": "provider failed"},
            "execution_status": 503,
            "failure": {"domain": "provider", "upstream_status": 429},
        },
    )
    failed["error_code"] = "EgressFailed"
    assert deployment_runs.failure_summary(failed) == (
        f"Deployment run {RUN_ID} failed: EgressFailed: provider failed (provider status 429)"
    )
    assert deployment_runs.failure_summary(_run("failed", {"error": "boom"})) == f"Deployment run {RUN_ID} failed: boom"


TRACE_ID = "0b9c6f2e-4f1d-4c3a-9e2b-7a1d5c3e8f00"


def test_a_completed_run_names_its_trace_beside_its_run_id(monkeypatch: pytest.MonkeyPatch):
    def answer(req: httpx.Request) -> httpx.Response:
        body = {**_run("completed", {"output": {"answer": "yes"}}, available=True), "trace_id": TRACE_ID}
        return httpx.Response(200, json=body, request=req)

    _transport(monkeypatch, answer)
    prediction = _client().run_deployment(DEPLOYMENT_ID, question="hi")
    assert prediction.answer == "yes"
    assert _client().get_trace_id(prediction) == TRACE_ID
    assert _client().deployment_run_id(prediction) == RUN_ID
    assert "trace_id" not in prediction.keys()


def test_a_failed_run_names_its_trace_on_the_raised_error(monkeypatch: pytest.MonkeyPatch):
    failure = {"error": {"type": "ProgramError", "message": "bad input"}, "execution_status": 500}

    def answer(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={**_run("failed", failure, available=True), "trace_id": TRACE_ID}, request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(cmpnd.RunFailed) as caught:
        _client().run_deployment(DEPLOYMENT_ID)
    assert _client().get_trace_id(caught.value) == TRACE_ID
    assert _client().deployment_run_id(caught.value) == RUN_ID
    assert caught.value.run_id == RUN_ID
    assert caught.value.trace_id == TRACE_ID
    assert caught.value.error == failure["error"]
    assert "failed with 500" not in str(caught.value)


@pytest.mark.parametrize(
    ("status", "fields"),
    [
        ("running", {"cancel_requested_at": CANCEL_TIME}),
        ("failed", {"cancel_requested_at": CANCEL_TIME, "error_code": "cancelled"}),
        ("completed", {}),
        ("failed", {"error_code": "ProgramError"}),
    ],
)
def test_cancel_returns_the_current_header_without_waiting(monkeypatch, status, fields):
    header = {**_run(status, available=status != "running"), **fields}
    del header["result"]
    seen = []

    def answer(req):
        seen.append((req.method, req.url.path, req.headers["X-API-Key"], req.content))
        return httpx.Response(202 if status == "running" else 200, json=header, request=req)

    _transport(monkeypatch, answer)
    assert _client().cancel_deployment_run(RUN_ID) == header
    assert seen == [("POST", STATUS_URL + "/cancel", "test", b"")]


def test_cancel_preserves_the_http_refusal(monkeypatch):
    def answer(req):
        return httpx.Response(403, json={"error": "permission denied"}, request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(httpx.HTTPStatusError) as caught:
        _client().cancel_deployment_run(RUN_ID)
    assert caught.value.response.status_code == 403
    assert _client().deployment_run_id(caught.value) == RUN_ID


@pytest.mark.parametrize("status", ["completed", "failed"])
def test_wait_after_cancel_request_keeps_program_outcome(monkeypatch, status):
    result = {"output": {"answer": "yes"}} if status == "completed" else {"error": {"type": "RunCancelled"}}
    header = {**_run(status, available=True), "cancel_requested_at": CANCEL_TIME}
    if status == "failed":
        header["error_code"] = "ProgramError"
    replies = iter([(202, {**_run("running"), "cancel_requested_at": CANCEL_TIME}), (200, header), (200, result)])

    def answer(req):
        code, body = next(replies)
        return httpx.Response(code, json=body, request=req)

    _transport(monkeypatch, answer)
    _clock(monkeypatch)
    if status == "completed":
        assert _client().run_deployment(DEPLOYMENT_ID).answer == "yes"
    else:
        with pytest.raises(cmpnd.RunFailed) as caught:
            _client().run_deployment(DEPLOYMENT_ID)
        assert not isinstance(caught.value, cmpnd.RunCancelled)
        assert caught.value.result == result


def test_cancelled_run_is_a_typed_outcome_without_an_invented_http_status(monkeypatch):
    failure = {"error": {"type": "Interrupted", "message": "The run was cancelled"}}

    def answer(req):
        header = {**_run("failed", failure, available=True), "trace_id": TRACE_ID, "error_code": "cancelled"}
        return httpx.Response(200, json={**header, "cancel_requested_at": CANCEL_TIME}, request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(cmpnd.RunCancelled) as caught:
        _client().run_deployment(DEPLOYMENT_ID)
    assert isinstance(caught.value, cmpnd.RunFailed)
    assert caught.value.run_id == RUN_ID and caught.value.trace_id == TRACE_ID
    assert caught.value.error == failure["error"]
    assert "500" not in str(caught.value)


def test_program_id_advice_names_the_program_name_instead_of_an_invalid_address():
    with pytest.raises(ValueError) as caught:
        _client().run_deployment("p_0123456789Ab")
    assert "ProgramAddress.parse('p_0123456789Ab')" not in str(caught.value)
    assert "program name" in str(caught.value)


def test_a_retryable_provider_failure_names_its_trace(monkeypatch: pytest.MonkeyPatch):
    failure = {
        "error": {"type": "EgressFailed", "message": "provider refused"},
        "execution_status": 503,
        "retryable": True,
        "failure": {"domain": "provider", "upstream_status": 429, "attempts": 3},
    }

    def answer(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={**_run("failed", failure, available=True), "trace_id": TRACE_ID}, request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(cmpnd.RetryableProviderError) as caught:
        _client().run_deployment(DEPLOYMENT_ID)
    assert _client().get_trace_id(caught.value) == TRACE_ID


@pytest.mark.parametrize("trace_field", [{}, {"trace_id": None}, {"trace_id": ""}, {"trace_id": 7}])
def test_a_run_serve_names_no_trace_for_has_none(monkeypatch: pytest.MonkeyPatch, trace_field: dict):
    def answer(req: httpx.Request) -> httpx.Response:
        body = {**_run("completed", {"output": {"answer": "yes"}}, available=True), **trace_field}
        return httpx.Response(200, json=body, request=req)

    _transport(monkeypatch, answer)
    prediction = _client().run_deployment(DEPLOYMENT_ID, question="hi")
    assert _client().get_trace_id(prediction) is None


def test_a_failure_before_acceptance_has_no_trace(monkeypatch: pytest.MonkeyPatch):
    def answer(req: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": "not found"}, request=req)

    _transport(monkeypatch, answer)
    with pytest.raises(httpx.HTTPStatusError) as caught:
        _client().run_deployment(DEPLOYMENT_ID)
    assert _client().get_trace_id(caught.value) is None
    assert _client().get_trace_id(object()) is None


def _slow_discovery(monkeypatch: pytest.MonkeyPatch, now: list[float], seconds: float) -> None:
    """The platform answers the address lookup only after ``seconds`` on the fake clock."""
    from cmpnd_ingest import endpoints as platform_endpoints

    def discover(app: str, api_key: str | None) -> platform_endpoints.Addresses:
        now[0] += seconds
        return platform_endpoints.Addresses(app=app, api=app, ingest=app)

    monkeypatch.setattr(platform_endpoints, "_discover", discover)


def test_a_lookup_that_spends_the_budget_sends_no_run(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(202, json=_run("queued"), request=req)

    _transport(monkeypatch, answer)
    now = _clock(monkeypatch)
    _slow_discovery(monkeypatch, now, 5)
    with pytest.raises(TimeoutError):
        _client().run_deployment(DEPLOYMENT_ID, timeout=1, question="hi")
    assert seen == []


def test_a_lookup_that_spends_the_budget_sends_no_read(monkeypatch: pytest.MonkeyPatch):
    seen: list[httpx.Request] = []

    def answer(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=_run("running"), request=req)

    _transport(monkeypatch, answer)
    now = _clock(monkeypatch)
    _slow_discovery(monkeypatch, now, 5)
    with pytest.raises(deployment_runs.RunWaitTimeout):
        _client().wait_deployment_run(RUN_ID, timeout=1)
    assert seen == []
