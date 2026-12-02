"""A hosted run takes dspy.GEPA's search settings by their dspy.GEPA names.

``config`` carries ``component_selector``, ``skip_perfect_score``, ``perfect_score``,
``use_merge``, ``max_merge_invocations`` and ``add_format_failure_as_feedback`` to the
optimizer as the values a local ``dspy.GEPA`` acts on. A value a local run accepts is
accepted, and one it refuses or fails on is refused before any network call, with the
local run's own error. A setting left out means DSPy's default, which the engine applies
(``optimizer/gepa/config_test.go`` pins the same values).
"""

from __future__ import annotations

import inspect
import json
import sys
from typing import Any

import dspy as _dspy
import pytest
from dspy.utils.dummies import DummyLM

import cmpnd
from cmpnd import optimization

try:
    from dspy.clients.engines.dummy_engine import DummyEngine
except ImportError:  # DSPy < 3.4 scripts DummyLM without an engine to subclass.
    DummyEngine = None

#: The parity test scripts a local run through a DummyLM engine, which DSPy has from 3.4.
needs_engines = pytest.mark.skipif(DummyEngine is None, reason="needs DSPy>=3.4 (DummyLM engines)")

# DSPy's stubs type these calls narrower than DSPy runs them.
dspy: Any = _dspy

# dspy.GEPA's defaults, as the engine applies them to a setting the config leaves out.
DSPY_DEFAULTS = {
    "component_selector": "round_robin",
    "skip_perfect_score": True,
    "perfect_score": 1.0,
    "use_merge": True,
    "max_merge_invocations": 5,
    "add_format_failure_as_feedback": False,
}


def _feedback_metric(gold, pred, trace, pred_name, pred_trace):
    return None


def _optimize(config: dict[str, Any]) -> None:
    cmpnd.Client(api_key="ct_test_key", endpoint="http://localhost:3000").optimize_deployment(
        "d_0123456789ab",
        optimizer="gepa",
        trainset=[],
        valset=[],
        metric=_feedback_metric,
        reflection_lm="openai/gpt-4o",
        max_metric_calls=60,
        config=config,
    )


def test_the_defaults_are_dspys():
    # DSPy's own __init__, even while an earlier test's auto_instrument() wraps it.
    init = getattr(dspy.GEPA, "_cmpnd_original_init", dspy.GEPA.__init__)
    parameters = inspect.signature(init).parameters
    assert {name: parameters[name].default for name in DSPY_DEFAULTS} == DSPY_DEFAULTS


if DummyEngine is not None:

    class _ProbeEngine(DummyEngine):
        """Answers "good" once the instruction holds "better", which the proposer adds, so a
        run accepts a reflective candidate and reaches every setting GEPA reads."""

        def _complete_messages(self, messages):
            system = " ".join(m["content"] for m in messages if m["role"] == "system")
            self.owner.answers = {"": {"a": "good" if "better" in system else "bad"}}
            return super()._complete_messages(messages)


def _probe_metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0 if pred.a == "good" else 0.0, feedback="say better")


def _probe_proposer(candidate, reflective_dataset, components_to_update):
    return {c: candidate[c] + " better" for c in components_to_update}


def _dspy_gepa(settings: dict[str, Any]) -> tuple[str, Any]:
    """What a local dspy.GEPA run makes of ``settings``: its candidates and their parents,
    or the error it raised."""
    lm = DummyLM({"": {"a": "bad"}})
    lm._engine_spec = _ProbeEngine(lm)  # pyright: ignore[reportAttributeAccessIssue]
    examples = [dspy.Example(q=str(i), a="good").with_inputs("q") for i in range(6)]
    try:
        with dspy.context(lm=lm):
            gepa = dspy.GEPA(
                metric=_probe_metric,
                max_metric_calls=60,
                instruction_proposer=_probe_proposer,
                reflection_minibatch_size=2,
                track_stats=True,
                **settings,
            )
            result = gepa.compile(dspy.Predict("q -> a"), trainset=examples, valset=examples).detailed_results
    except Exception as e:
        return "refused", e
    return "ran", ([c.predictors()[0].signature.instructions for c in result.candidates], result.parents)


_NAN, _INF = float("nan"), float("inf")


