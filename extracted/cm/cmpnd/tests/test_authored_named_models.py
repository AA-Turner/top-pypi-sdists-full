"""Authored optimize files declare the named models their callables select.

The source file is imported in a real child process. The CLI then sends the child's
validated declaration through its ordinary optimize request, without passing a provider
credential or destination from the author machine.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from cmpnd import authored, configuration, optimization
from cmpnd.cli.commands import top
from cmpnd_ingest.endpoints import Endpoints
from tests._deployment_signature_helpers import available_signature

_AUTHORED_JUDGE = """import dspy

lms = {
    "critic": dspy.LM("openai/gpt-4o-mini", temperature=0.2, max_tokens=768),
}

trainset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]
valset = [dspy.Example(question="3+3", answer="6").with_inputs("question")]

def metric(gold, pred, trace, pred_name=None, pred_trace=None, lms=None):
    return dspy.Prediction(score=1.0, feedback="ok")

def proposer(candidate, reflective_dataset, components, lms=None):
    return {}
"""


def _source(tmp_path: Path, contents: str = _AUTHORED_JUDGE) -> Path:
    path = tmp_path / "judge_metric.py"
    path.write_text(contents)
    return path


def _parse_optimize(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers()
    top.register(subparsers)
    return parser.parse_args(argv)


def test_real_child_import_returns_only_the_authored_named_model_declaration(tmp_path: Path):
    """The subprocess reads a real ``dspy.LM`` but returns its safe wire projection."""
    prepared = authored.prepare_optimize_file(_source(tmp_path), optimizer="gepa", program_allowed=False)

    assert prepared.facts.lms == {
        "critic": {
            "model": "openai/gpt-4o-mini",
            "protocol": "chat_completions",
            "sampling": {"temperature": 0.2, "max_tokens": 768},
        }
    }
    assert prepared.facts.proposer_entrypoint == "proposer"


def test_real_cli_request_carries_file_bound_models_for_a_deployment_id(tmp_path: Path, monkeypatch):
    """A metric and proposer can select the file's model while reusing a deployment."""
    source = _source(tmp_path)
    args = _parse_optimize(
        [
            "optimize",
            "gepa",
            str(source),
            "--deployment-id",
            "d_parent",
            "--reflection-model",
            "openai/gpt-4o",
            "--max-metric-calls",
            "1",
        ]
    )
    received: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and request.url.path == "/api/v1/deployments/d_parent/optimize/gepa":
            received.append(json.loads(request.content))
            return httpx.Response(
                201,
                json={"optimization_id": "op_test", "upload_url": "https://cmpnd.test/upload", "upload_method": "PUT"},
            )
        if request.method == "PUT" and request.url.path == "/upload":
            return httpx.Response(204)
        if request.method == "GET" and request.url.path == "/api/v1/deployments/d_parent/optimize/gepa/op_test":
            return httpx.Response(
                200,
                json={"status": "completed", "best_score": 1.0, "result_deployment_id": "d_best"},
            )
        if request.method == "GET" and request.url.path == "/api/v1/deployments/d_best/signature":
            return httpx.Response(200, json=available_signature("d_best"))
        raise AssertionError(f"unexpected request: {request.method} {request.url}")

    real_client = httpx.Client
    monkeypatch.setattr(
        optimization.httpx, "Client", lambda **kwargs: real_client(transport=httpx.MockTransport(handler))
    )
    monkeypatch.setattr(optimization, "_refuse_conflicting_members", lambda *_args: None)
    monkeypatch.setattr(optimization, "_deployment_signature_facts", lambda *_args: None)
    monkeypatch.setattr(configuration, "_config", None)

    top.cmd_optimize(
        SimpleNamespace(
            _api_key="ct_test",
            _endpoint="https://cmpnd.test",
            endpoints=Endpoints("https://cmpnd.test"),
        ),
        args,
    )

    assert received == [
        {
            "data": "upload",
            "config": {
                "reflection_model": "openai/gpt-4o",
                "lms": {
                    "critic": {
                        "model": "openai/gpt-4o-mini",
                        "protocol": "chat_completions",
                        "sampling": {"temperature": 0.2, "max_tokens": 768},
                    }
                },
                "max_metric_calls": 1,
                "seed": 0,
            },
        }
    ]
    assert "ct_test" not in json.dumps(received)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"lms": {"another": "openai/gpt-4o"}},
        {"config": {"lms": {"another": {"model": "openai/gpt-4o"}}}},
    ],
)
def test_explicit_named_models_do_not_override_the_file_binding(tmp_path: Path, kwargs: dict[str, object]):
    """The file and the caller cannot give different answers for one binding set."""
    prepared = authored.prepare_optimize_file(_source(tmp_path), optimizer="gepa", program_allowed=False)

    with pytest.raises(ValueError, match="lms"):
        optimization.optimize_authored(
            prepared,
            optimizer="gepa",
            deployment_id="d_parent",
            reflection_lm="openai/gpt-4o",
            max_metric_calls=1,
            **kwargs,
            cfg=configuration.Config(api_key="ct_test", endpoint="http://serve.test"),
        )


def test_a_non_mapping_file_binding_is_refused_by_the_import_child(tmp_path: Path):
    """The validation happens before staging can upload the file's source."""
    source = _AUTHORED_JUDGE.replace(
        'lms = {\n    "critic": dspy.LM("openai/gpt-4o-mini", temperature=0.2, max_tokens=768),\n}',
        'lms = "critic"',
    )

    with pytest.raises(authored.SourceCheckError, match="lms must be a mapping"):
        authored.prepare_optimize_file(_source(tmp_path, source), optimizer="gepa", program_allowed=False)


def test_a_child_refuses_a_key_on_a_file_bound_model(tmp_path: Path):
    """The child returns a declaration only when it holds no author-side authority."""
    source = _AUTHORED_JUDGE.replace(
        "temperature=0.2, max_tokens=768",
        'temperature=0.2, max_tokens=768, api_key="author-supplied"',
    )

    with pytest.raises(authored.SourceCheckError, match="api_key") as refused:
        authored.prepare_optimize_file(_source(tmp_path, source), optimizer="gepa", program_allowed=False)
    assert "author-supplied" not in str(refused.value)


def test_a_child_accepts_an_address_on_a_file_bound_model_and_sends_none(tmp_path: Path):
    source = _AUTHORED_JUDGE.replace(
        "temperature=0.2, max_tokens=768",
        'temperature=0.2, max_tokens=768, api_base="https://gw.example.test/v1"',
    )
    prepared = authored.prepare_optimize_file(_source(tmp_path, source), optimizer="gepa", program_allowed=False)
    assert "gw.example.test" not in json.dumps(prepared.facts.lms)


def test_an_empty_file_binding_still_refuses_a_second_declaration(tmp_path: Path):
    """An empty mapping is an authored answer, distinct from an unbound name."""
    source = _AUTHORED_JUDGE.replace(
        'lms = {\n    "critic": dspy.LM("openai/gpt-4o-mini", temperature=0.2, max_tokens=768),\n}',
        "lms = {}",
    )
    prepared = authored.prepare_optimize_file(_source(tmp_path, source), optimizer="gepa", program_allowed=False)
    assert prepared.facts.lms == {}

    with pytest.raises(ValueError, match="lms"):
        optimization.optimize_authored(
            prepared,
            optimizer="gepa",
            deployment_id="d_parent",
            reflection_lm="openai/gpt-4o",
            lms={},
            max_metric_calls=1,
            cfg=configuration.Config(api_key="ct_test", endpoint="http://serve.test"),
        )
