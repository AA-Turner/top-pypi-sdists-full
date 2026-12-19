"""A hosted GEPA run refuses a ``batch_sampler`` it would otherwise ignore.

A local ``dspy.GEPA`` takes ``gepa_kwargs={"batch_sampler": ...}``: GEPA's default
``"epoch_shuffled"`` or an object with ``next_minibatch_ids(loader, state)``. A hosted run
samples every minibatch with the epoch sampler, so a sampler object of the user's would
never run. Both hosted entry points say so before anything reaches the network:
``Client.optimize_deployment``'s ``config`` and the file ``cmpnd optimize gepa`` stages.
GEPA's default, stated or left out, still runs, and a local run keeps its sampler.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest import mock

import dspy as _dspy
import httpx
import pytest
from dspy.utils.dummies import DummyLM

import cmpnd
from cmpnd import authored, optimization

# DSPy's stubs type these calls narrower than DSPy runs them.
dspy: Any = _dspy


class FirstIdsSampler:
    """A user's sampler: GEPA's ``BatchSampler`` protocol, recording each call."""

    def __init__(self, k: int = 2) -> None:
        self.k = k
        self.calls = 0

    def next_minibatch_ids(self, loader: Any, state: Any) -> list[Any]:
        self.calls += 1
        return list(loader.all_ids())[: self.k]


def _feedback_metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=0.0, feedback="say better")


def _no_network(monkeypatch: pytest.MonkeyPatch) -> list[httpx.Request]:
    """Fail any request any ``httpx.Client`` sends, and record that it tried."""
    sent: list[httpx.Request] = []

    def send(self: httpx.Client, request: httpx.Request, **kwargs: Any) -> httpx.Response:
        sent.append(request)
        raise AssertionError(f"reached the network: {request.method} {request.url}")

    monkeypatch.setattr(httpx.Client, "send", send)
    return sent


def _optimize_deployment(config: dict[str, Any], target: Any = "d_0123456789ab") -> None:
    cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000").optimize_deployment(
        target,
        optimizer="gepa",
        trainset=[],
        valset=[],
        metric=_feedback_metric,
        reflection_lm="openai/gpt-4o",
        max_metric_calls=60,
        config=config,
    )


# -- Client.optimize_deployment ---------------------------------------------------


@pytest.mark.parametrize("sampler", [FirstIdsSampler(), None, "uniform"], ids=["object", "None", "unknown name"])
def test_a_sampler_other_than_gepas_default_is_refused_before_any_request(monkeypatch, sampler):
    sent = _no_network(monkeypatch)
    with pytest.raises(ValueError) as refused:
        _optimize_deployment({"batch_sampler": sampler})
    assert "batch_sampler" in str(refused.value)
    assert "uniformly" in str(refused.value)
    assert sent == []


def test_a_program_address_is_refused_before_it_resolves(monkeypatch):
    """A ``cmpnd.ProgramAddress`` resolves to a deployment with a request, so the
    sampler is checked before the address is."""
    sent = _no_network(monkeypatch)
    with pytest.raises(ValueError) as refused:
        address = cmpnd.ProgramAddress.parse("support-bot:prod")
        _optimize_deployment({"batch_sampler": FirstIdsSampler()}, target=address)
    assert "batch_sampler" in str(refused.value)
    assert sent == []


@pytest.mark.parametrize("config", [{}, {"batch_sampler": "epoch_shuffled"}], ids=repr)
def test_gepas_default_sampler_runs_and_is_not_sent(monkeypatch, config):
    """``"epoch_shuffled"`` is what a hosted run does anyway. The optimizer takes no
    ``batch_sampler`` key, so the SDK reads the default and sends nothing for it."""
    with (
        mock.patch.object(optimization, "_deployment_signature_facts", autospec=True, return_value=None),
        mock.patch.object(
            optimization, "_run_optimization", autospec=True, side_effect=RuntimeError("reached the step loop")
        ) as run,
    ):
        with pytest.raises(RuntimeError, match="reached the step loop"):
            _optimize_deployment(config)
    assert "batch_sampler" not in run.call_args.kwargs["config"]


# -- cmpnd optimize gepa <file> ---------------------------------------------------

_TASK = """import dspy

