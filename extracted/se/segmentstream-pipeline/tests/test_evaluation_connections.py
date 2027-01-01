import io
import json
from unittest.mock import Mock
from urllib.error import HTTPError
from urllib.request import Request

import dagster as dg
import pytest
from pydantic import ValidationError
from segmentstream_connections import EvaluationConnection
from segmentstream_connections._inspection import connections_manifest

import segmentstream as s
from segmentstream import _managed_credentials
from segmentstream._runtime_context import (
    RuntimeContextError,
    RuntimeContextRefusedError,
    RuntimeContextUnavailableError,
    RuntimeValueNotGrantedError,
)
from segmentstream.connections._evaluation_client import EvaluationClient

BROKER_URL = "https://broker.example.test/api/internal/v1"
RUN_ID = "0d9f5b8e-7c7b-4d8e-9f00-2b6a3c1d4e5f"
QUESTIONS = {
    "relevant": {"type": "boolean", "instructions": "Would sales accept this lead?"},
    "function": {
        "type": "choice",
        "instructions": "What is this person's job function?",
        "criteria": {"learning": "L&D and training", "other": "anything else"},
    },
    "seniority": {
        "type": "score",
        "instructions": "How senior is this role?",
        "criteria": ["individual contributor", "manager", "executive"],
    },
}


def test_evaluation_declaration_needs_no_model_or_credentials(tmp_path, monkeypatch):
    from segmentstream_connections._loader import load_connections

    connection = EvaluationConnection(key="evaluation")
    assert connections_manifest((connection,))["connections"] == [
        {"type": "evaluation", "key": "evaluation", "name": "Evaluation"}
    ]
    with pytest.raises(ValidationError):
        EvaluationConnection(key="evaluation", model="typesafe-ai/jev")
    (tmp_path / "connections.py").write_text(
        "from segmentstream import EvaluationConnection\n"
        "connections = (EvaluationConnection(key='evaluation'),)\n"
    )
    monkeypatch.chdir(tmp_path)
    assert load_connections() == (connection,)


def test_client_sends_state_and_questions_without_a_model():
    provider = Mock()
    provider.evaluation_request.return_value = {"answers": {"relevant": {"probability": 0.2}}}

    result = EvaluationClient("evaluation", provider).evaluate(
        state={"job_title": "Head of L&D"}, questions=QUESTIONS
    )

    assert result == {"answers": {"relevant": {"probability": 0.2}}}
    provider.evaluation_request.assert_called_once_with(
        "evaluation", {"state": {"job_title": "Head of L&D"}, "questions": QUESTIONS}
    )


@pytest.mark.parametrize(
    ("questions", "message"),
    [
        ({}, "nonempty mapping"),
        ({"q": {"type": "noul", "instructions": "x"}}, "boolean, choice or score"),
        ({"q": {"type": "boolean"}}, "needs instructions"),
        ({"q": {"type": "boolean", "instructions": "x", "model": "m"}}, "accepts only"),
        (
            {"q": {"type": "boolean", "instructions": "x", "criteria": {"yes": "y"}}},
            "true and false",
        ),
        ({"q": {"type": "choice", "instructions": "x", "criteria": ["a", "b"]}}, "option names"),
        ({"q": {"type": "score", "instructions": "x", "criteria": ["only"]}}, "two levels"),
        ({"q": {"type": "score", "instructions": "x", "criteria": "low,high"}}, "two levels"),
    ],
)
def test_client_rejects_questions_outside_the_evaluation_types(questions, message):
    provider = Mock()

    with pytest.raises(ValueError, match=message):
        EvaluationClient("evaluation", provider).evaluate(state="state", questions=questions)

    provider.evaluation_request.assert_not_called()


def test_client_rejects_state_that_is_not_json():
    with pytest.raises(ValueError, match="JSON"):
        EvaluationClient("evaluation", Mock()).evaluate(state={"at": object()}, questions=QUESTIONS)


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()


