"""Run attribution arrives with the first export from real DSPy call paths."""

from __future__ import annotations

import asyncio
import dataclasses
from types import SimpleNamespace
from unittest import mock

import dspy
import httpx
import pytest
from dspy.utils.dummies import DummyLM

import cmpnd
from cmpnd import _gepa_patch, configuration, context, models
from cmpnd.callback import CmpndCallback
from cmpnd.exporter import BatchExporter, ExportItem
from cmpnd.optimizers.gepa import TrackedGEPA
from cmpnd.optimizers.gepa_callback import CmpndGEPACallback
from cmpnd.optimizers.tracker import OptimizationTracker
from cmpnd_ingest.bodies import SealedBody, completed_trace_body, trace_start_body
from tests import _traced_run
from tests._exporter_helpers import decode_body


class DirectProgram(dspy.Module):
    def forward(self, question: str):
        return dspy.Prediction(answer=question.upper())

    async def aforward(self, question: str):
        return dspy.Prediction(answer=question.upper())


class NestedProgram(dspy.Module):
    def __init__(self):
        super().__init__()
        self.inner = DirectProgram()

    def forward(self, question: str):
        return self.inner(question=question)


def _attributed(body: dict) -> dict:
    """A trace body with its started fact's attribution read up beside its facts.

    The body carries a trace's links only in its started fact; these tests ask what
    the trace was attributed to, so they read the links flat.
    """
    return {**body, **body["started_fact"]}


@pytest.fixture
def captured(monkeypatch):
    configuration.configure(api_key="test", endpoint="http://localhost:9999")
    monkeypatch.setattr("cmpnd.exporter.ensure_exporter_started", lambda: None)
    exp = mock.create_autospec(BatchExporter, instance=True)
    exp.export_eval_start.return_value = "ev_EVALSTART001"
    exp.export_optimization_start.return_value = "op_OPTSTART0001"
    starts, completed = [], []
    exp.export_trace_start.side_effect = lambda trace: starts.append(_attributed(trace_start_body(trace)))
    exp.export_trace.side_effect = lambda trace: completed.append(_attributed(completed_trace_body(trace)))
    exp.export_trace_finalize.side_effect = lambda trace: completed.append(_attributed(completed_trace_body(trace)))
    monkeypatch.setattr("cmpnd.exporter.get_exporter", lambda: exp)
    monkeypatch.setattr("cmpnd.dataset_sync.check_dataset_exists", lambda _hash: True)
    callback = CmpndCallback()
    yield SimpleNamespace(callback=callback, exporter=exp, starts=starts, completed=completed)
    context.clear_context()
    configuration._config = None


@pytest.fixture
def native_gepa(monkeypatch):
    """Isolate GEPA entrypoints while preserving a caller's installed patch."""
    with monkeypatch.context() as patch:
        patch.setattr(dspy.GEPA, "compile", getattr(dspy.GEPA, "_cmpnd_original_compile", dspy.GEPA.compile))
        patch.setattr(_gepa_patch, "_gepa_patched", False)
        patch.delattr(dspy.GEPA, "_cmpnd_original_compile", raising=False)
        try:
            yield patch
        finally:
            _gepa_patch.unpatch_gepa()


@pytest.fixture
def enclosing_optimizer_claim():
    optimizer = object()
    token = _gepa_patch._tracked_compile_optimizer.set(optimizer)
    try:
        yield optimizer
    finally:
        _gepa_patch._tracked_compile_optimizer.reset(token)


