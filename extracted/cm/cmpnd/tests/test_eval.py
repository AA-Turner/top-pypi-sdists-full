"""Tests for evaluation lifecycle and eval-related callback behavior.

Covers:
1. Full eval lifecycle (on_evaluate_start → trace collection → on_evaluate_end)
2. Eval example input filtering (separating input vs output fields)
3. Last eval trace ID tracking (for GEPA callback pickup)
"""

import gc
import weakref
from datetime import datetime, timezone
from unittest import mock
from uuid import uuid4

import dspy
import pytest

from cmpnd.configuration import configure
from cmpnd.context import clear_context
from tests._lifecycle import closed_span, completed_trace, started_trace

# Skip all tests if dspy is not installed
pytest.importorskip("dspy")


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


class MockExporter:
    """Captures everything the callback exports."""

    def __init__(self):
        self.traces = []
        self.spans = []
        self.eval_runs = []
        self.eval_starts = []

    def export_trace(self, trace):
        self.traces.append(trace)

    def export_span(self, span):
        self.spans.append(span)

    def export_eval_start(self, eval_run):
        # The exporter, not the SDK, is the id authority for an eval run, so
        # this fake mints a stand-in server id the way a real one would.
        self.eval_starts.append(eval_run)
        return f"ev_test{len(self.eval_starts):08d}"

    def export_eval_run(self, eval_run):
        self.eval_runs.append(eval_run)


def _make_callback():
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started"):
        return CmpndCallback()


def _make_mock_signature(input_fields, output_fields):
    """Create a mock DSPy signature with named input/output fields."""
    sig = mock.MagicMock()

    input_dict = {}
    for name in input_fields:
        field = mock.MagicMock()
        field.annotation = str
        field.json_schema_extra = {"desc": ""}
        input_dict[name] = field
    sig.input_fields = input_dict

    output_dict = {}
    for name in output_fields:
        field = mock.MagicMock()
        field.annotation = str
        field.json_schema_extra = {"desc": ""}
        output_dict[name] = field
    sig.output_fields = output_dict

    sig.__name__ = "TestSignature"
    sig.instructions = "Answer the question."

    return sig


def _make_mock_program(signature):
    """Create a mock DSPy program with a signature."""
    predictor = mock.MagicMock()
    predictor.signature = signature

    program = mock.MagicMock()
    program.__class__.__name__ = "TestProgram"
    program.predictors = mock.MagicMock(return_value=[("predict", predictor)])
    return program


# ---------------------------------------------------------------------------
# 1. Full eval lifecycle
# ---------------------------------------------------------------------------