@needs_engines
@pytest.mark.parametrize(
    "settings",
    [
        {},
        {"skip_perfect_score": None},
        {"skip_perfect_score": "yes"},
        {"skip_perfect_score": 0},
        {"use_merge": None},
        {"use_merge": "no"},
        {"add_format_failure_as_feedback": None},
        {"add_format_failure_as_feedback": 1},
        {"perfect_score": None},
        {"perfect_score": None, "skip_perfect_score": False},
        {"perfect_score": None, "skip_perfect_score": None},
        {"perfect_score": "1"},
        {"perfect_score": "1", "skip_perfect_score": False},
        {"perfect_score": True},
        {"perfect_score": 0.5},
        {"perfect_score": _INF},
        {"perfect_score": _NAN},
        {"perfect_score": -_INF},
        {"perfect_score": 10**400},
        {"perfect_score": -(10**400)},
        {"perfect_score": _INF, "skip_perfect_score": False},
        {"max_merge_invocations": None},
        {"max_merge_invocations": None, "use_merge": False},
        {"max_merge_invocations": None, "use_merge": None},
        {"max_merge_invocations": "5"},
        {"max_merge_invocations": 2.5},
        {"max_merge_invocations": -1},
        {"max_merge_invocations": 0},
        {"max_merge_invocations": _INF},
        {"max_merge_invocations": _NAN},
        {"max_merge_invocations": 10**400},
        {"component_selector": None},
        {"component_selector": 3},
        {"component_selector": "all"},
        {"component_selector": "random"},
    ],
    ids=repr,
)
def test_the_sdk_accepts_and_refuses_what_dspy_gepa_does(settings):
    """Run each setting through ``dspy.GEPA`` itself and through the SDK's check.

    A value a local run accepts, the SDK accepts, and what it sends makes the same local
    run: the same candidates with the same parents. A value a local run refuses or fails
    on, the SDK refuses with the local run's own error.
    """
    local, answer = _dspy_gepa(settings)
    sent = dict(settings)
    try:
        optimization._check_gepa_settings(sent)
    except (TypeError, ValueError) as refused:
        assert local == "refused", f"the SDK refused {settings!r}, which dspy.GEPA ran: {refused}"
        assert str(answer) in str(refused)
        return
    assert local == "ran", f"the SDK accepted {settings!r}, which dspy.GEPA refused: {answer}"
    assert _dspy_gepa(sent) == (local, answer), f"{settings!r} became {sent!r}, which runs differently"
    json.dumps(sent, allow_nan=False)  # what the SDK sends is plain JSON


@pytest.mark.parametrize(
    ("perfect_score", "sent"),
    [
        (_INF, {"skip_perfect_score": False}),
        (_NAN, {"skip_perfect_score": False}),
        (10**400, {"skip_perfect_score": False}),
        (-_INF, {"perfect_score": -sys.float_info.max}),
        (-(10**400), {"perfect_score": -sys.float_info.max}),
    ],
    ids=repr,
)
def test_a_non_finite_perfect_score_is_sent_as_the_setting_it_means(perfect_score, sent):
    """No finite score reaches inf or nan, so GEPA never skips a parent, and every finite
    score reaches -inf, so it always does. The parity run cannot tell -inf's stand-in from
    any other bound below its scores, so this pins the bound itself."""
    config = {"perfect_score": perfect_score}
    optimization._check_gepa_settings(config)
    assert config == sent


def test_a_selector_object_is_the_one_value_a_hosted_run_cannot_take():
    with pytest.raises(ValueError, match="a selector object is code"):
        optimization._check_gepa_settings({"component_selector": lambda *a: ["predict"]})


def test_the_settings_reach_the_run_as_written(monkeypatch):
    monkeypatch.setattr(optimization, "_deployment_signature_facts", lambda *args: None)
    sent: dict[str, Any] = {}

    def run(*_args: Any, config: dict[str, Any], **_kwargs: Any):
        sent.update(config)
        raise RuntimeError("reached the step loop")

    monkeypatch.setattr(optimization, "_run_optimization", run)
    with pytest.raises(RuntimeError, match="reached the step loop"):
        _optimize(
            {
                "component_selector": "all",
                "skip_perfect_score": None,
                "perfect_score": None,
                "use_merge": 1,
                "max_merge_invocations": 2.5,
                "add_format_failure_as_feedback": "yes",
            }
        )
    # Each reaches the run as the value dspy.GEPA acts on. A None skip_perfect_score is
    # False, so the perfect_score it would gate is never read and leaves.
    settings = {
        "component_selector": "all",
        "skip_perfect_score": False,
        "use_merge": True,
        "max_merge_invocations": 3,
        "add_format_failure_as_feedback": True,
    }
    assert {key: sent[key] for key in sent if key in DSPY_DEFAULTS} == settings