dspy.configure(lm=dspy.LM("openai/gpt-4o-mini"))
program = dspy.Predict("question -> answer")
trainset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]
valset = [dspy.Example(question="3+3", answer="6").with_inputs("question")]


def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=float(gold.answer == pred.answer), feedback="")


class FirstIdsSampler:
    def next_minibatch_ids(self, loader, state):
        return list(loader.all_ids())[:2]

"""


def _task(tmp_path: Path, gepa: str) -> Path:
    file = tmp_path / "task.py"
    file.write_text(_TASK + gepa + "\n")
    return file


def test_a_file_whose_dspy_gepa_holds_a_sampler_is_refused_naming_it(tmp_path, monkeypatch):
    sent = _no_network(monkeypatch)
    file = _task(
        tmp_path,
        'gepa = dspy.GEPA(metric=metric, auto="light", reflection_minibatch_size=None,\n'
        '                 reflection_lm=dspy.LM("openai/gpt-4o"),\n'
        '                 gepa_kwargs={"batch_sampler": FirstIdsSampler()})',
    )
    with pytest.raises(authored.SourceCheckError) as refused:
        authored.prepare_optimize_file(file, optimizer="gepa")
    assert "batch_sampler" in str(refused.value)
    assert "uniformly" in str(refused.value)
    assert sent == []


@pytest.mark.parametrize(
    "gepa",
    [
        "",
        'gepa = dspy.GEPA(metric=metric, auto="light", reflection_lm=dspy.LM("openai/gpt-4o"))',
        'gepa = dspy.GEPA(metric=metric, auto="light", reflection_lm=dspy.LM("openai/gpt-4o"),\n'
        '                 gepa_kwargs={"batch_sampler": "epoch_shuffled"})',
    ],
    ids=["no dspy.GEPA", "no batch_sampler", "epoch_shuffled"],
)
def test_a_file_with_gepas_default_sampler_is_staged(tmp_path, gepa):
    prepared = authored.prepare_optimize_file(_task(tmp_path, gepa), optimizer="gepa")
    assert prepared.facts.metric_entrypoint == "metric"


# -- a local run ------------------------------------------------------------------


def _propose(candidate, reflective_dataset, components_to_update):
    return {c: candidate[c] + " better" for c in components_to_update}


def test_a_local_run_keeps_its_sampler(monkeypatch):
    """``client.optimize_program`` runs ``dspy.GEPA`` in this process, where GEPA calls
    the user's sampler for each minibatch. Nothing in the SDK refuses it. The run's
    side requests (dataset sync) fail here, and a local run carries on past them."""
    _no_network(monkeypatch)
    sampler = FirstIdsSampler()
    lm = DummyLM({"": {"answer": "5"}})
    examples = [dspy.Example(question=str(i), answer=str(i)).with_inputs("question") for i in range(4)]
    gepa = dspy.GEPA(
        metric=_feedback_metric,
        max_metric_calls=20,
        instruction_proposer=_propose,
        reflection_minibatch_size=None,
        gepa_kwargs={"batch_sampler": sampler},
    )
    program = cmpnd.Program("sampler-qa", module=dspy.Predict("question -> answer"), lm=lm)
    with mock.patch("cmpnd.exporter_http.BatchExporter", autospec=True) as exporter_class:
        # The local run's traces and run record go nowhere.
        exporter = exporter_class.return_value
        exporter.export_optimization_start.return_value = "op_test"
        exporter.resolve_program_name.return_value = None
        exporter.flush.return_value = True
        # A key and endpoint of its own, so the exporter pool holds no real exporter for them.
        with cmpnd.Client(api_key="ct_local_sampler", endpoint="http://local-sampler.invalid") as client:
            client.optimize_program(program, gepa, trainset=examples, valset=examples)
    assert sampler.calls > 0