def test_evaluate_workers_receive_eval_and_optimization_ids_before_start(captured):
    callback = captured.callback
    tracker = OptimizationTracker(optimizer_type="gepa", program_name="DirectProgram")
    gepa_callback = CmpndGEPACallback(tracker)
    examples = [dspy.Example(question=str(i), answer=str(i)).with_inputs("question") for i in range(2)]
    evaluate = dspy.Evaluate(devset=examples, metric=lambda _example, _prediction: 1.0, num_threads=2)

    with dspy.context(callbacks=[callback]):
        gepa_callback.on_optimization_start({})
        evaluate(DirectProgram())

    assert len(captured.starts) == 2
    assert all(row["eval_run_id"] == "ev_EVALSTART001" for row in captured.starts)
    assert all(row["optimization_run_id"] == "op_OPTSTART0001" for row in captured.starts)
    assert len(captured.completed) == 2
    assert all(row["eval_run_id"] == "ev_EVALSTART001" for row in captured.completed)


def test_global_compile_starts_run_before_first_rollout(captured):
    program = DirectProgram()
    gepa = SimpleNamespace(max_metric_calls=1, gepa_kwargs={})

    def rollout():
        program(question="hello")
        return program

    with dspy.context(callbacks=[captured.callback]):
        _gepa_patch._run_tracked_compile(gepa, program, trainset=[], valset=[], run_original=rollout)

    assert captured.starts[0]["optimization_run_id"] == "op_OPTSTART0001"
    assert captured.completed[0]["optimization_run_id"] == "op_OPTSTART0001"


@pytest.mark.parametrize("prior_run_id", [None, "op_OUTER0000001"])
@pytest.mark.parametrize("fails", [False, True])
@pytest.mark.parametrize("wrapper", ["global", "tracked"])
def test_gepa_wrappers_restore_run_state_after_compile(
    captured, enclosing_optimizer_claim, prior_run_id, fails, wrapper
):
    captured.callback._active_optimization_run_id = prior_run_id
    context.set_current_optimization_run_id(prior_run_id)
    program = DirectProgram()

    def rollout():
        assert captured.callback._active_optimization_run_id == "op_OPTSTART0001"
        assert context.get_current_optimization_run_id() == "op_OPTSTART0001"
        if fails:
            raise RuntimeError("search failed")
        return program

    with dspy.context(callbacks=[captured.callback]):
        if fails:
            with pytest.raises(RuntimeError, match="search failed"):
                _compile_without_native_events(wrapper, program, rollout)
        else:
            _compile_without_native_events(wrapper, program, rollout)

    captured.exporter.export_optimization_start.assert_called_once()
    assert captured.callback._active_optimization_run_id == prior_run_id
    assert context.get_current_optimization_run_id() == prior_run_id
    assert _gepa_patch._tracked_compile_optimizer.get() is enclosing_optimizer_claim


@pytest.mark.parametrize("wrapper", ["global", "tracked"])
def test_nested_gepa_wrappers_restore_enclosing_run(captured, wrapper):
    captured.exporter.export_optimization_start.side_effect = ["op_OUTER0000001", "op_INNER0000001"]
    program = DirectProgram()

    def inner_rollout():
        assert captured.callback._active_optimization_run_id == "op_INNER0000001"
        return program

    def outer_rollout():
        enclosing_optimizer = _gepa_patch._tracked_compile_optimizer.get()
        _compile_without_native_events(wrapper, program, inner_rollout)
        assert captured.callback._active_optimization_run_id == "op_OUTER0000001"
        assert context.get_current_optimization_run_id() == "op_OUTER0000001"
        assert _gepa_patch._tracked_compile_optimizer.get() is enclosing_optimizer
        return program

    with dspy.context(callbacks=[captured.callback]):
        _compile_without_native_events(wrapper, program, outer_rollout)

    assert captured.callback._active_optimization_run_id is None
    assert context.get_current_optimization_run_id() is None
    assert _gepa_patch._tracked_compile_optimizer.get() is None


def _compile_without_native_events(wrapper, program, rollout):
    if wrapper == "global":
        return _gepa_patch._run_tracked_compile(
            SimpleNamespace(max_metric_calls=1, gepa_kwargs={}),
            program,
            trainset=[],
            valset=[],
            run_original=rollout,
        )
    with pytest.warns(DeprecationWarning):
        optimizer = TrackedGEPA(
            metric=lambda _example, _prediction, trace=None, pred_name=None, pred_trace=None: 1.0,
            max_metric_calls=1,
            reflection_lm=DummyLM([]),
        )
    with mock.patch.object(optimizer._gepa, "compile", autospec=True, side_effect=lambda *args, **kwargs: rollout()):
        return optimizer.compile(program, trainset=[], valset=[])


