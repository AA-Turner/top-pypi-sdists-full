"""CMP-323: enrich_from_program is the single source of truth for the
optimization_run identity/dataset/config fields, shared by the in-process
dspy.GEPA monkeypatch and the deploy-driven GEPA path. This pins its contract
directly (the patch path is covered separately via test_gepa_integration /
test_tracked_gepa)."""

import types

import pytest

pytest.importorskip("dspy")

import dspy  # noqa: E402

from cmpnd.optimizers import tracker  # noqa: E402

requires_flex = pytest.mark.skipif(not hasattr(dspy, "Flex"), reason="dspy.Flex is unavailable in this DSPy version")


def _metric(gold, pred, trace=None):  # noqa: ARG001
    return 1.0


def _student_and_data():
    student = dspy.Predict("question -> answer")
    trainset = [
        dspy.Example(question="2+2?", answer="4").with_inputs("question"),
        dspy.Example(question="3+1?", answer="4").with_inputs("question"),
    ]
    valset = [dspy.Example(question="9-4?", answer="5").with_inputs("question")]
    return student, trainset, valset


def test_enrich_populates_identity_dataset_and_config():
    student, trainset, valset = _student_and_data()
    trk = tracker.OptimizationTracker(optimizer_type="GEPA", program_name="")

    tracker.enrich_from_program(
        trk,
        student=student,
        trainset=trainset,
        valset=valset,
        lm=types.SimpleNamespace(model="openai/gpt-4o-mini"),
        reflection_lm=types.SimpleNamespace(model="openai/gpt-4o"),
        config={"auto": "light", "seed": 7},
        metric_fn=_metric,
        max_metric_calls=200,
    )

    assert trk.program_name == "Predict"
    # Grouping hashes computed from the live program / data. The run names its program
    # by id, so it holds no program signature hash.
    assert not hasattr(trk, "program_signature_hash")
    assert trk.component_signature_hash
    assert trk.trainset_hash and trk.valset_individual_hash
    # Combined hash (train+val) differs from the trainset-only hash.
    assert trk.dataset_hash == trk.valset_hash
    assert trk.dataset_hash != trk.trainset_hash
    # Model + metric identity.
    assert trk.model_name == "openai/gpt-4o-mini"
    assert trk.reflection_model_name == "openai/gpt-4o"
    assert trk.metric_name == "_metric"
    assert trk.metric_hash
    assert trk.max_metric_calls == 200
    # Config carries the caller's keys plus the components list.
    assert trk.config["auto"] == "light"
    assert trk.config["seed"] == 7
    assert isinstance(trk.config["components"], list) and trk.config["components"]
    # Datasets retained for the finalize() payload.
    assert trk._trainset and trk._valset
    # Not started — enrich is pure field population.
    assert trk.optimization_run_id is None
    assert trk._started is False


def test_enrich_without_valset_uses_trainset_for_both():
    student, trainset, _ = _student_and_data()
    trk = tracker.OptimizationTracker(optimizer_type="GEPA", program_name="")

    tracker.enrich_from_program(trk, student=student, trainset=trainset, valset=None)

    # valset defaults to trainset → combined hash collapses to the trainset hash.
    assert trk.dataset_hash == trk.trainset_hash
    assert trk.valset_individual_hash == trk.trainset_hash


def test_enrich_retains_each_models_reasoning_effort_without_credentials():
    student, trainset, _ = _student_and_data()
    trk = tracker.OptimizationTracker(optimizer_type="GEPA", program_name="")
    tracker.enrich_from_program(
        trk,
        student=student,
        trainset=trainset,
        lm=types.SimpleNamespace(model="provider/model", kwargs={"reasoning_effort": "none", "api_key": "secret"}),
        reflection_lm=types.SimpleNamespace(model="provider/model", kwargs={"reasoning_effort": "high"}),
    )
    assert trk.config["model_reasoning_effort"] == "none"
    assert trk.config["reflection_sampling"]["reasoning_effort"] == "high"
    assert "secret" not in str(trk.config)


class _FlexProgram(dspy.Module):
    """A program with one `dspy.Flex` (code) and one ordinary predictor (prose)."""

    def __init__(self):
        super().__init__()
        self.flex = dspy.Flex("trace -> failure_modes: list[str]")
        self.judge = dspy.Predict("question -> answer")


class _Nested(dspy.Module):
    def __init__(self):
        super().__init__()
        self.inner = _FlexProgram()


@requires_flex
def test_enrich_types_each_flex_as_code_under_its_candidate_key():
    """dspy's GEPA keys a Flex's candidate by its parameter path, so the type map must use
    the same key or serve renders the source as prose."""
    _, trainset, _ = _student_and_data()
    trk = tracker.OptimizationTracker(optimizer_type="gepa", program_name="")

    tracker.enrich_from_program(trk, student=_FlexProgram(), trainset=trainset)

    assert trk.component_types == {"flex": "code"}
    assert trk.to_api_dict()["component_types"] == {"flex": "code"}


@requires_flex
def test_code_component_types_uses_the_nested_parameter_path():
    assert tracker.code_component_types(_Nested()) == {"inner.flex": "code"}


def test_a_program_without_flex_sends_no_component_types():
    """Absent, not empty: an absent entry already means "instruction" to serve."""
    student, trainset, _ = _student_and_data()
    trk = tracker.OptimizationTracker(optimizer_type="gepa", program_name="")

    tracker.enrich_from_program(trk, student=student, trainset=trainset)

    assert trk.component_types == {}
    assert "component_types" not in trk.to_api_dict()


def test_code_component_types_tolerates_a_non_dspy_object():
    assert tracker.code_component_types(object()) == {}