class TestEvalLifecycle:
    """Pin the full on_evaluate_start → trace collection → on_evaluate_end flow.

    Note: DSPy Evaluate runs example traces in parallel threads, each with
    their own ContextVar state. In tests we simulate this by manually creating
    traces and adding them to callback._eval_handler._eval_traces, which is what the parallel
    threads do via on_module_end when _active_eval_run is set.
    """

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    @pytest.mark.parametrize("streaming", [False, True])
    def test_eval_releases_span_payloads_before_the_run_finishes(self, streaming):
        handler = _make_callback()._eval_handler
        handler._eval_traces["ev_test"] = []
        trace = started_trace(streaming=streaming, eval_run_id="ev_test")
        span = closed_span(trace, total_tokens=42, cost=0.25, outputs={"answer": "payload"})
        captured = weakref.ref(span)
        handler.collect_trace(trace.end([span]))
        del span
        gc.collect()

        assert captured() is None
        (summary,) = handler._eval_traces["ev_test"]
        assert (summary.trace_id, summary.total_tokens, summary.total_cost) == (trace.trace_id, 42, 0.25)

    def test_full_eval_lifecycle(self):
        """Start eval, simulate trace collection, end eval — verify all outputs."""
        callback = _make_callback()
        exporter = MockExporter()
        sig = _make_mock_signature(["question"], ["answer"])
        program = _make_mock_program(sig)

        # Build mock examples and results
        examples = []
        predictions = []
        scores = [1.0, 0.0, 1.0]
        for i, score in enumerate(scores):
            examples.append(dspy.Example(question=f"Q{i}", answer=f"A{i}").with_inputs("question"))

            pred = mock.MagicMock()
            pred.toDict.return_value = {"answer": f"Predicted{i}"}
            predictions.append(pred)

        mock_devset = examples
        mock_metric = mock.MagicMock()
        mock_metric.__name__ = "exact_match"

        mock_outputs = mock.MagicMock()
        mock_outputs.score = 66.67
        mock_outputs.results = [(examples[i], predictions[i], scores[i]) for i in range(3)]

        call_id = "eval_lifecycle_test"

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=exporter),
            mock.patch("cmpnd.exporter.get_exporter", return_value=exporter),
        ):
            # Start eval
            callback.on_evaluate_start(
                call_id=call_id,
                instance=mock.MagicMock(),
                inputs={
                    "program": program,
                    "devset": mock_devset,
                    "metric": mock_metric,
                },
            )

            # Simulate traces collected by parallel threads during eval.
            # In real DSPy, each thread's on_module_end appends to _eval_traces.
            eval_run = callback._eval_handler._eval_call_id_to_run[call_id]
            eval_run_id = str(eval_run.eval_run_id)
            traces = []
            for i in range(3):
                started = started_trace(eval_run_id=eval_run_id)
                span = closed_span(started, total_tokens=100 * (i + 1), cost=0.001 * (i + 1))
                traces.append(started.end([span]))
            for trace in traces:
                callback._eval_handler.collect_trace(trace)
            # Each prediction carries the trace id of the run that produced it,
            # exactly as on_module_end stamps it. Handed to the results in
            # REVERSE, so a mapping that read a trace's position instead of its
            # stamp would get every one of them wrong.
            for pred, trace in zip(predictions, reversed(traces)):
                pred._cmpnd_trace_id = str(trace.trace_id)

            # End eval
            callback.on_evaluate_end(
                call_id=call_id,
                outputs=mock_outputs,
            )

        # --- Assertions ---

        assert len(exporter.eval_runs) == 1
        eval_run = exporter.eval_runs[0]

        # Program metadata
        assert eval_run.module_class == "TestProgram"
        assert eval_run.metric_name == "exact_match"
        assert eval_run.dataset_size == 3

        # Score and status
        assert eval_run.score == 66.67
        assert eval_run.status.value == "completed"

        # Per-example results
        assert len(eval_run._examples) == 3

        # First example: score=1.0, passed
        ex0 = eval_run._examples[0]
        assert ex0.inputs == {"question": "Q0"}
        assert ex0.expected_output == {"answer": "A0"}
        assert ex0.actual_output == {"answer": "Predicted0"}
        assert ex0.score == 100.0  # normalized to percentage
        assert ex0.passed is True

        # Second example: score=0.0, failed
        ex1 = eval_run._examples[1]
        assert ex1.score == 0.0
        assert ex1.passed is False

        # Example hashes computed
        for ex in eval_run._examples:
            assert ex.example_hash != ""

        # Each example carries the trace its own prediction was stamped with,
        # and its tokens and cost, wherever that trace sat in the list.
        for ex, trace in zip(eval_run._examples, reversed(traces)):
            assert ex.trace_id == trace.trace_id
            assert ex.total_tokens == trace.total_tokens
            assert ex.cost == trace.total_cost

        # Last eval trace IDs populated for GEPA callback
        assert len(callback._last_eval_trace_ids) == 3
        for i, trace in enumerate(traces):
            assert trace.trace_id in callback._last_eval_trace_ids

        # Active eval run cleared
        assert callback._active_eval_run is None

    def test_eval_lifecycle_with_exception_does_not_crash(self):
        """on_evaluate_end with exception must finalize cleanly.

        Previously, eval_traces was only bound in the else branch but read
        after the if/else; an exception path crashed with UnboundLocalError.
        Now eval_traces is initialized above the branch so the error path
        finalizes the eval_run without raising.
        """
        callback = _make_callback()
        exporter = MockExporter()
        sig = _make_mock_signature(["question"], ["answer"])
        program = _make_mock_program(sig)

        call_id = "eval_error_test"

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=exporter),
            mock.patch("cmpnd.exporter.get_exporter", return_value=exporter),
        ):
            callback.on_evaluate_start(
                call_id=call_id,
                instance=mock.MagicMock(),
                inputs={"program": program, "devset": []},
            )

            callback.on_evaluate_end(
                call_id=call_id,
                outputs=None,
                exception=RuntimeError("eval crashed"),
            )

        assert callback._active_eval_run is None

    def test_eval_run_takes_its_summary_from_the_programs_signature_and_no_hash(self):
        """Eval run summarizes the program's signature and records no signature hash."""
        callback = _make_callback()
        exporter = MockExporter()
        sig = _make_mock_signature(["question", "context"], ["answer"])
        program = _make_mock_program(sig)

        call_id = "eval_hash_test"

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=exporter),
            mock.patch("cmpnd.exporter.get_exporter", return_value=exporter),
        ):
            callback.on_evaluate_start(
                call_id=call_id,
                instance=mock.MagicMock(),
                inputs={"program": program, "devset": []},
            )
            callback.on_evaluate_end(
                call_id=call_id,
                outputs=mock.MagicMock(score=0.5, results=[]),
            )

        eval_run = exporter.eval_runs[0]
        assert eval_run.signature_summary == "question, context -> answer"
        assert not hasattr(eval_run, "program_signature_hash")

    def test_eval_dataset_hash_computed(self):
        """Eval run gets dataset_hash from the devset."""
        callback = _make_callback()
        exporter = MockExporter()
        sig = _make_mock_signature(["question"], ["answer"])
        program = _make_mock_program(sig)

        ex1 = dspy.Example(question="Q1", answer="A1").with_inputs("question")
        ex2 = dspy.Example(question="Q2", answer="A2").with_inputs("question")

        call_id = "eval_dataset_hash_test"

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=exporter),
            mock.patch("cmpnd.exporter.get_exporter", return_value=exporter),
        ):
            callback.on_evaluate_start(
                call_id=call_id,
                instance=mock.MagicMock(),
                inputs={"program": program, "devset": [ex1, ex2]},
            )
            callback.on_evaluate_end(
                call_id=call_id,
                outputs=mock.MagicMock(score=0.5, results=[]),
            )

        eval_run = exporter.eval_runs[0]
        assert eval_run.dataset_hash is not None
        assert len(eval_run.dataset_hash) == 16  # SHA256[:16]


