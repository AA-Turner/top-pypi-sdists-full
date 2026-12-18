"""A locally tracked GEPA run records the dspy.GEPA settings a hosted run records.

A hosted run's config states every search setting it ran with, defaults included
(the optimizer's ``effectiveConfig``). A local run records the same keys, read from
the ``dspy.GEPA`` the user built, so two local runs that differ only in minibatch
size or batch sampler read differently on the platform. These drive a real
``dspy.GEPA`` through the tracked compile, with the search itself stubbed, and read
the config off the record the real exporter PUTs.
"""

from __future__ import annotations

import json
import warnings
from typing import Any

import httpx
import pytest

from tests._exporter_helpers import decode_body

pytest.importorskip("dspy")

import dspy  # noqa: E402

from cmpnd import _gepa_patch  # noqa: E402
from cmpnd.configuration import Config  # noqa: E402
from cmpnd.exporter import BatchExporter  # noqa: E402
from cmpnd.optimizers import gepa_settings  # noqa: E402

RESERVE_PATH = "/api/v1/optimizations/reserve"
RUN_ID = "op_SETTINGS0001"


def _metric(gold, pred, trace=None, pred_name=None, pred_trace=None):  # noqa: ARG001
    return 1.0


def _reflection_lm() -> dspy.LM:
    return dspy.LM(model="openai/gpt-4o", api_key="unused", temperature=1.0, max_tokens=32000)


def _trainset() -> list[dspy.Example]:
    return [
        dspy.Example(question="2+2?", answer="4").with_inputs("question"),
        dspy.Example(question="3+1?", answer="4").with_inputs("question"),
    ]


class FailureWeightedSampler:
    """A batch sampler of the user's, which reports its own minibatch size."""

    def __init__(self, minibatch_size: int) -> None:
        self.minibatch_size = minibatch_size

    def next_minibatch_ids(self, loader: Any, state: Any) -> list[Any]:  # noqa: ARG002
        return []


class UnsizedSampler:
    """A batch sampler that says nothing of its size."""

    def next_minibatch_ids(self, loader: Any, state: Any) -> list[Any]:  # noqa: ARG002
        return []


class LenientAcceptance:
    def should_accept(self, *args: Any) -> bool:  # noqa: ARG002
        return True


def _recorded_config(gepa: dspy.GEPA) -> dict[str, Any]:
    """The config of the record a tracked compile of ``gepa`` PUTs when it starts."""
    puts: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == RESERVE_PATH:
            return httpx.Response(201, json={"optimization_run_id": RUN_ID})
        if request.method == "PUT" and request.url.path == f"/api/v1/optimizations/{RUN_ID}":
            puts.append(decode_body(request))
        return httpx.Response(200, json={"optimization_run_id": RUN_ID})

    config = Config(api_key="test", endpoint="http://localhost:9999")
    exporter = BatchExporter(config, transport=httpx.MockTransport(handler))
    student = dspy.Predict("question -> answer")
    try:
        _gepa_patch._run_tracked_compile(
            gepa,
            student,
            trainset=_trainset(),
            valset=None,
            run_original=lambda: student,
            client_config=config,
            exporter_override=exporter,
        )
    finally:
        exporter.shutdown()
    assert puts, "the tracked compile should PUT the run record"
    return puts[0]["config"]


def test_a_default_run_records_dspy_gepas_defaults_under_the_hosted_names():
    config = _recorded_config(dspy.GEPA(metric=_metric, auto="light", reflection_lm=_reflection_lm()))

    assert config["auto"] == "light"
    assert config["seed"] == 0
    assert config["reflection_minibatch_size"] == 3
    assert config["candidate_selection_strategy"] == "pareto"
    assert config["component_selector"] == "round_robin"
    assert config["use_merge"] is True
    assert config["max_merge_invocations"] == 5
    assert config["skip_perfect_score"] is True
    assert config["perfect_score"] == 1.0
    assert config["failure_score"] == 0.0
    assert config["add_format_failure_as_feedback"] is False
    assert config["reflection_model"] == "openai/gpt-4o"
    assert config["reflection_sampling"] == {"temperature": 1.0, "max_tokens": 32000}
    assert "batch_sampler" not in config, "a run on GEPA's own sampler records only what it was given"


