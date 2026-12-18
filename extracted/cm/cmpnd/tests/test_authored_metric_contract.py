"""Authored metrics must accept the call the kernel actually makes."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

import cmpnd
from cmpnd import authored, configuration, optimization
from tests._deployment_signature_helpers import available_signature, known_metadata


@pytest.mark.parametrize("optimizer", ["reanchor", "side_questions"])
def test_authored_decision_metric_without_validation_set(optimizer):
    source = (
        "import dspy\n"
        "trainset = [dspy.Example(question='q').with_inputs('question')]\n"
        "def metric(gold, pred): return 1.0\n"
    )
    if optimizer == "side_questions":
        source += "def proposer(original, current, weights, examples, max_questions, *, task_context): return []\n"
    prepared = authored.prepare_optimize_stdin(source, optimizer=optimizer, program_allowed=False)
    assert prepared.facts.proposer_entrypoint == ("proposer" if optimizer == "side_questions" else None)
    assert prepared.facts.trainset_rows == 1
    assert prepared.facts.valset_rows == 0
    with pytest.raises(authored.SourceCheckError, match="checkset"):
        authored.prepare_optimize_stdin(source + "checkset = trainset\n", optimizer=optimizer, program_allowed=False)


@pytest.mark.parametrize(
    "parameters",
    [
        "gold, pred, trace, pred_name, pred_trace, extra",
        "gold, pred, trace, pred_name, pred_trace, *, required",
        # The kernel passes the five positionally and lms by keyword, so lms cannot sit
        # among the five.
        "gold, pred, trace, lms, /, pred_name=None, pred_trace=None",
        "gold, pred, trace, pred_name, lms=None",
        # dspy.GEPA binds five positional arguments, so it refuses these two locally.
        "gold, pred, trace, *, pred_name=None, pred_trace=None, lms=None",
        "gold, pred, trace, pred_name, pred_trace, *, lms",
    ],
)
def test_authored_metric_refuses_uncallable_shape(tmp_path: Path, parameters: str):
    source = tmp_path / "metric.py"
    source.write_text(
        "import dspy\n"
        "trainset = valset = [dspy.Example(question='q').with_inputs('question')]\n"
        f"def metric({parameters}):\n"
        "    return dspy.Prediction(score=1.0, feedback='ok')\n"
    )
    with pytest.raises(
        authored.SourceCheckError, match="cannot be called by the kernel|GEPA metric must accept five arguments"
    ):
        authored.prepare_optimize_file(source, optimizer="gepa", program_allowed=False)


@pytest.mark.parametrize(
    "parameters",
    [
        "gold, pred, trace, pred_name=None, pred_trace=None",
        # dspy.GEPA passes the five positionally, so their names and kinds are the author's.
        "gold, pred, trace, x, y",
        "gold, pred, trace, pred_name, pred_trace, /",
        "gold, pred, trace, pred_name, pred_trace, *, lms=None",
        "gold, pred, trace, pred_name=None, pred_trace=None, extra=None",
        "*args",
    ],
)
def test_authored_metric_accepts_kernel_call(tmp_path: Path, parameters: str):
    source = tmp_path / "metric.py"
    source.write_text(
        "import dspy\n"
        "trainset = valset = [dspy.Example(question='q').with_inputs('question')]\n"
        f"def metric({parameters}):\n"
        "    return dspy.Prediction(score=1.0, feedback='ok')\n"
    )
    prepared = authored.prepare_optimize_file(source, optimizer="gepa", program_allowed=False)
    assert prepared.facts.metric_entrypoint == "metric"


def test_exact_optimized_deployment_signature_reaches_result(monkeypatch):
    monkeypatch.setattr(
        configuration,
        "require_config",
        lambda: configuration.Config(api_key="test", endpoint="https://e", program_id="p_0123456789Ab"),
    )
    seen = []

    def handler(request):
        seen.append(request.url.path)
        assert request.headers["X-API-Key"] == "test"
        if request.url.path == "/api/v1/deployments/d_parent/signature":
            return httpx.Response(200, json=available_signature("d_parent"))
        if request.url.path == "/api/v1/deployments/d_best/signature":
            metadata = known_metadata(
                inputs=[{"name": "optimized_question", "annotation": "str", "schema": {"type": "string"}}]
            )
            metadata["interface"]["signature_name"] = "OptimizedQuestion"
            return httpx.Response(
                200,
                json=available_signature("d_best", metadata=metadata),
            )
        return httpx.Response(404)

    real_client = httpx.Client
    monkeypatch.setattr(
        optimization.httpx,
        "Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    monkeypatch.setattr(optimization, "_run_optimization", lambda *args, **kwargs: ("d_best", 0.9, "op_run"))
    prepared = authored.PreparedOptimize(b"run", None, {}, authored.OptimizeFacts(), {})
    result = optimization.optimize_authored(
        prepared,
        optimizer="gepa",
        deployment_id="d_parent",
        reflection_lm="openai/model",
        max_metric_calls=10,
        cfg=configuration.require_config(),
    )
    assert result.input_fields == ["optimized_question"]
    assert result.output_fields == ["answer"]
    assert result.signature_name == "OptimizedQuestion"
    assert result.deployment_id == "d_best" and result.score == 0.9
    assert seen == [
        "/api/v1/deployments/d_parent/source",
        "/api/v1/deployments/d_parent/signature",
        "/api/v1/deployments/d_best/signature",
    ]
    assert all("/api/v1/signatures/" not in path for path in seen)


def test_unavailable_result_signature_does_not_inherit_parent_or_discard_optimization(monkeypatch):
    monkeypatch.setattr(
        configuration,
        "require_config",
        lambda: configuration.Config(api_key="test", endpoint="https://e", program_id="p_0123456789Ab"),
    )
    real_client = httpx.Client

    def respond(request):
        if request.url.path.endswith("/source"):
            return httpx.Response(404)
        if request.url.path == "/api/v1/deployments/d_parent/signature":
            return httpx.Response(200, json=available_signature("d_parent"))
        if request.url.path == "/api/v1/deployments/d_best/signature":
            return httpx.Response(
                200,
                json={
                    "status": "unavailable",
                    "deployment_id": "d_best",
                    "litellm_model": "custom/model",
                    "reason": "artifact_unavailable",
                },
            )
        return httpx.Response(404)

    monkeypatch.setattr(
        optimization.httpx,
        "Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(respond), **kwargs),
    )
    monkeypatch.setattr(optimization, "_run_optimization", lambda *args, **kwargs: ("d_best", 0.9, "op_run"))
    prepared = authored.PreparedOptimize(b"run", None, {}, authored.OptimizeFacts(), {})
    result = optimization.optimize_authored(
        prepared,
        optimizer="gepa",
        deployment_id="d_parent",
        reflection_lm="openai/model",
        max_metric_calls=10,
        cfg=configuration.require_config(),
    )
    assert result.deployment_id == "d_best" and result.score == 0.9
    assert result.input_fields is None
    assert result.output_fields is None
    assert result.metadata_unavailable_reason == "artifact_unavailable"


def test_old_server_signature_404_does_not_discard_successful_optimization(monkeypatch):
    monkeypatch.setattr(
        configuration,
        "require_config",
        lambda: configuration.Config(api_key="test", endpoint="https://e", program_id="p_0123456789Ab"),
    )
    real_client = httpx.Client
    monkeypatch.setattr(
        optimization.httpx,
        "Client",
        lambda **kwargs: real_client(
            transport=httpx.MockTransport(lambda request: httpx.Response(404)),
            **kwargs,
        ),
    )
    monkeypatch.setattr(optimization, "_run_optimization", lambda *args, **kwargs: ("d_best", 0.9, "op_run"))
    prepared = authored.PreparedOptimize(b"run", None, {}, authored.OptimizeFacts(), {})

    result = optimization.optimize_authored(
        prepared,
        optimizer="gepa",
        deployment_id="d_parent",
        reflection_lm="openai/model",
        max_metric_calls=10,
        cfg=configuration.require_config(),
    )

    assert result.deployment_id == "d_best" and result.score == 0.9
    assert result.deployment_signature is None
    assert result.input_fields is None


def test_optimize_transport_failure_reading_result_signature_keeps_completed_result(monkeypatch):
    monkeypatch.setattr(optimization, "_build_optimization_bundle", lambda *args, **kwargs: b"run")
    monkeypatch.setattr(optimization, "_run_optimization", lambda *args, **kwargs: ("d_best", 0.9, "op_run"))
    monkeypatch.setattr(
        optimization._deployments,
        "get_signature",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            httpx.ReadError("connection closed", request=httpx.Request("GET", "https://e"))
        ),
    )

    def metric(gold, pred, trace, pred_name, pred_trace):
        return True

    result = cmpnd.Client(api_key="test", endpoint="https://e").optimize_deployment(
        "d_parent",
        optimizer="gepa",
        trainset=[],
        valset=[],
        metric=metric,
        reflection_lm="openai/model",
        max_metric_calls=10,
    )

    assert result.deployment_id == "d_best" and result.score == 0.9
    assert result.deployment_signature is None
    assert result.input_fields is None


def test_optimize_authored_transport_failure_reading_result_signature_keeps_completed_result(monkeypatch):
    monkeypatch.setattr(
        configuration,
        "require_config",
        lambda: configuration.Config(api_key="test", endpoint="https://e", program_id="p_0123456789Ab"),
    )
    monkeypatch.setattr(optimization.deployment, "deploy_bundle_under", lambda *args, **kwargs: "d_parent")
    monkeypatch.setattr(optimization, "_run_optimization", lambda *args, **kwargs: ("d_best", 0.9, "op_run"))
    monkeypatch.setattr(
        optimization._deployments,
        "get_signature",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            httpx.RemoteProtocolError("connection closed", request=httpx.Request("GET", "https://e"))
        ),
    )
    prepared = authored.PreparedOptimize(b"run", b"program", {}, authored.OptimizeFacts(), {})

    result = optimization.optimize_authored(
        prepared,
        optimizer="gepa",
        reflection_lm="openai/model",
        max_metric_calls=10,
        cfg=configuration.require_config(),
    )

    assert result.deployment_id == "d_best" and result.score == 0.9
    assert result.deployment_signature is None
    assert result.input_fields is None