@pytest.mark.parametrize("wrapper", ["automatic", "tracked", "tracked_under_auto"])
def test_real_gepa_seed_evaluation_starts_with_run_id(captured, native_gepa, wrapper):
    program = dspy.Predict("question -> answer")
    examples = [dspy.Example(question="hello", answer="HELLO").with_inputs("question")]

    def metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
        return dspy.Prediction(score=float(prediction.answer == example.answer), feedback="checked")

    kwargs = dict(metric=metric, max_metric_calls=1, reflection_lm=DummyLM([]), num_threads=1)
    with dspy.context(callbacks=[captured.callback], lm=DummyLM([{"answer": "HELLO"}])):
        if wrapper != "tracked":
            cmpnd.auto_instrument()
        if wrapper.startswith("tracked"):
            with pytest.warns(DeprecationWarning):
                optimizer = TrackedGEPA(**kwargs)
            optimizer.compile(program, trainset=examples, valset=examples)
        else:
            optimizer = dspy.GEPA(**kwargs)
            optimizer.compile(program, trainset=examples, valset=examples)

    assert captured.starts
    assert all(row["optimization_run_id"] == "op_OPTSTART0001" for row in captured.starts)
    captured.exporter.export_optimization_start.assert_called_once()


@pytest.mark.parametrize("track_stats", [None, True])
@pytest.mark.parametrize("wrapper", ["automatic", "tracked"])
def test_real_gepa_keeps_track_stats_as_the_user_set_it(captured, native_gepa, wrapper, track_stats):
    """A tracked compile keeps dspy.GEPA's own default for track_stats, so its result
    carries detailed_results exactly when the user asked for them, as a local run's does."""
    program = dspy.Predict("question -> answer")
    examples = [dspy.Example(question="hello", answer="HELLO").with_inputs("question")]

    def metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
        return dspy.Prediction(score=float(prediction.answer == example.answer), feedback="checked")

    kwargs = dict(metric=metric, max_metric_calls=1, reflection_lm=DummyLM([]), num_threads=1)
    if track_stats is not None:
        kwargs["track_stats"] = track_stats
    native = dspy.GEPA(**kwargs)
    with dspy.context(callbacks=[captured.callback], lm=DummyLM([{"answer": "HELLO"}])):
        if wrapper == "tracked":
            with pytest.warns(DeprecationWarning):
                optimizer = TrackedGEPA(**kwargs)
            gepa = optimizer._gepa
        else:
            cmpnd.auto_instrument()
            optimizer = gepa = dspy.GEPA(**kwargs)
        result = optimizer.compile(program, trainset=examples, valset=examples)

    assert gepa.track_stats == native.track_stats
    assert hasattr(result, "detailed_results") == bool(track_stats)
    captured.exporter.export_optimization_start.assert_called_once()


class Grader(dspy.Module):
    """A judge the metric grades through: a dspy module of its own, on its own model."""

    def __init__(self):
        super().__init__()
        self.judge = dspy.Predict("question, answer -> verdict: str")
        self.judge.set_lm(DummyLM([{"verdict": "right"}] * 8))

    def forward(self, question: str, answer: str):
        return self.judge(question=question, answer=answer)