def test_a_run_records_the_settings_it_was_given():
    config = _recorded_config(
        dspy.GEPA(
            metric=_metric,
            max_metric_calls=120,
            reflection_lm=_reflection_lm(),
            reflection_minibatch_size=6,
            candidate_selection_strategy="current_best",
            use_merge=False,
            max_merge_invocations=2,
            component_selector="all",
            seed=11,
        )
    )

    assert config["max_metric_calls"] == 120
    assert config["reflection_minibatch_size"] == 6
    assert config["candidate_selection_strategy"] == "current_best"
    assert config["use_merge"] is False
    assert config["max_merge_invocations"] == 2
    assert config["component_selector"] == "all"
    assert config["seed"] == 11


def test_a_path_log_dir_is_recorded_as_its_path(tmp_path):
    # The tracker finds checkpoints and its resume sidecar under config["log_dir"],
    # so a pathlib.Path must stay a path, not become its class name.
    config = _recorded_config(dspy.GEPA(metric=_metric, auto="light", reflection_lm=_reflection_lm(), log_dir=tmp_path))

    assert config["log_dir"] == str(tmp_path)


def test_a_sampler_object_is_recorded_by_class_name_with_the_size_it_reports():
    config = _recorded_config(
        dspy.GEPA(
            metric=_metric,
            auto="light",
            reflection_lm=_reflection_lm(),
            reflection_minibatch_size=None,
            gepa_kwargs={
                "batch_sampler": FailureWeightedSampler(minibatch_size=6),
                "acceptance_criterion": LenientAcceptance(),
                "frontier_type": "hybrid",
            },
        )
    )

    assert config["batch_sampler"] == "FailureWeightedSampler"
    assert config["reflection_minibatch_size"] == 6, "GEPA reflects on the sampler's minibatch, not the optimizer's"
    assert config["acceptance_criterion"] == "LenientAcceptance"
    assert config["frontier_type"] == "hybrid"
    assert "callbacks" not in config, "the tracker's own callback is instrumentation, not a setting"


def test_a_sampler_that_reports_no_size_records_none():
    config = _recorded_config(
        dspy.GEPA(
            metric=_metric,
            auto="light",
            reflection_lm=_reflection_lm(),
            reflection_minibatch_size=None,
            gepa_kwargs={"batch_sampler": UnsizedSampler()},
        )
    )

    assert config["batch_sampler"] == "UnsizedSampler"
    assert config["reflection_minibatch_size"] is None


def test_gepas_own_sampler_named_in_gepa_kwargs_takes_the_optimizers_size():
    config = _recorded_config(
        dspy.GEPA(
            metric=_metric,
            auto="light",
            reflection_lm=_reflection_lm(),
            reflection_minibatch_size=None,
            gepa_kwargs={"batch_sampler": "epoch_shuffled"},
        )
    )

    assert config["batch_sampler"] == "epoch_shuffled"
    assert config["reflection_minibatch_size"] == 3, "GEPA sizes its own sampler at 3 when given none"


def test_a_selector_object_and_a_non_finite_score_still_reach_serve_as_json():
    """Serve decodes the record as strict JSON, which has no Infinity, so one setting
    JSON cannot carry would lose the whole record."""

    class FirstComponent:
        def __call__(self, *args: Any) -> list[str]:  # noqa: ARG002
            return []

    config = _recorded_config(
        dspy.GEPA(
            metric=_metric,
            auto="light",
            reflection_lm=_reflection_lm(),
            component_selector=FirstComponent(),
            perfect_score=float("inf"),
        )
    )

    assert config["component_selector"] == "FirstComponent"
    assert config["perfect_score"] == "inf"
    json.dumps(config, allow_nan=False)


def test_tracked_gepa_records_the_same_settings():
    """The deprecated wrapper reads the optimizer it built the same way."""
    from cmpnd.optimizers.gepa import TrackedGEPA

    kwargs: dict[str, Any] = {
        "metric": _metric,
        "auto": "light",
        "reflection_lm": _reflection_lm(),
        "reflection_minibatch_size": None,
        "gepa_kwargs": {"batch_sampler": FailureWeightedSampler(minibatch_size=4)},
    }
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        tracked = TrackedGEPA(**kwargs)
    config = tracked._build_config(dspy.Predict("question -> answer"))

    expected = gepa_settings.recorded_settings(dspy.GEPA(**kwargs))
    assert {key: config[key] for key in expected} == expected
    assert config["batch_sampler"] == "FailureWeightedSampler"
    assert config["reflection_minibatch_size"] == 4
