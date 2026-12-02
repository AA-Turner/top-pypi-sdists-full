"""An optimization run's labels: what each entry point sends, and what it refuses unsent.

Every test drives a real ``httpx.Client`` over an ``httpx.MockTransport``, so what is
asserted is the request body serve receives.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

dspy = pytest.importorskip("dspy")

import cmpnd  # noqa: E402
from cmpnd import _http, authored, optimization  # noqa: E402

ENDPOINT = "http://serve.test"
INITIATE = "/api/v1/deployments/d_start/optimize/gepa"
CONTINUE = "/api/v1/optimizations/op_parent/continue"


def feedback_metric(gold, pred, trace, pred_name, pred_trace):
    return dspy.Prediction(score=1.0, feedback="")


class Serve:
    """Serve's optimization routes, answering one run that completes on its first poll."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if request.method == "POST" and path == INITIATE:
            return httpx.Response(
                201,
                json={
                    "optimization_id": "op_run",
                    "status": "awaiting_data",
                    "upload_url": f"{ENDPOINT}/api/v1/optimizations/op_run/bundle",
                    "upload_method": "PUT",
                },
            )
        if request.method == "POST" and path == CONTINUE:
            return httpx.Response(
                201,
                json={"optimization_id": "op_run", "status": "queued", "deployment_id": "d_start", "optimizer": "gepa"},
            )
        if request.method == "PUT" and path == "/api/v1/optimizations/op_run/bundle":
            return httpx.Response(204)
        if request.method == "GET" and path == f"{INITIATE}/op_run":
            completed = {"status": "completed", "best_score": 0.5, "result_deployment_id": "d_best"}
            return httpx.Response(200, json=completed)
        return httpx.Response(404, json={"error": "not found"})

    def body(self, method: str, path: str) -> dict[str, Any]:
        (request,) = [r for r in self.requests if (r.method, r.url.path) == (method, path)]
        return json.loads(request.content)


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Serve:
    answer = Serve()
    real = _http.new_client
    monkeypatch.setattr(_http, "new_client", lambda **kwargs: real(transport=httpx.MockTransport(answer), **kwargs))
    # The deployment's signature only names the run's default model; these runs read none.
    monkeypatch.setattr(optimization, "_deployment_signature_response", lambda cfg, deployment_id: None)
    return answer


def _client() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test_key", endpoint=ENDPOINT)


def _optimize(**kwargs: Any) -> Any:
    train = [dspy.Example(question="2+2", answer="4").with_inputs("question")]
    val = [dspy.Example(question="3+3", answer="6").with_inputs("question")]
    return _client().optimize_deployment(
        "d_start",
        trainset=train,
        valset=val,
        metric=feedback_metric,
        max_metric_calls=10,
        poll_interval=0,
        **kwargs,
    )


# A label each rule refuses, and the message that names it.
_REFUSED = [
    ({"cmpnd.optimization.phase": "rollout"}, "labels: label key 'cmpnd.optimization.phase' is in the reserved"),
    ({"dspy.version": "3"}, "reserved dspy.*"),
    ({"optimization_phase": "metric"}, "names the optimization phase"),
    ({"n": 1}, "labels: label 'n' must be a string or a list of strings, got an int"),
    ({"env": "v" * 257}, "past the 256-byte cap"),
    ({f"k{i:03d}": "v" for i in range(113)}, "labels holds 113 keys; a user sets at most 112"),
    (["env"], "labels must be a dict"),
]


class TestOptimizeDeployment:
    def test_the_initiate_body_carries_the_labels(self, serve: Serve):
        result = _optimize(labels={"experiment": "tone-v3", "teams": ["search", "support", "search"]})
        assert result.deployment_id == "d_best"
        body = serve.body("POST", INITIATE)
        assert body["labels"] == {"experiment": "tone-v3", "teams": ["search", "support"]}
        assert body["data"] == "upload"

    @pytest.mark.parametrize("labels", [None, {}])
    def test_no_labels_send_no_labels_key(self, serve: Serve, labels: Any):
        _optimize(labels=labels)
        assert "labels" not in serve.body("POST", INITIATE)

    @pytest.mark.parametrize(("labels", "message"), _REFUSED)
    def test_a_label_past_a_rule_is_refused_before_anything_is_sent(self, serve: Serve, labels: Any, message: str):
        with pytest.raises(ValueError, match=message.replace("*", r"\*").replace(".", r"\.")):
            _optimize(labels=labels)
        assert serve.requests == []


class TestContinueOptimization:
    def test_the_continue_body_carries_the_labels(self, serve: Serve):
        result = _client().continue_optimization(
            "op_parent", auto="light", labels={"experiment": "sweep"}, poll_interval=0
        )
        assert result.deployment_id == "d_best"
        assert serve.body("POST", CONTINUE) == {"auto": "light", "labels": {"experiment": "sweep"}}

    def test_without_labels_the_body_names_none_so_the_parents_carry_over(self, serve: Serve):
        _client().continue_optimization("op_parent", auto="light", poll_interval=0)
        assert "labels" not in serve.body("POST", CONTINUE)

    def test_empty_labels_start_the_run_with_none(self, serve: Serve):
        _client().continue_optimization("op_parent", auto="light", labels={}, poll_interval=0)
        assert serve.body("POST", CONTINUE) == {"auto": "light", "labels": {}}

    @pytest.mark.parametrize(("labels", "message"), _REFUSED)
    def test_a_label_past_a_rule_is_refused_before_anything_is_sent(self, serve: Serve, labels: Any, message: str):
        with pytest.raises(ValueError, match=message.replace("*", r"\*").replace(".", r"\.")):
            _client().continue_optimization("op_parent", auto="light", labels=labels)
        assert serve.requests == []


_METRIC_FILE = """import dspy

trainset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]
valset = [dspy.Example(question="3+3", answer="6").with_inputs("question")]


def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0, feedback="")
"""


class TestOptimizeAuthored:
    @pytest.fixture(scope="class")
    def prepared(self, tmp_path_factory: pytest.TempPathFactory) -> authored.PreparedOptimize:
        source: Path = tmp_path_factory.mktemp("authored") / "task.py"
        source.write_text(_METRIC_FILE)
        return authored.prepare_optimize_file(source, optimizer="gepa", program_allowed=False)

    def _run(self, prepared: authored.PreparedOptimize, **kwargs: Any) -> Any:
        cfg = cmpnd.configuration.Config(api_key="ct_test_key", endpoint=ENDPOINT)
        return optimization.optimize_authored(
            prepared,
            cfg=cfg,
            optimizer="gepa",
            deployment_id="d_start",
            max_metric_calls=10,
            poll_interval=0,
            **kwargs,
        )

    def test_the_initiate_body_carries_the_labels(self, serve: Serve, prepared: authored.PreparedOptimize):
        self._run(prepared, labels={"experiment": "tone-v3"})
        assert serve.body("POST", INITIATE)["labels"] == {"experiment": "tone-v3"}

    def test_metadata_is_the_deployment_records_and_never_a_label(
        self, serve: Serve, prepared: authored.PreparedOptimize
    ):
        self._run(prepared, metadata={"owner": "search"})
        assert "labels" not in serve.body("POST", INITIATE)

    def test_a_reserved_key_is_refused_before_anything_is_sent(self, serve: Serve, prepared: authored.PreparedOptimize):
        with pytest.raises(ValueError, match="reserved cmpnd"):
            self._run(prepared, labels={"cmpnd.x": "y"})
        assert serve.requests == []