@pytest.mark.parametrize("wrapper", ["automatic", "tracked"])
def test_real_gepa_tags_the_metrics_judge_trace_and_not_the_rollout(captured, native_gepa, wrapper):
    program = dspy.Predict("question -> answer")
    examples = [dspy.Example(question="hello", answer="HELLO").with_inputs("question")]
    grader = Grader()

    def metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
        verdict = grader(question=example.question, answer=prediction.answer).verdict
        return dspy.Prediction(score=float(verdict == "right"), feedback="graded")

    kwargs = dict(metric=metric, max_metric_calls=1, reflection_lm=DummyLM([]), num_threads=1)
    with dspy.context(callbacks=[captured.callback], lm=DummyLM([{"answer": "HELLO"}] * 8)):
        if wrapper == "tracked":
            with pytest.warns(DeprecationWarning):
                optimizer = TrackedGEPA(**kwargs)
        else:
            cmpnd.auto_instrument()
            optimizer = dspy.GEPA(**kwargs)
        optimizer.compile(program, trainset=examples, valset=examples)

    phases = {(_class_label(row), _phase_label(row)) for row in captured.completed}
    assert ("Grader", "metric") in phases, captured.completed
    assert {phase for module_class, phase in phases if module_class == "Predict"} == {"rollout"}
    # The run hands the optimizer back the metric it was built with.
    assert optimizer_metric(optimizer) is metric
    assert context.get_current_optimization_phase() is None


def _label(row: dict, key: str) -> str | None:
    """The value of one label a trace body's metadata facts leave it with."""
    value = None
    for fact in row.get("metadata_facts") or []:
        labels = fact.get("labels") or {}
        value = (labels.get("set") or {}).get(key, value)
        if key in (labels.get("remove") or []):
            value = None
    return value


def _phase_label(row: dict) -> str | None:
    """The phase label a trace body's metadata facts leave it with."""
    return _label(row, "cmpnd.optimization.phase")


def _class_label(row: dict) -> str | None:
    """The root module's class, which a trace body carries as a label."""
    return _label(row, "dspy.module_class")


class Proposer(dspy.Module):
    """A custom instruction proposer's model step: a dspy module of its own."""

    def __init__(self):
        super().__init__()
        self.rewrite = dspy.Predict("instruction, feedback -> improved_instruction")
        self.rewrite.set_lm(DummyLM([{"improved_instruction": "Answer in capitals."}] * 8))

    def forward(self, instruction: str, feedback: str):
        return self.rewrite(instruction=instruction, feedback=feedback)


@pytest.mark.parametrize("wrapper", ["automatic", "tracked"])
def test_real_gepa_labels_a_custom_proposers_module_trace_reflection(captured, native_gepa, wrapper):
    """A local run's custom proposer is the reflection phase, never a rollout of the run."""
    program = dspy.Predict("question -> answer")
    examples = [dspy.Example(question="hello", answer="HELLO").with_inputs("question")]
    rewrite = Proposer()
    proposed = []

    def propose(candidate, reflective_dataset, components_to_update):
        proposed.append(list(components_to_update))
        return {
            name: rewrite(instruction=candidate[name], feedback="be louder").improved_instruction
            for name in components_to_update
        }

    def metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
        return dspy.Prediction(score=0.5, feedback="half right")

    kwargs = dict(metric=metric, max_metric_calls=4, instruction_proposer=propose, num_threads=1)
    with dspy.context(callbacks=[captured.callback], lm=DummyLM([{"answer": "hello"}] * 32)):
        if wrapper == "tracked":
            with pytest.warns(DeprecationWarning):
                optimizer = TrackedGEPA(**kwargs)
        else:
            cmpnd.auto_instrument()
            optimizer = dspy.GEPA(**kwargs)
        optimizer.compile(program, trainset=examples, valset=examples)

    assert proposed, "GEPA never asked the proposer for a proposal"
    phases = {(_class_label(row), _phase_label(row)) for row in captured.completed}
    assert ("Proposer", "reflection") in phases, phases
    assert {phase for module_class, phase in phases if module_class == "Proposer"} == {"reflection"}
    assert {phase for module_class, phase in phases if module_class == "Predict"} == {"rollout"}
    gepa = optimizer._gepa if isinstance(optimizer, TrackedGEPA) else optimizer
    assert gepa.custom_instruction_proposer is propose
    assert context.get_current_optimization_phase() is None