# ---------------------------------------------------------------------------
# 2. Eval example input filtering
# ---------------------------------------------------------------------------


class TestEvalExampleInputFiltering:
    """Tests for eval example input filtering to exclude output fields."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_eval_example_is_split_as_it_states_not_by_a_signature(self):
        """An example's inputs are what its with_inputs states. The program's predictor
        signature types one LM call, so its fields never split an example."""

        callback = _make_callback()

        # Create a mock signature with input and output fields
        mock_signature = mock.MagicMock()
        mock_signature.input_fields = {
            "place_one": mock.MagicMock(),
            "context": mock.MagicMock(),
        }
        mock_signature.output_fields = {
            "match": mock.MagicMock(),
        }

        # Create mock program that returns the signature
        mock_program = mock.MagicMock()
        mock_program.__class__.__name__ = "TestProgram"
        mock_program.predictors = mock.MagicMock(return_value=[("predict", mock.MagicMock(signature=mock_signature))])

        # The example states its own split: three inputs, and `match` the label.
        mock_example = dspy.Example(
            place_one={"name": "Cafe A"},
            place_two={"name": "Cafe B"},
            distance=100,
            match=True,
        ).with_inputs("place_one", "place_two", "distance")

        # Mock prediction
        mock_prediction = mock.MagicMock()
        mock_prediction.toDict.return_value = {"match": True}

        # Create mock outputs (EvaluationResult)
        mock_outputs = mock.MagicMock()
        mock_outputs.score = 1.0
        mock_outputs.results = [(mock_example, mock_prediction, 1.0)]

        call_id = "test_eval_call"

        # Mock context and exporter
        with (
            mock.patch("cmpnd.exporter.get_exporter") as mock_exporter,
            mock.patch("cmpnd.exporter.get_exporter") as mock_eval_exporter,
            mock.patch("cmpnd.context.get_current_span", return_value=None),
            mock.patch("cmpnd.context.get_current_trace", return_value=None),
            mock.patch("cmpnd.context.push_span"),
            mock.patch("cmpnd.context.pop_span"),
            mock.patch("cmpnd.identity.compute_program_hash", return_value=12345),
        ):
            mock_exporter.return_value.export_eval_run = mock.MagicMock()
            mock_exporter.return_value.export_eval_start.return_value = "ev_0123456789Ab"
            mock_exporter.return_value.export_span = mock.MagicMock()
            # Eval handler uses its own get_exporter import
            mock_eval_exporter.return_value = mock_exporter.return_value

            # Start eval
            callback.on_evaluate_start(
                call_id=call_id,
                instance=mock.MagicMock(),
                inputs={"program": mock_program, "devset": [mock_example]},
            )

            # End eval
            callback.on_evaluate_end(
                call_id=call_id,
                outputs=mock_outputs,
            )

            # Get the exported eval run
            export_call = mock_exporter.return_value.export_eval_run.call_args
            eval_run = export_call[0][0]

            # Verify the example was processed
            assert len(eval_run._examples) == 1
            example_result = eval_run._examples[0]

            # The example's stated inputs, not the inner signature's {place_one, context}
            assert example_result.inputs == {
                "place_one": {"name": "Cafe A"},
                "place_two": {"name": "Cafe B"},
                "distance": 100,
            }

            # Verify expected_output contains the output field
            assert example_result.expected_output == {"match": True}

    def test_eval_example_that_states_no_split_is_recorded_whole_as_inputs(self):
        """An example that states no split names no label, so all of it is inputs."""

        callback = _make_callback()

        # Create mock program WITHOUT signature
        mock_program = mock.MagicMock()
        mock_program.__class__.__name__ = "TestProgram"
        mock_program.predictors = mock.MagicMock(return_value=[])  # No predictors
        mock_program.signature = None  # No direct signature

        # An example that never called with_inputs
        mock_example = dspy.Example(question="What is 2+2?", answer="4")

        mock_prediction = mock.MagicMock()
        mock_prediction.toDict.return_value = {"answer": "4"}

        mock_outputs = mock.MagicMock()
        mock_outputs.score = 1.0
        mock_outputs.results = [(mock_example, mock_prediction, 1.0)]

        call_id = "test_eval_call_no_sig"

        with (
            mock.patch("cmpnd.exporter.get_exporter") as mock_exporter,
            mock.patch("cmpnd.exporter.get_exporter") as mock_eval_exporter,
            mock.patch("cmpnd.context.get_current_span", return_value=None),
            mock.patch("cmpnd.context.get_current_trace", return_value=None),
            mock.patch("cmpnd.context.push_span"),
            mock.patch("cmpnd.context.pop_span"),
        ):
            mock_exporter.return_value.export_eval_run = mock.MagicMock()
            mock_exporter.return_value.export_eval_start.return_value = "ev_0123456789Ab"
            mock_exporter.return_value.export_span = mock.MagicMock()
            mock_eval_exporter.return_value = mock_exporter.return_value

            callback.on_evaluate_start(
                call_id=call_id,
                instance=mock.MagicMock(),
                inputs={"program": mock_program, "devset": [mock_example]},
            )

            callback.on_evaluate_end(call_id=call_id, outputs=mock_outputs)

            export_call = mock_exporter.return_value.export_eval_run.call_args
            eval_run = export_call[0][0]

            example_result = eval_run._examples[0]

            assert example_result.inputs == {"question": "What is 2+2?", "answer": "4"}
            assert example_result.expected_output == {}


# ---------------------------------------------------------------------------
# 3. Last eval trace ID tracking
# ---------------------------------------------------------------------------


class TestLastEvalTraceIds:
    """Test that callback stores last eval trace IDs for tracker pickup."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_last_eval_trace_ids_initialized_empty(self):
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        assert callback._last_eval_trace_ids == []
        assert callback._unclaimed_eval_trace_ids == []

    def test_last_eval_trace_ids_populated_after_eval_end(self):
        """After on_evaluate_end, _last_eval_trace_ids should contain trace IDs."""
        from cmpnd.callback import CmpndCallback
        from cmpnd.models import EvalRunBuilder

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()
        callback._active_optimization_run_id = "op_test"

        # Simulate an eval run with collected traces
        eval_run = EvalRunBuilder(
            eval_run_id=uuid4(),
            start_time=datetime.now(timezone.utc),
        )
        eval_run_id = str(eval_run.eval_run_id)
        callback._eval_handler._eval_call_id_to_run["eval_call_1"] = eval_run
        callback._active_eval_run = eval_run

        # Simulate two traces collected during eval
        trace1 = completed_trace((), eval_run_id=eval_run_id)
        trace2 = completed_trace((), eval_run_id=eval_run_id)
        callback._eval_handler._eval_traces[eval_run_id] = []
        for trace in (trace1, trace2):
            callback._eval_handler.collect_trace(trace)

        mock_exporter = mock.MagicMock()
        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter),
            mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter),
        ):
            callback.on_evaluate_end(
                call_id="eval_call_1",
                outputs=0.85,  # overall score
            )

        assert len(callback._last_eval_trace_ids) == 2
        assert trace1.trace_id in callback._last_eval_trace_ids
        assert trace2.trace_id in callback._last_eval_trace_ids
        assert callback._unclaimed_eval_trace_ids == [[trace1.trace_id, trace2.trace_id]]

    def test_eval_trace_ids_are_not_queued_outside_an_optimization(self):
        """Ordinary evals cannot leave batches that a later optimization could claim."""
        from cmpnd.callback import CmpndCallback
        from cmpnd.models import EvalRunBuilder

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            callback = CmpndCallback()

        eval_run = EvalRunBuilder(
            eval_run_id=uuid4(),
            start_time=datetime.now(timezone.utc),
        )
        eval_run_id = str(eval_run.eval_run_id)
        callback._eval_handler._eval_call_id_to_run["eval_call_1"] = eval_run
        callback._active_eval_run = eval_run
        trace = completed_trace((), eval_run_id=eval_run_id)
        callback._eval_handler._eval_traces[eval_run_id] = []
        callback._eval_handler.collect_trace(trace)

        mock_exporter = mock.MagicMock()
        with mock.patch("cmpnd.exporter.get_exporter", return_value=mock_exporter):
            callback.on_evaluate_end(call_id="eval_call_1", outputs=0.85)

        assert callback._last_eval_trace_ids == [trace.trace_id]
        assert callback._unclaimed_eval_trace_ids == []
