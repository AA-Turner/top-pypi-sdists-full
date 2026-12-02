"""No record the SDK sends carries the program signature hash.

A program is its ``p_`` id. A trace, an eval run and an optimization run name their
program by ``program_id``, and an unnamed program by the id serve gives the name the SDK
generates for it. The signature hash is only an input to that name: the SDK computes it
once for a root module call that names no program, and sends it nowhere. A span never
names a program, so a span costs no reflection.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

pytest.importorskip("dspy")

import dspy  # noqa: E402
from dspy.utils.dummies import DummyLM  # noqa: E402

from cmpnd import identity, program_naming  # noqa: E402
from cmpnd.models import EvalRunBuilder, SpanType  # noqa: E402
from cmpnd.optimizers import resume  # noqa: E402
from cmpnd.optimizers.tracker import OptimizationTracker  # noqa: E402
from cmpnd.trace_lifecycle import TraceDraft  # noqa: E402
from cmpnd_ingest.bodies import (  # noqa: E402
    completed_trace_body,
    span_body,
    trace_finalize_body,
    trace_start_body,
)
from tests import _traced_run  # noqa: E402
from tests._lifecycle import generated_name  # noqa: E402

HASH_KEY = "program_signature_hash"
PROGRAM_ID = "p_0123456789Ab"
START = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)


def _keys(body: Any) -> set[str]:
    """Every key anywhere in a JSON body."""
    found: set[str] = set()
    if isinstance(body, dict):
        for key, value in body.items():
            found.add(key)
            found |= _keys(value)
    elif isinstance(body, list):
        for value in body:
            found |= _keys(value)
    return found


def test_no_trace_body_carries_the_hash():
    trace = TraceDraft(module_class="Answer", program_id=PROGRAM_ID).start(at=START)
    span = trace.open_span("Answer.forward", SpanType.MODULE, at=START).close(at=START)
    completed = trace.end([span], at=START + timedelta(seconds=1))
    bodies = (
        trace_start_body(trace.start_record()),
        span_body(span),
        completed_trace_body(completed),
        trace_finalize_body(completed),
    )
    for body in bodies:
        assert HASH_KEY not in _keys(json.loads(json.dumps(body)))


def test_the_records_take_no_hash():
    with pytest.raises(TypeError):
        TraceDraft(program_signature_hash=-42)  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        EvalRunBuilder(program_signature_hash=-42)  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        OptimizationTracker(optimizer_type="gepa", program_name="P", program_signature_hash=-42)  # type: ignore[call-arg]


def test_no_eval_run_body_carries_the_hash():
    eval_run = EvalRunBuilder(module_class="Predict", program_id=PROGRAM_ID)
    for body in (eval_run.to_start_dict(), eval_run.to_api_dict()):
        assert HASH_KEY not in body


def test_no_optimization_run_body_carries_the_hash():
    tracker = OptimizationTracker(optimizer_type="gepa", program_name="P")
    tracker.optimization_run_id = "op_ABC"
    tracker.program_id = PROGRAM_ID
    assert HASH_KEY not in _keys(tracker.to_api_dict())


def test_enriching_a_tracker_from_its_program_sends_no_hash():
    from cmpnd.optimizers.tracker import enrich_from_program

    tracker = OptimizationTracker(optimizer_type="gepa", program_name="P")
    tracker.optimization_run_id = "op_ABC"
    enrich_from_program(tracker, student=dspy.ChainOfThought("question -> answer"), trainset=[])
    assert HASH_KEY not in _keys(tracker.to_api_dict())


class _CountingReflection:
    """Counts the program reflections a run asks for, and answers as the real one does."""

    def __init__(self) -> None:
        self.calls = 0
        self._real = identity.compute_program_hash

    def __call__(self, module: Any) -> int | None:
        self.calls += 1
        return self._real(module)


class _TwoSteps(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.first = dspy.Predict("question -> answer")
        self.second = dspy.ChainOfThought("question -> answer")

    def forward(self, question: str) -> Any:
        self.first(question=question)
        return self.second(question=question)


def _run(monkeypatch: pytest.MonkeyPatch, program_id: str | None) -> tuple[_CountingReflection, Any]:
    from cmpnd import configuration

    # The program id a worker hands over, or none for a program its user never named.
    monkeypatch.setattr(configuration, "_config", configuration.Config(api_key="test_key", program_id=program_id))
    counting = _CountingReflection()
    monkeypatch.setattr(identity, "compute_program_hash", counting)
    thought = _traced_run.thought_field(dspy.ChainOfThought("question -> answer").predict.signature)
    lm = DummyLM([{"answer": "Paris"}, {thought: "known", "answer": "Paris"}])
    _, exported = _traced_run.run(_TwoSteps(), lm, dspy.ChatAdapter(), question="Capital of France?")
    return counting, exported


def test_a_run_that_names_its_program_reflects_nothing_and_sends_no_hash(monkeypatch):
    counting, exported = _run(monkeypatch, PROGRAM_ID)
    assert counting.calls == 0
    assert exported.spans, "the run exported no spans"
    for span in exported.wire():
        assert HASH_KEY not in span
    for trace in exported.traces:
        assert HASH_KEY not in _keys(completed_trace_body(trace))


def test_an_unnamed_run_reflects_its_root_once_for_the_generated_name(monkeypatch):
    counting, exported = _run(monkeypatch, None)
    assert counting.calls == 1
    (trace,) = exported.traces
    assert generated_name(trace) == program_naming.generated_program_name(_TwoSteps())
    for span in exported.wire():
        assert HASH_KEY not in span
    assert HASH_KEY not in _keys(completed_trace_body(trace))


# --- the resume sidecar keys by program id ---------------------------------------


def _touch_checkpoint(log_dir) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "gepa_state.bin").write_bytes(b"\x00")


def test_the_resume_sidecar_records_the_program_id_and_no_hash(tmp_path):
    log_dir = tmp_path / "run"
    resume.write_run_id(str(log_dir), "op_ABC", PROGRAM_ID, START)
    data = json.loads((log_dir / "cmpnd_run.json").read_text())
    assert data == {"run_id": "op_ABC", "program_id": PROGRAM_ID, "start_time": START.isoformat()}


def test_a_sidecar_for_another_program_is_not_readopted(tmp_path):
    log_dir = tmp_path / "run"
    resume.write_run_id(str(log_dir), "op_ABC", PROGRAM_ID, START)
    _touch_checkpoint(log_dir)
    assert resume.read_resumable(str(log_dir), "p_ZZZZZZZZZZZZ") is None
    assert resume.read_resumable(str(log_dir), PROGRAM_ID) == ("op_ABC", START)


def test_a_sidecar_an_older_sdk_wrote_still_resumes(tmp_path):
    """An older SDK keyed the sidecar by signature hash. It names no program id, so the
    log_dir alone decides, as it does whenever either side has no program."""
    log_dir = tmp_path / "run"
    _touch_checkpoint(log_dir)
    (log_dir / "cmpnd_run.json").write_text(
        json.dumps({"run_id": "op_OLD", "program_signature_hash": -42, "start_time": None})
    )
    assert resume.read_resumable(str(log_dir), PROGRAM_ID) == ("op_OLD", None)