@pytest.mark.parametrize("wrapper", ["automatic", "tracked"])
def test_real_gepa_labels_the_default_proposers_traces_reflection(captured, native_gepa, wrapper):
    """With no instruction_proposer, DSPy's own proposer is a dspy module, and its
    traces are the reflection phase, never rollouts of the run."""
    program = dspy.Predict("question -> answer")
    examples = [dspy.Example(question="hello", answer="HELLO").with_inputs("question")]

    def metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
        return dspy.Prediction(score=0.5, feedback="half right")

    reflection_lm = DummyLM([{"new_instruction": "Answer in capitals."}] * 8, adapter=dspy.JSONAdapter())
    kwargs = dict(metric=metric, max_metric_calls=4, reflection_lm=reflection_lm, num_threads=1)
    with dspy.context(callbacks=[captured.callback], lm=DummyLM([{"answer": "hello"}] * 32)):
        if wrapper == "tracked":
            with pytest.warns(DeprecationWarning):
                optimizer = TrackedGEPA(**kwargs)
        else:
            cmpnd.auto_instrument()
            optimizer = dspy.GEPA(**kwargs)
        optimizer.compile(program, trainset=examples, valset=examples)

    # DSPy's proposer is a dspy.Predict too, so its traces differ by signature.
    # The proposer's signature name varies by DSPy release, so every trace that
    # is not the program's own counts as a proposal.
    phases = {(row["signature_name"], _phase_label(row)) for row in captured.completed}
    proposal_phases = {phase for signature, phase in phases if signature != "question -> answer"}
    assert proposal_phases == {"reflection"}, phases
    assert {phase for signature, phase in phases if signature == "question -> answer"} == {"rollout"}, phases
    assert context.get_current_optimization_phase() is None


def optimizer_metric(optimizer):
    return (optimizer._gepa if isinstance(optimizer, TrackedGEPA) else optimizer).metric_fn


@dataclasses.dataclass
class GradingMetric:
    """A metric object, as a user may write one: a dataclass, so unhashable."""

    grader: Grader

    def __call__(self, example, prediction, trace=None, pred_name=None, pred_trace=None):
        verdict = self.grader(question=example.question, answer=prediction.answer).verdict
        return dspy.Prediction(score=float(verdict == "right"), feedback="graded")


@pytest.mark.parametrize("wrapper", ["automatic", "tracked"])
def test_real_gepa_tags_the_judge_trace_of_an_unhashable_metric(captured, native_gepa, wrapper):
    program = dspy.Predict("question -> answer")
    examples = [dspy.Example(question="hello", answer="HELLO").with_inputs("question")]
    metric = GradingMetric(Grader())
    with pytest.raises(TypeError):
        hash(metric)

    kwargs = dict(metric=metric, max_metric_calls=1, reflection_lm=DummyLM([]), num_threads=1)
    with dspy.context(callbacks=[captured.callback], lm=DummyLM([{"answer": "HELLO"}] * 8)):
        if wrapper == "tracked":
            with pytest.warns(DeprecationWarning):
                optimizer = TrackedGEPA(**kwargs)
        else:
            cmpnd.auto_instrument()
            optimizer = dspy.GEPA(**kwargs)
        optimizer.compile(program, trainset=examples, valset=examples)

    phases = {(_class_label(row), _phase_label(row)) for row in captured.completed}
    assert ("Grader", "metric") in phases, captured.completed
    assert optimizer_metric(optimizer) is metric


