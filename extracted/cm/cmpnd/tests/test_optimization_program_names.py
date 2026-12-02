"""A local optimization run that names no program takes the name the SDK generates.

The run's first record goes out synchronously, so the tracker resolves the generated
name on the caller's thread before it sends the record, as an eval run does. The name
is the one the run's rollout traces carry, so they share one program and the exporter
asks serve once. A run that declares a program id or name generates nothing.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest import mock

import dspy
import httpx
import pytest
from dspy.utils.dummies import DummyLM

from cmpnd import _gepa_patch, configuration, context, program_naming
from cmpnd.callback import DECLARED_PROGRAM_SETTING
from cmpnd.configuration import Config
from cmpnd.exporter import BatchExporter
from cmpnd.optimizers.gepa import TrackedGEPA
from cmpnd.optimizers.tracker import OptimizationTracker
from cmpnd_ingest.bodies import completed_trace_body
from tests._exporter_helpers import decode_body
from tests._lifecycle import generated_name, module_class

BY_NAME = "/api/v1/programs/by-name/"
RESERVE = "/api/v1/optimizations/reserve"
PROGRAM_ID = "p_Generated012"


class Student(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict("question -> answer")

    def forward(self, question: str):
        return self.predict(question=question)


GENERATED = program_naming.generated_program_name(Student())


# ---------------------------------------------------------------------------
# The tracker resolves the name before its first record
# ---------------------------------------------------------------------------


class Server:
    """Answers the by-name route with PROGRAM_ID, the reserve with a run id, and any write with 200."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.url.path.startswith(BY_NAME):
            return httpx.Response(201, json={"program_id": PROGRAM_ID, "created": True})
        if request.url.path == RESERVE:
            return httpx.Response(201, json={"optimization_run_id": "op_RESERVED0001"})
        return httpx.Response(200, json={"optimization_run_id": "op_RESERVED0001"})

    def paths(self) -> list[tuple[str, str]]:
        return [(r.method, r.url.path) for r in self.requests]


def _exporter(server: Server) -> BatchExporter:
    config = Config(api_key="test", endpoint="http://localhost:9999")
    return BatchExporter(config, transport=httpx.MockTransport(server.handler))


def _tracker(program_id: str | None = None) -> OptimizationTracker:
    trk = OptimizationTracker(optimizer_type="gepa", program_name="Student")
    trk.program_id = program_id
    trk.generated_program_name = GENERATED
    return trk


def test_the_start_resolves_the_generated_name_first_and_carries_the_id():
    server = Server()
    trk = _tracker()
    trk._exporter_override = _exporter(server)

    trk.start()

    assert server.paths() == [
        ("PUT", BY_NAME + GENERATED),
        ("POST", RESERVE),
        ("PUT", "/api/v1/optimizations/op_RESERVED0001"),
    ]
    assert json.loads(server.requests[0].content) == {"generated": True}
    assert decode_body(server.requests[2])["program_id"] == PROGRAM_ID
    assert trk.program_id == PROGRAM_ID


def test_a_run_that_never_started_resolves_the_name_at_its_end():
    """A tracker that skips start() writes its whole record when it finishes."""
    server = Server()
    trk = _tracker()
    trk._exporter_override = _exporter(server)

    trk.finalize()

    assert server.paths()[0] == ("PUT", BY_NAME + GENERATED)
    (write,) = [r for r in server.requests if r.url.path == "/api/v1/optimizations/op_RESERVED0001"]
    assert decode_body(write)["program_id"] == PROGRAM_ID


def test_a_run_with_a_program_id_resolves_nothing():
    server = Server()
    trk = _tracker(program_id="p_Configured01")
    trk._exporter_override = _exporter(server)

    trk.start()

    assert [path for path in server.paths() if path[1].startswith(BY_NAME)] == []
    assert decode_body(server.requests[-1])["program_id"] == "p_Configured01"


def test_a_name_serve_refuses_starts_the_run_without_an_id():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith(BY_NAME):
            return httpx.Response(422, json={"error": "a program name must start with a letter or digit"})
        return httpx.Response(201, json={"optimization_run_id": "op_RESERVED0001"})

    trk = _tracker()
    trk._exporter_override = BatchExporter(
        Config(api_key="test", endpoint="http://localhost:9999"), transport=httpx.MockTransport(handler)
    )

    trk.start()

    assert trk.optimization_run_id == "op_RESERVED0001"
    assert trk.program_id is None


# ---------------------------------------------------------------------------
# Which runs generate a name
# ---------------------------------------------------------------------------