class _Opener:
    def __init__(self, outcome):
        self.outcome = outcome
        self.requests: list[Request] = []

    def open(self, request: Request, timeout: float):
        self.requests.append(request)
        if isinstance(self.outcome, (int, tuple)):
            status, code = self.outcome if isinstance(self.outcome, tuple) else (self.outcome, "x")
            body = json.dumps({"error": code, "detail": "y", "requestId": "req-1"}).encode()
            raise HTTPError(request.full_url, status, "error", {}, io.BytesIO(body))
        return _Response(json.dumps(self.outcome).encode())


def _provider(monkeypatch, outcome):
    opener = _Opener(outcome)
    monkeypatch.setattr(_managed_credentials, "build_opener", lambda *_handlers: opener)
    provider = _managed_credentials.ManagedExecutionCredentialsProvider(
        broker_url=BROKER_URL, grant="signed-grant", run_id=RUN_ID
    )
    return provider, opener


def test_broker_request_posts_to_the_evaluation_endpoint(monkeypatch):
    answers = {"relevant": {"type": "boolean", "probability": 0.8}}
    provider, opener = _provider(monkeypatch, {"answers": answers, "usage": {"inputTokens": 9}})

    result = provider.evaluation_request("scoring", {"state": "s", "questions": QUESTIONS})

    assert result == {"answers": answers, "usage": {"inputTokens": 9}}
    [request] = opener.requests
    assert request.full_url == f"{BROKER_URL}/pipeline-runs/{RUN_ID}/connections/scoring/evaluate"
    assert request.get_header("X-segmentstream-runtime-grant") == "signed-grant"
    assert json.loads(request.data) == {"state": "s", "questions": QUESTIONS}


@pytest.mark.parametrize(
    ("status", "error", "message"),
    [
        (400, ValueError, "rejected"),
        (403, RuntimeValueNotGrantedError, "not granted"),
        (409, RuntimeContextError, "EvaluationConnection"),
        (429, RuntimeContextUnavailableError, "temporarily unavailable"),
        (503, RuntimeContextUnavailableError, "temporarily unavailable"),
    ],
)
def test_broker_errors_explain_what_to_do(monkeypatch, status, error, message):
    provider, _opener = _provider(monkeypatch, status)

    with pytest.raises(error, match=message) as raised:
        provider.evaluation_request("scoring", {"state": "s", "questions": QUESTIONS})

    if status in {400, 409, 503}:
        assert "req-1" in str(raised.value)


def test_refused_evaluations_fail_fast_with_the_request_reference(monkeypatch):
    provider, _opener = _provider(monkeypatch, (503, "connection_provider_refused"))

    with pytest.raises(s.RuntimeContextRefusedError, match="will not succeed") as raised:
        provider.evaluation_request("scoring", {"state": "s", "questions": QUESTIONS})

    message = str(raised.value)
    assert message.endswith("contact SegmentStream support (request req-1).")
    assert isinstance(raised.value, RuntimeContextError)
    assert raised.value.allow_retries is False
    assert not any(name in message.lower() for name in ("vercel", "gateway", "jev", "typesafe"))


@pytest.mark.parametrize(
    ("error", "attempts"),
    [(RuntimeContextRefusedError, 1), (RuntimeContextUnavailableError, 3)],
)
def test_retry_policies_do_not_repeat_refused_evaluations(error, attempts):
    calls: list[None] = []

    @dg.op(retry_policy=dg.RetryPolicy(max_retries=2))
    def evaluate() -> None:
        calls.append(None)
        raise error("Evaluation service failed.")

    @dg.job
    def evaluations() -> None:
        evaluate()

    result = evaluations.execute_in_process(raise_on_error=False)

    assert not result.success
    assert len(calls) == attempts


def test_evaluations_require_a_managed_run_or_an_engine_step():
    from segmentstream.connections._http_client import Connection

    with pytest.raises(
        RuntimeContextError,
        match="managed pipeline run or a step of the deployed SegmentStream engine",
    ):
        Connection("evaluation", Mock()).evaluation_client()