@pytest.mark.parametrize("wrapper", ["global", "tracked"])
def test_a_metric_that_cannot_be_wrapped_still_ends_run_attribution(captured, monkeypatch, wrapper):
    def refuse(_gepa):
        raise RuntimeError("metric not wrappable")

    monkeypatch.setattr(_gepa_patch, "_judge_metric_calls", refuse)
    program = DirectProgram()

    with dspy.context(callbacks=[captured.callback]):
        with pytest.raises(RuntimeError, match="metric not wrappable"):
            _compile_without_native_events(wrapper, program, lambda: program)

    assert captured.callback._active_optimization_run_id is None
    assert context.get_current_optimization_run_id() is None
    assert _gepa_patch._tracked_compile_optimizer.get() is None


def test_tracked_gepa_under_auto_runs_instance_override_and_tracks_distinct_optimizer(captured, native_gepa):
    captured.exporter.export_optimization_start.side_effect = ["op_OUTER0000001", "op_INNER0000001"]
    program = dspy.Predict("question -> answer")
    examples = [dspy.Example(question="hello", answer="HELLO").with_inputs("question")]

    def metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
        return dspy.Prediction(score=float(prediction.answer == example.answer), feedback="checked")

    kwargs = dict(metric=metric, max_metric_calls=1, reflection_lm=DummyLM([]), num_threads=1)
    with dspy.context(callbacks=[captured.callback], lm=DummyLM([{"answer": "HELLO"}])):
        cmpnd.auto_instrument()
        with pytest.warns(DeprecationWarning):
            outer = TrackedGEPA(**kwargs)
        inner = dspy.GEPA(**kwargs)

        def override(student, *, trainset, teacher=None, valset=None):
            return inner.compile(student, trainset=trainset, valset=valset)

        with mock.patch.object(outer._gepa, "compile", autospec=True, side_effect=override) as overridden:
            outer.compile(program, trainset=examples, valset=examples)

    overridden.assert_called_once()
    assert captured.exporter.export_optimization_start.call_count == 2
    assert captured.starts
    assert all(row["optimization_run_id"] == "op_INNER0000001" for row in captured.starts)


def test_nested_modules_share_attributed_root(captured):
    context.set_current_optimization_run_id("op_NESTED000001")
    with dspy.context(callbacks=[captured.callback]):
        NestedProgram()(question="hello")

    assert len(captured.starts) == len(captured.completed) == 1
    assert captured.starts[0]["optimization_run_id"] == "op_NESTED000001"
    assert len(captured.completed[0]["spans"]) == 2


def test_compiled_program_lineage_is_present_at_first_export(captured):
    program = DirectProgram()
    program._optimization_run_id = "op_COMPILED0001"
    with dspy.context(callbacks=[captured.callback]):
        program(question="hello")

    assert captured.starts[0]["compiled_from_run_id"] == "op_COMPILED0001"
    assert captured.completed[0]["compiled_from_run_id"] == "op_COMPILED0001"


def test_a_program_loaded_from_a_downloaded_result_names_its_version(captured):
    """Serve's compiled program names the version it is in the state's carrier
    (``GET /api/v1/optimizations/{id}/compiled-program``). A program loaded from
    it stamps that d_ id on its traces, and on the start that first exports."""
    from cmpnd import _program_patch

    _program_patch.patch_program_state()
    downloaded = DirectProgram().dump_state()
    downloaded["_cmpnd"] = {"optimization_run_id": "op_COMPILED0001", "deployment_id": "d_RESULT000001"}
    program = DirectProgram()
    program.load_state(downloaded)
    with dspy.context(callbacks=[captured.callback]):
        program(question="hello")

    assert captured.starts[0]["deployment_id"] == "d_RESULT000001"
    assert captured.completed[0]["deployment_id"] == "d_RESULT000001"
    assert captured.starts[0]["compiled_from_run_id"] == "op_COMPILED0001"