@pytest.fixture
def exporter(monkeypatch):
    configuration.configure(api_key="test", endpoint="http://localhost:9999")
    monkeypatch.setattr("cmpnd.exporter.ensure_exporter_started", lambda: None)
    exp = mock.create_autospec(BatchExporter, instance=True)
    exp.export_optimization_start.return_value = "op_OPTSTART0001"
    exp.resolve_program_name.return_value = PROGRAM_ID
    monkeypatch.setattr("cmpnd.exporter.get_exporter", lambda: exp)
    yield exp
    context.clear_context()
    configuration._config = None


def _started_run(exp) -> OptimizationTracker:
    (call,) = exp.export_optimization_start.call_args_list
    return call.args[0]


def _global_compile(student, search=None, **kwargs):
    """Track a compile on the global path. ``search`` stands in for GEPA's search."""

    def run():
        if search is not None:
            search()
        return student

    return _gepa_patch._run_tracked_compile(
        SimpleNamespace(max_metric_calls=1, gepa_kwargs={}),
        student,
        trainset=[],
        valset=[],
        run_original=run,
        **kwargs,
    )


def _tracked_compile(student):
    with pytest.warns(DeprecationWarning):
        optimizer = TrackedGEPA(
            metric=lambda _example, _prediction, trace=None, pred_name=None, pred_trace=None: 1.0,
            max_metric_calls=1,
            reflection_lm=DummyLM([]),
        )
    with mock.patch.object(optimizer._gepa, "compile", autospec=True, side_effect=lambda *args, **kwargs: student):
        return optimizer.compile(student, trainset=[], valset=[])


@pytest.mark.parametrize("compile_", [_global_compile, _tracked_compile], ids=["auto_instrument", "TrackedGEPA"])
def test_an_unnamed_local_run_resolves_the_students_generated_name(exporter, compile_):
    compile_(Student())

    exporter.resolve_program_name.assert_called_once_with(GENERATED, generated=True)
    assert _started_run(exporter).program_id == PROGRAM_ID


@pytest.mark.parametrize("compile_", [_global_compile, _tracked_compile], ids=["auto_instrument", "TrackedGEPA"])
def test_a_local_run_under_a_program_id_generates_no_name(exporter, compile_, monkeypatch):
    monkeypatch.setattr(configuration, "_current_program_id", lambda: "p_Configured01")

    compile_(Student())

    exporter.resolve_program_name.assert_not_called()
    assert _started_run(exporter).program_id == "p_Configured01"


@pytest.mark.parametrize("compile_", [_global_compile, _tracked_compile], ids=["auto_instrument", "TrackedGEPA"])
def test_a_local_run_inside_a_declared_name_generates_no_name(exporter, compile_):
    with dspy.context(**{DECLARED_PROGRAM_SETTING: "capital-qa"}):
        compile_(Student())

    exporter.resolve_program_name.assert_not_called()
    assert _started_run(exporter).generated_program_name is None


def test_a_clients_run_whose_name_did_not_resolve_generates_no_name(exporter):
    """A client runs only named programs. When its name finds no id, the run goes
    without one rather than under a generated name."""
    client_config = Config(api_key="test", endpoint="http://localhost:9999")

    _global_compile(Student(), client_config=client_config, exporter_override=exporter)

    exporter.resolve_program_name.assert_not_called()
    assert _started_run(exporter).program_id is None


# ---------------------------------------------------------------------------
# Every trace a local run emits carries the run's program
# ---------------------------------------------------------------------------


class Judge(dspy.Module):
    """A metric that grades through a module of its own, so its trace has another root."""

    def __init__(self) -> None:
        super().__init__()
        self.grade = dspy.Predict("answer -> verdict")

    def forward(self, answer: str):
        return self.grade(answer=answer)


def _traces(exp) -> list:
    """Every trace the callback handed the exporter, as its last record says it."""
    sent = {}
    for method in (exp.export_trace_start, exp.export_trace, exp.export_trace_finalize):
        sent.update((call.args[0].trace_id, call.args[0]) for call in method.call_args_list)
    return list(sent.values())


def _search_that_reflects_and_judges(student):
    """GEPA's work in one rollout: run the student, grade it with a judge module, call the
    judge's LM directly as an LLM-as-judge metric does, and reflect with a bare LM call."""
    # One answer per call, in call order: the student, the judge, then the bare LM call.
    # XMLAdapter, DSPy 3.5's default, refuses an answer that carries another call's field.
    lm = DummyLM([{"answer": "Paris"}, {"verdict": "right"}, {"answer": "Paris"}] * 2)

    def search():
        with dspy.context(lm=lm):
            student(question="What is the capital of France?")
            Judge()(answer="Paris")
            lm("Is Paris the capital of France?")
            lm("Propose a better instruction.")

    return search


def test_every_trace_of_an_unnamed_local_run_carries_the_runs_program_id(exporter):
    """The run resolves its generated name once, at its start, and every trace it emits
    reuses the id: the rollout, the judge module's trace, and GEPA's bare LM calls, which
    have no root module to name a program after."""
    from cmpnd.callback import CmpndCallback

    callback = CmpndCallback()
    student = Student()
    with dspy.context(callbacks=[callback]):
        _global_compile(student, search=_search_that_reflects_and_judges(student))

    exporter.resolve_program_name.assert_called_once_with(GENERATED, generated=True)
    traces = _traces(exporter)
    assert {module_class(trace) for trace in traces} >= {"Student", "Judge", "GEPA"}
    for trace in traces:
        assert trace.started.optimization_run_id == "op_OPTSTART0001"
        assert trace.started.program_id == PROGRAM_ID
        assert generated_name(trace) is None
        assert completed_trace_body(trace)["started_fact"]["program_id"] == PROGRAM_ID


def test_a_clients_run_gives_its_traces_the_id_of_the_name_it_declared(exporter):
    """A client's run carries the id its declared name resolved to, and its traces with no
    program of their own carry the same id."""
    from cmpnd.callback import CmpndCallback

    own = Config(api_key="client", endpoint="http://localhost:9999")
    student = Student()
    client_config = Config(api_key="client", endpoint="http://localhost:9999", program_id="p_CapitalQA012")
    with mock.patch("cmpnd._exporter_pool.ensure_exporter_started", autospec=True, return_value=exporter):
        callback = CmpndCallback(own_config=own)
        with dspy.context(callbacks=[callback]):
            _global_compile(
                student,
                search=_search_that_reflects_and_judges(student),
                client_config=client_config,
                exporter_override=exporter,
            )

    exporter.resolve_program_name.assert_not_called()
    traces = _traces(exporter)
    assert {module_class(trace) for trace in traces} >= {"Student", "Judge", "GEPA"}
    assert {trace.started.program_id for trace in traces} == {"p_CapitalQA012"}


def test_a_run_whose_name_did_not_resolve_leaves_its_reflection_without_an_id(exporter):
    """No id to reuse: the bare LM calls go without one, and the modules fall back to
    their own generated names."""
    from cmpnd.callback import CmpndCallback

    exporter.resolve_program_name.return_value = None
    callback = CmpndCallback()
    student = Student()
    with dspy.context(callbacks=[callback]):
        _global_compile(student, search=_search_that_reflects_and_judges(student))

    traces = _traces(exporter)
    assert all(trace.started.program_id is None for trace in traces)
    names = {module_class(trace): generated_name(trace) for trace in traces}
    assert names["GEPA"] is None
    assert names["Student"] == GENERATED
    assert names["Judge"] == program_naming.generated_program_name(Judge())


def test_a_trace_outside_any_run_still_generates_its_own_name(exporter):
    from cmpnd.callback import CmpndCallback

    with dspy.context(callbacks=[CmpndCallback()], lm=DummyLM([{"verdict": "right"}])):
        _global_compile(Student())
        Judge()(answer="Paris")

    (judged,) = [trace for trace in _traces(exporter) if module_class(trace) == "Judge"]
    assert judged.started.optimization_run_id is None
    assert judged.started.program_id is None
    assert generated_name(judged) == program_naming.generated_program_name(Judge())


def test_an_eval_inside_a_run_carries_the_runs_program_id(exporter):
    """GEPA evaluates candidates with dspy.Evaluate. The eval run reuses the run's id
    rather than resolving the candidate's generated name again."""
    from cmpnd.callback import CmpndCallback

    callback = CmpndCallback()
    student = Student()

    def search():
        callback.on_evaluate_start(
            call_id="e", instance=dspy.Evaluate(devset=[], metric=lambda *_: 1.0), inputs={"program": Judge()}
        )

    with dspy.context(callbacks=[callback]):
        _global_compile(student, search=search)

    exporter.resolve_program_name.assert_called_once_with(GENERATED, generated=True)
    (eval_start,) = exporter.export_eval_start.call_args_list
    assert eval_start.args[0].program_id == PROGRAM_ID