def test_started_run_links_reach_http_transport(captured):
    captured.callback._active_eval_run = models.EvalRunBuilder(eval_run_id="ev_EVALSTART001")
    context.set_current_optimization_run_id("op_OPTSTART0001")
    program = DirectProgram()
    program._optimization_run_id = "op_COMPILED0001"
    with dspy.context(callbacks=[captured.callback]):
        program(question="hello")
    trace = captured.exporter.export_trace_start.call_args.args[0]
    requests = []

    def handle(request):
        requests.append(request)
        return httpx.Response(200, json={"status": "ok"})

    exporter = BatchExporter(configuration.require_config(), transport=httpx.MockTransport(handle))
    try:
        exporter._flush_batch([ExportItem("trace_start", SealedBody(trace_start_body(trace)), 0.0)])
    finally:
        exporter.shutdown()

    assert len(requests) == 1
    assert requests[0].url.path.endswith(f"/{trace.trace_id}/start")
    started = decode_body(requests[0])["started_fact"]
    assert started["eval_run_id"] == "ev_EVALSTART001"
    assert started["optimization_run_id"] == "op_OPTSTART0001"
    assert started["compiled_from_run_id"] == "op_COMPILED0001"


def test_reflection_trace_has_optimization_id_without_eval_id(captured):
    captured.callback._active_optimization_run_id = "op_REFLECT00001"
    with dspy.context(callbacks=[captured.callback]):
        DummyLM([{"answer": "hello"}])("reflect")

    assert len(captured.completed) == 1
    assert captured.completed[0]["optimization_run_id"] == "op_REFLECT00001"
    assert captured.completed[0]["eval_run_id"] is None


@pytest.mark.parametrize("mode", ["asyncify", "acall", "streamify"])
def test_async_and_streaming_preserve_run_at_start(captured, mode):
    context.set_current_optimization_run_id("op_ASYNC0000001")
    program = DirectProgram()

    async def invoke():
        if mode == "asyncify":
            return await dspy.asyncify(program)(question="hello")
        if mode == "acall":
            return await program.acall(question="hello")
        results = [item async for item in dspy.streamify(program)(question="hello")]
        return next(item for item in results if isinstance(item, dspy.Prediction))

    with dspy.context(callbacks=[captured.callback]):
        result = asyncio.run(invoke())

    assert result.answer == "HELLO"
    assert len(captured.starts) == len(captured.completed) == 1
    assert captured.starts[0]["optimization_run_id"] == "op_ASYNC0000001"
    assert captured.completed[0]["optimization_run_id"] == "op_ASYNC0000001"


def test_gepa_direct_metric_lm_trace_carries_its_evaluation(captured):
    callback = captured.callback
    tracker = OptimizationTracker(optimizer_type="gepa", program_name="DirectProgram")
    gepa_callback = CmpndGEPACallback(tracker)
    examples = [dspy.Example(question="hello", answer="HELLO").with_inputs("question")]
    lm = DummyLM([{"score": "1"}])

    def metric(_example, _prediction):
        # Evaluate calls this after the program trace closes, while the same
        # evaluation still owns the callback. The direct LM call roots its own
        # optimizer trace instead of becoming a program span.
        lm("grade")
        return 1.0

    evaluate = dspy.Evaluate(devset=examples, metric=metric, num_threads=1)
    with dspy.context(callbacks=[callback]):
        gepa_callback.on_optimization_start({})
        evaluate(DirectProgram())

    metric_trace = next(row for row in captured.completed if _class_label(row) == "GEPA")
    assert metric_trace["optimization_run_id"] == "op_OPTSTART0001"
    assert metric_trace["eval_run_id"] == "ev_EVALSTART001"


def test_rlm_streamed_trace_starts_with_run_id(captured):
    context.set_current_optimization_run_id("op_RLMSTART0001")
    with mock.patch.object(_traced_run, "CaptureExporter", return_value=captured.exporter):
        _traced_run.run_rlm(1, callback=captured.callback)

    assert len(captured.starts) == len(captured.completed) == 1
    assert captured.starts[0]["optimization_run_id"] == "op_RLMSTART0001"
    assert captured.completed[0]["optimization_run_id"] == "op_RLMSTART0001"
    captured.exporter.export_trace_finalize.assert_called_once()
    assert captured.exporter.export_span.call_count > 0
