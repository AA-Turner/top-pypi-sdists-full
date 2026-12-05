"""Tests for GEPA callback timing: validate that CmpndCallback._last_eval_trace_ids
is populated by the time a GEPA callback's on_evaluation_end fires.

This is the critical timing validation for migrating TrackedGEPA's monkey-patched
evaluate() to use GEPA's native GEPACallback protocol.

The callback ordering is:
1. CmpndCallback (DSPy callback) sets _last_eval_trace_ids during on_evaluate_end,
   which fires DURING DspyAdapter.evaluate()
2. GEPA's on_evaluation_end fires AFTER evaluate() returns
3. Therefore trace IDs should be available when a GEPA callback reads them
"""

from types import SimpleNamespace
from unittest import mock
from uuid import UUID, uuid4

import pytest

from cmpnd import _gepa_patch
from cmpnd.configuration import configure
from cmpnd.context import clear_context

# Skip all tests if dspy is not installed
pytest.importorskip("dspy")


def _make_callback():
    """Create a CmpndCallback with exporter mocked out."""
    from cmpnd.callback import CmpndCallback

    with mock.patch("cmpnd.exporter.ensure_exporter_started"):
        return CmpndCallback()


def _read_and_clear_trace_ids(callbacks: list) -> list[UUID]:
    """Reproduce the read-and-clear pattern from gepa.py lines 414-421.

    This is the exact pattern that a GEPA callback's on_evaluation_end
    would use to retrieve eval trace IDs from CmpndCallback.
    """
    eval_trace_ids: list[UUID] = []
    for cb in callbacks:
        if hasattr(cb, "_last_eval_trace_ids"):
            eval_trace_ids = cb._last_eval_trace_ids
            cb._last_eval_trace_ids = []
            break
    return eval_trace_ids


class TestEvalTraceIdTiming:
    """Validate that _last_eval_trace_ids can be read from CmpndCallback
    via dspy.settings.callbacks, simulating the GEPA callback timing."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()
        # Reset dspy callbacks
        import dspy

        dspy.configure(callbacks=[])

    def test_read_trace_ids_from_dspy_settings(self):
        """_last_eval_trace_ids can be read from CmpndCallback via dspy.settings.callbacks."""
        import dspy

        callback = _make_callback()
        dspy.configure(callbacks=[callback])

        # Simulate CmpndCallback setting trace IDs during on_evaluate_end
        trace_ids = [uuid4(), uuid4(), uuid4()]
        callback._last_eval_trace_ids = trace_ids

        # Simulate GEPA callback reading from dspy.settings.callbacks
        # (this is what on_evaluation_end would do)
        found_ids = _read_and_clear_trace_ids(dspy.settings.callbacks)

        assert found_ids == trace_ids
        # After read-and-clear, the callback's list should be empty
        assert callback._last_eval_trace_ids == []

    def test_no_cmpnd_callback_returns_empty(self):
        """When no CmpndCallback is registered, reading trace IDs returns empty list."""
        import dspy

        # Register some other callback that doesn't have _last_eval_trace_ids
        class OtherCallback:
            pass

        dspy.configure(callbacks=[OtherCallback()])

        found_ids = _read_and_clear_trace_ids(dspy.settings.callbacks)
        assert found_ids == []

    def test_no_callbacks_returns_empty(self):
        """When no callbacks are registered at all, returns empty list."""
        import dspy

        dspy.configure(callbacks=[])

        found_ids = _read_and_clear_trace_ids(dspy.settings.callbacks)
        assert found_ids == []

    def test_read_and_clear_pattern(self):
        """The read-and-clear pattern works: read IDs, verify cleared, second read empty."""
        callback = _make_callback()

        # Set trace IDs (simulating on_evaluate_end)
        trace_ids = [uuid4(), uuid4()]
        callback._last_eval_trace_ids = trace_ids

        # First read-and-clear
        first_read = _read_and_clear_trace_ids([callback])
        assert first_read == trace_ids
        assert callback._last_eval_trace_ids == []

        # Second read should return empty
        second_read = _read_and_clear_trace_ids([callback])
        assert second_read == []

    def test_callback_ordering_simulation(self):
        """Simulate the full callback ordering:
        1. CmpndCallback.on_evaluate_end sets _last_eval_trace_ids (during evaluate())
        2. evaluate() returns
        3. GEPA's on_evaluation_end reads the trace IDs

        This validates that the IDs survive between steps 1 and 3.
        """
        import dspy

        callback = _make_callback()
        dspy.configure(callbacks=[callback])

        # Step 1: CmpndCallback sets trace IDs (simulating on_evaluate_end)
        trace_ids = [uuid4(), uuid4(), uuid4()]
        callback._last_eval_trace_ids = trace_ids

        # Step 2: evaluate() returns (no-op, just conceptual)

        # Step 3: GEPA's on_evaluation_end fires and reads via dspy.settings
        # This simulates what CmpndGEPACallback.on_evaluation_end would do
        captured_ids = []
        for cb in dspy.settings.callbacks:
            if hasattr(cb, "_last_eval_trace_ids"):
                captured_ids = cb._last_eval_trace_ids
                cb._last_eval_trace_ids = []
                break

        assert captured_ids == trace_ids
        assert callback._last_eval_trace_ids == []

    def test_multiple_evaluations_overwrite(self):
        """Each evaluation overwrites the previous trace IDs.

        This confirms that if on_evaluation_end doesn't read before the next
        evaluation, the old IDs are lost (expected behavior).
        """
        callback = _make_callback()

        # First evaluation sets IDs
        first_ids = [uuid4()]
        callback._last_eval_trace_ids = first_ids

        # Second evaluation overwrites without reading first
        second_ids = [uuid4(), uuid4()]
        callback._last_eval_trace_ids = second_ids

        # Reader gets only the second set
        found_ids = _read_and_clear_trace_ids([callback])
        assert found_ids == second_ids

    def test_cmpnd_callback_found_among_multiple_callbacks(self):
        """CmpndCallback is found even when mixed with other callbacks."""
        import dspy

        class BeforeCallback:
            pass

        class AfterCallback:
            pass

        callback = _make_callback()
        dspy.configure(callbacks=[BeforeCallback(), callback, AfterCallback()])

        trace_ids = [uuid4()]
        callback._last_eval_trace_ids = trace_ids

        found_ids = _read_and_clear_trace_ids(dspy.settings.callbacks)
        assert found_ids == trace_ids


# ---------------------------------------------------------------------------
# Tests for CmpndGEPACallback
# ---------------------------------------------------------------------------

from cmpnd.context import get_current_optimization_run_id, set_current_optimization_run_id  # noqa: E402
from cmpnd.optimizers.gepa_callback import CmpndGEPACallback  # noqa: E402
from cmpnd.optimizers.tracker import CandidateData, OptimizationTracker  # noqa: E402


def _make_tracker(**kwargs) -> OptimizationTracker:
    """Create a tracker with exporter mocked out."""
    defaults = dict(
        optimizer_type="GEPA",
        program_name="TestProgram",
    )
    defaults.update(kwargs)
    tracker = OptimizationTracker(**defaults)
    return tracker


class _FakeGEPAState:
    """Minimal fake GEPAState for testing on_optimization_end extraction."""

    def __init__(
        self,
        program_candidates=None,
        parent_program_for_candidate=None,
        prog_candidate_objective_scores=None,
        prog_candidate_val_subscores=None,
        num_metric_calls_by_discovery=None,
        program_at_pareto_front_valset=None,
    ):
        self.program_candidates = program_candidates or []
        self.parent_program_for_candidate = parent_program_for_candidate or []
        self.prog_candidate_objective_scores = prog_candidate_objective_scores or []
        self.prog_candidate_val_subscores = prog_candidate_val_subscores or []
        self.num_metric_calls_by_discovery = num_metric_calls_by_discovery or []
        self.program_at_pareto_front_valset = program_at_pareto_front_valset or {}


class TestCmpndGEPACallbackOptimizationStart:
    """Tests for on_optimization_start."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_sets_optimization_context(self):
        """on_optimization_start sets the optimization run ID context."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        with mock.patch.object(tracker, "start"):
            cb.on_optimization_start(
                {
                    "seed_candidate": {"module": "initial instructions"},
                    "trainset_size": 100,
                    "valset_size": 50,
                    "config": {},
                }
            )

        assert get_current_optimization_run_id() == tracker.optimization_run_id

    def test_calls_tracker_start(self):
        """on_optimization_start calls tracker.start()."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        with mock.patch.object(tracker, "start") as mock_start:
            cb.on_optimization_start(
                {
                    "seed_candidate": {},
                    "trainset_size": 10,
                    "valset_size": 5,
                    "config": {},
                }
            )

        mock_start.assert_called_once()

    def test_extracts_max_metric_calls_from_dict_config(self):
        """on_optimization_start extracts max_metric_calls from dict config."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        with mock.patch.object(tracker, "start"):
            cb.on_optimization_start(
                {
                    "seed_candidate": {},
                    "trainset_size": 10,
                    "valset_size": 5,
                    "config": {"max_metric_calls": 500},
                }
            )

        assert tracker.max_metric_calls == 500

    def test_extracts_max_metric_calls_from_object_config(self):
        """on_optimization_start extracts max_metric_calls from config object."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        class FakeConfig:
            max_metric_calls = 300

        with mock.patch.object(tracker, "start"):
            cb.on_optimization_start(
                {
                    "seed_candidate": {},
                    "trainset_size": 10,
                    "valset_size": 5,
                    "config": FakeConfig(),
                }
            )

        assert tracker.max_metric_calls == 300

    def test_metric_hash_captured_from_event(self):
        """Metric hash is computed when metric_fn is in the event."""
        from cmpnd.identity import compute_metric_hash

        def my_metric(example, prediction, trace=None):
            return example.answer == prediction.answer

        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        with mock.patch.object(tracker, "start"):
            cb.on_optimization_start(
                {
                    "config": {},
                    "metric_fn": my_metric,
                }
            )

        expected_hash = compute_metric_hash(my_metric)
        assert tracker.metric_hash == expected_hash
        assert tracker.metric_name == "my_metric"

    def test_metric_hash_not_set_without_metric_fn(self):
        """Metric hash stays None when no metric_fn in event."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        with mock.patch.object(tracker, "start"):
            cb.on_optimization_start(
                {
                    "config": {},
                }
            )

        assert tracker.metric_hash is None
        assert tracker.metric_name is None


class TestCmpndGEPACallbackBudget:
    """Tests for on_budget_updated."""

    def test_updates_metric_calls(self):
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        with mock.patch.object(tracker, "send_progress_update"):
            cb.on_budget_updated(
                {
                    "iteration": 1,
                    "metric_calls_used": 50,
                    "metric_calls_delta": 10,
                    "metric_calls_remaining": 450,
                }
            )

        assert tracker.current_metric_calls == 50
        assert tracker.max_metric_calls == 500  # 50 + 450

    def test_an_overshoot_keeps_the_budget_the_user_set(self):
        """GEPA clamps metric_calls_remaining at 0, so a run that spends past its
        budget keeps the budget and records the calls it used separately."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        with mock.patch.object(tracker, "send_progress_update", autospec=True):
            for used, remaining in ((14, 6), (20, 0), (22, 0)):
                cb.on_budget_updated(
                    {
                        "iteration": 3,
                        "metric_calls_used": used,
                        "metric_calls_delta": 2,
                        "metric_calls_remaining": remaining,
                    }
                )

        assert tracker.current_metric_calls == 22
        assert tracker.max_metric_calls == 20

    def test_a_spent_budget_with_no_earlier_figure_reads_the_calls_used(self):
        """A first budget event that already reads 0 remaining has no better figure."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        with mock.patch.object(tracker, "send_progress_update", autospec=True):
            cb.on_budget_updated(
                {
                    "iteration": 1,
                    "metric_calls_used": 8,
                    "metric_calls_delta": 8,
                    "metric_calls_remaining": 0,
                }
            )

        assert tracker.max_metric_calls == 8

    def test_sends_progress_update(self):
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        with mock.patch.object(tracker, "send_progress_update") as mock_progress:
            cb.on_budget_updated(
                {
                    "iteration": 1,
                    "metric_calls_used": 25,
                    "metric_calls_delta": 5,
                    "metric_calls_remaining": 75,
                }
            )

        mock_progress.assert_called_once()

    def test_handles_none_remaining(self):
        """When metric_calls_remaining is None, max_metric_calls is not updated."""
        tracker = _make_tracker()
        tracker.max_metric_calls = 1000  # Pre-set
        cb = CmpndGEPACallback(tracker)

        with mock.patch.object(tracker, "send_progress_update"):
            cb.on_budget_updated(
                {
                    "iteration": 1,
                    "metric_calls_used": 50,
                    "metric_calls_delta": 10,
                    "metric_calls_remaining": None,
                }
            )

        assert tracker.current_metric_calls == 50
        assert tracker.max_metric_calls == 1000  # Unchanged


class TestCmpndGEPACallbackOptimizationEnd:
    """Tests for on_optimization_end."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_extracts_candidates_from_state(self):
        """on_optimization_end extracts candidates from GEPAState."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        state = _FakeGEPAState(
            program_candidates=[
                {"module": "seed instruction"},
                {"module": "improved instruction"},
            ],
            parent_program_for_candidate=[
                [None],
                [0],
            ],
            prog_candidate_objective_scores=[
                {"accuracy": 0.7},
                {"accuracy": 0.9},
            ],
            prog_candidate_val_subscores=[
                {"ex1": 0.6, "ex2": 0.8},
                {"ex1": 0.9, "ex2": 0.9},
            ],
            num_metric_calls_by_discovery=[0, 50],
            program_at_pareto_front_valset={
                "ex1": {1},
                "ex2": {1},
            },
        )

        with mock.patch.object(tracker, "finalize"):
            cb.on_optimization_end(
                {
                    "best_candidate_idx": 1,
                    "total_iterations": 5,
                    "total_metric_calls": 100,
                    "final_state": state,
                }
            )

        assert len(tracker.candidates) == 2
        assert tracker.candidates[0].instructions == {"module": "seed instruction"}
        assert tracker.candidates[0].parent_idx is None
        assert tracker.candidates[0].discovery_iteration == 0
        assert tracker.candidates[0].val_aggregate_score == 0.7
        assert tracker.candidates[0].is_pareto_member is False

        assert tracker.candidates[1].instructions == {"module": "improved instruction"}
        assert tracker.candidates[1].parent_idx == 0
        assert tracker.candidates[1].discovery_iteration == 50
        assert tracker.candidates[1].val_aggregate_score == 0.9
        assert tracker.candidates[1].is_pareto_member is True

    def test_sets_best_candidate_and_score(self):
        """on_optimization_end sets best_candidate_idx and best_score."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        state = _FakeGEPAState(
            program_candidates=[{"m": "a"}, {"m": "b"}],
            prog_candidate_val_subscores=[{"e": 0.6}, {"e": 0.95}],
        )

        with mock.patch.object(tracker, "finalize"):
            cb.on_optimization_end(
                {
                    "best_candidate_idx": 1,
                    "total_iterations": 3,
                    "total_metric_calls": 80,
                    "final_state": state,
                }
            )

        assert tracker.best_candidate_idx == 1
        assert tracker.best_score == 0.95
        assert tracker.total_metric_calls == 80

    def test_clears_optimization_context(self):
        """on_optimization_end clears the optimization run ID context."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        # The id is server-assigned at start() now (CMP-313); stand one in so
        # the context has something to clear.
        tracker.optimization_run_id = "op_clearctxtest"
        set_current_optimization_run_id(tracker.optimization_run_id)
        assert get_current_optimization_run_id() is not None

        cmpnd_callback = _make_callback()
        stale_trace_id = uuid4()
        cmpnd_callback._active_optimization_run_id = tracker.optimization_run_id
        cmpnd_callback._last_eval_trace_ids = [stale_trace_id]
        cmpnd_callback._unclaimed_eval_trace_ids = [[stale_trace_id]]

        import dspy

        with dspy.context(callbacks=[cmpnd_callback]), mock.patch.object(tracker, "finalize"):
            cb.on_optimization_end(
                {
                    "best_candidate_idx": 0,
                    "total_iterations": 1,
                    "total_metric_calls": 10,
                    "final_state": _FakeGEPAState(),
                }
            )

        assert get_current_optimization_run_id() is None
        assert cmpnd_callback._active_optimization_run_id is None
        assert cmpnd_callback._last_eval_trace_ids == []
        assert cmpnd_callback._unclaimed_eval_trace_ids == []

    def test_calls_finalize_by_default(self):
        """on_optimization_end calls tracker.finalize() when defer_finalize=False."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker, defer_finalize=False)

        with mock.patch.object(tracker, "finalize") as mock_finalize:
            cb.on_optimization_end(
                {
                    "best_candidate_idx": 0,
                    "total_iterations": 1,
                    "total_metric_calls": 10,
                    "final_state": _FakeGEPAState(),
                }
            )

        mock_finalize.assert_called_once()

    def test_defers_finalize(self):
        """on_optimization_end skips finalize when defer_finalize=True."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker, defer_finalize=True)

        with mock.patch.object(tracker, "finalize") as mock_finalize:
            cb.on_optimization_end(
                {
                    "best_candidate_idx": 0,
                    "total_iterations": 1,
                    "total_metric_calls": 10,
                    "final_state": _FakeGEPAState(),
                }
            )

        mock_finalize.assert_not_called()

    def test_handles_no_final_state(self):
        """on_optimization_end works when final_state is None."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        with mock.patch.object(tracker, "finalize"):
            cb.on_optimization_end(
                {
                    "best_candidate_idx": 0,
                    "total_iterations": 1,
                    "total_metric_calls": 10,
                    "final_state": None,
                }
            )

        assert len(tracker.candidates) == 0
        assert tracker.best_candidate_idx == 0

    def test_pareto_frontier_extracted(self):
        """Pareto frontier members are correctly identified from GEPAState."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        state = _FakeGEPAState(
            program_candidates=[{"m": "a"}, {"m": "b"}, {"m": "c"}],
            prog_candidate_objective_scores=[{"acc": 0.5}, {"acc": 0.8}, {"acc": 0.7}],
            program_at_pareto_front_valset={
                "ex1": {0, 1},
                "ex2": {1, 2},
            },
        )

        with mock.patch.object(tracker, "finalize"):
            cb.on_optimization_end(
                {
                    "best_candidate_idx": 1,
                    "total_iterations": 3,
                    "total_metric_calls": 60,
                    "final_state": state,
                }
            )

        assert set(tracker.pareto_frontier) == {0, 1, 2}
        assert tracker.candidates[0].is_pareto_member is True
        assert tracker.candidates[1].is_pareto_member is True
        assert tracker.candidates[2].is_pareto_member is True


class TestCmpndGEPACallbackError:
    """Tests for on_error."""

    def test_fatal_error_does_not_settle_the_run(self):
        """on_error with will_continue=False claims nothing about the outcome.

        It used to flush a terminal 'failed' here. `will_continue` is
        `not raise_on_exception`, dspy hardcodes `raise_on_exception=True`, and the
        engine's sole emitter of this event is immediately followed by `raise e` — so
        this and `compile()` raising are one event, and the compile wrapper is the only
        reporter that knows which way the call went and whether a checkpoint would
        continue this run. See `tests/test_reversible_failures.py` for the wire effect.
        """
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        exc = ValueError("something broke")
        cb.on_error(
            {
                "iteration": 3,
                "exception": exc,
                "will_continue": False,
            }
        )

        assert tracker.status == "running"
        assert tracker.error_message is None
        assert tracker.end_time is None

    def test_recoverable_error_does_not_fail_tracker(self):
        """on_error with will_continue=True does not set error."""
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        cb.on_error(
            {
                "iteration": 2,
                "exception": RuntimeError("transient"),
                "will_continue": True,
            }
        )

        assert tracker.status == "running"
        assert tracker.error_message is None

    def test_fatal_error_with_no_exception_is_survivable(self):
        """An event carrying no exception at all must not take the run down.

        There is no longer a synthetic error to invent: the callback logs and returns,
        so an event GEPA emits without an `exception` key cannot become a failure
        report the producer had no basis to write.
        """
        tracker = _make_tracker()
        cb = CmpndGEPACallback(tracker)

        cb.on_error(
            {
                "iteration": 5,
                "exception": None,
                "will_continue": False,
            }
        )

        assert tracker.status == "running"
        assert tracker.error_message is None


class TestDoubleFinalize:
    """Verify that calling finalize() twice is safe."""

    def test_finalize_called_twice_exports_once(self):
        """Calling finalize() twice should not export twice or error."""
        tracker = OptimizationTracker(
            optimizer_type="GEPA",
            program_name="TestProgram",
        )
        tracker._started = True
        # A real started run always carries the server-assigned id (start()
        # returns one or raises); finalize() updates that record.
        tracker.optimization_run_id = "op_test"

        with mock.patch("cmpnd.exporter.get_exporter") as mock_get:
            mock_exporter = mock.MagicMock()
            mock_get.return_value = mock_exporter

            tracker.finalize()
            tracker.finalize()

            assert mock_exporter.export_optimization_complete.call_count == 1


# ---------------------------------------------------------------------------
# Tests for auto_instrument() GEPA patching
# ---------------------------------------------------------------------------


class _FakeSignature:
    """Minimal fake DSPy signature."""

    def __init__(self, inputs, outputs):
        self.input_fields = inputs
        self.output_fields = outputs
        self.instructions = ""


class _FakeFieldInfo:
    """Minimal fake DSPy field info."""

    def __init__(self, annotation=str):
        self.annotation = annotation


class _FakePredictor:
    """Minimal fake DSPy predictor."""

    def __init__(self, sig):
        self.signature = sig


class _FakeStudent:
    """Minimal fake DSPy module for testing compile enrichment."""

    def __init__(self):
        self.signature = _FakeSignature(
            inputs={"question": _FakeFieldInfo()},
            outputs={"answer": _FakeFieldInfo()},
        )
        self._predictors = [("predict", _FakePredictor(self.signature))]

    def named_predictors(self):
        return iter(self._predictors)

    def dump_state(self, json_mode=False):
        return {"predict": {"signature": "question -> answer"}}


class _FakeLM:
    """Minimal fake LM."""

    def __init__(self, model_name="openai/gpt-4o"):
        self.model = model_name


def _save_gepa_originals():
    """Save original GEPA methods for restoration."""
    import dspy

    return dspy.GEPA.__init__, dspy.GEPA.compile


def _restore_gepa_originals(saved):
    """Restore original GEPA methods."""
    import dspy

    dspy.GEPA.__init__, dspy.GEPA.compile = saved
    # Also clean up the _cmpnd_original_compile attribute if present
    try:
        delattr(dspy.GEPA, "_cmpnd_original_compile")
    except AttributeError:
        pass


def _make_fake_gepa_init():
    """Create a fake GEPA.__init__ that sets expected attributes without requiring metric."""

    def fake_init(self, *args, **kwargs):
        self.auto = kwargs.get("auto")
        self.max_metric_calls = kwargs.get("max_metric_calls")
        self.max_full_evals = kwargs.get("max_full_evals")
        self.seed = kwargs.get("seed")
        self.log_dir = kwargs.get("log_dir")
        self.reflection_lm = kwargs.get("reflection_lm")
        self.gepa_kwargs = kwargs.get("gepa_kwargs") or {}
        # Capture metric if provided (GEPA stores it as self.metric)
        if args:
            self.metric = args[0]
        elif "metric" in kwargs:
            self.metric = kwargs["metric"]

    return fake_init


class TestAutoInstrumentPatchesGEPA:
    """Tests for _patch_gepa() called from auto_instrument()."""

    def setup_method(self):
        import dspy

        self._saved = _save_gepa_originals()
        # Replace real GEPA.__init__ with a fake, so a GEPA builds without a metric
        dspy.GEPA.__init__ = _make_fake_gepa_init()
        _gepa_patch._gepa_patched = False
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        import dspy

        import cmpnd

        clear_context()
        _gepa_patch._gepa_patched = False
        _restore_gepa_originals(self._saved)
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()
        dspy.configure(callbacks=[])

    def test_auto_instrument_patches_compile_and_leaves_init_alone(self):
        """auto_instrument() patches dspy.GEPA.compile and keeps DSPy's own __init__,
        so the optimizer's defaults, such as track_stats, stay as DSPy set them."""
        import dspy

        init_before = dspy.GEPA.__init__
        compile_before = dspy.GEPA.compile

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            import cmpnd

            cmpnd.auto_instrument()

        assert dspy.GEPA.__init__ is init_before
        assert dspy.GEPA.compile is not compile_before

    def test_patched_gepa_no_callback_after_init(self):
        """Patched GEPA.__init__ does NOT create callback (deferred to compile)."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        assert not hasattr(gepa, "_cmpnd_gepa_callback")

    def test_patched_gepa_fresh_callback_per_compile(self):
        """Each compile() creates a fresh tracker + callback.

        The run_id is server-assigned at start() now (CMP-313), not minted at
        construction — so the per-compile invariant the SDK owns is a *fresh
        tracker* each time (its id distinctness is the server's job, covered by
        test_optimization_start)."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            _gepa_patch._gepa_patched = False
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        with mock.patch.object(type(gepa), "_cmpnd_original_compile", return_value=mock.MagicMock()):
            with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
                student = dspy.Predict("question -> answer")
                gepa.compile(student, trainset=[])
                cb1 = gepa._cmpnd_gepa_callback

                gepa.compile(student, trainset=[])
                cb2 = gepa._cmpnd_gepa_callback

        assert cb1 is not cb2
        assert cb1._tracker is not cb2._tracker

    def test_patched_gepa_callback_has_deferred_finalize(self):
        """Patched GEPA callback has defer_finalize=True after compile."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            _gepa_patch._gepa_patched = False
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        with mock.patch.object(type(gepa), "_cmpnd_original_compile", return_value=mock.MagicMock()):
            with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
                student = dspy.Predict("question -> answer")
                gepa.compile(student, trainset=[])
        assert gepa._cmpnd_gepa_callback._defer_finalize is True

    def test_double_patching_prevented(self):
        """Calling _patch_gepa() twice does not double-patch."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        patched_init = dspy.GEPA.__init__

        # Call again - should be a no-op
        _gepa_patch.patch_gepa()

        assert dspy.GEPA.__init__ is patched_init

    def test_compile_enriches_tracker_program_name(self):
        """Compile patch sets program_name from student class."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert tracker.program_name == "_FakeStudent"

    def test_compile_enriches_tracker_valset_hash(self):
        """Compile patch computes valset_hash from effective valset."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]
        valset = [{"question": "What is 3+3?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset, valset=valset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert tracker.valset_hash != ""
        assert len(tracker.valset_hash) == 16  # SHA256[:16]

    def test_compile_enriches_tracker_model_name(self):
        """Compile patch sets model_name from dspy.settings.lm."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        fake_lm = _FakeLM("openai/gpt-4o")
        old_lm = dspy.settings.lm
        try:
            dspy.configure(lm=fake_lm)
            with (
                mock.patch("cmpnd.exporter.get_exporter", return_value=None),
                mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
            ):
                gepa.compile(student, trainset=trainset)
        finally:
            dspy.configure(lm=old_lm)

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert tracker.model_name == "openai/gpt-4o"

    def test_compile_enriches_tracker_reflection_model(self):
        """Compile patch sets reflection_model_name from gepa.reflection_lm."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        gepa.reflection_lm = _FakeLM("anthropic/claude-3")

        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert tracker.reflection_model_name == "anthropic/claude-3"

    def test_compile_enriches_tracker_component_signature_hash(self):
        """Compile patch computes component_signature_hash from student predictors."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert tracker.component_signature_hash != ""
        assert len(tracker.component_signature_hash) == 16

    def test_compile_names_an_unnamed_student_by_its_structure(self):
        """Compile patch gives an unnamed student the name its traces carry, and the
        tracker holds no signature hash."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        from cmpnd import program_naming

        assert tracker.generated_program_name == program_naming.generated_program_name(student)
        assert not hasattr(tracker, "program_signature_hash")

    def test_compile_names_a_composite_student_by_its_structure(self):
        """Regression for #68: a custom ``dspy.Module`` with multiple ``Predict``
        children (no top-level ``.signature``, no ``.predict.signature``) once got
        no structural identity, which linked the run to whatever program shared
        the class name. The IR reflector projects this shape onto
        ``Composite(children=...)``, so the run's generated name carries the same
        structural hash as its traces' names and the run lands in their program.
        """
        import dspy

        import cmpnd
        from tests._identity_helpers import program_hash_for_predicts

        class CompositeStudent(dspy.Module):
            def __init__(self):
                super().__init__()
                self.clarifier = dspy.Predict("question -> clarification")
                self.planner = dspy.Predict("clarification -> plan")
                self.synthesize = dspy.Predict("plan -> answer")

            def forward(self, question):
                return self.synthesize(plan="").answer

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = CompositeStudent()
        trainset = [{"question": "What is 2+2?"}]

        # The shape that tripped the original bug: no .signature, no .predict.signature.
        assert not hasattr(student, "signature") or student.signature is None
        assert not (hasattr(student, "predict") and hasattr(student.predict, "signature"))

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker

        expected = program_hash_for_predicts(
            [
                ("clarifier", student.clarifier.signature),
                ("planner", student.planner.signature),
                ("synthesize", student.synthesize.signature),
            ]
        )
        assert expected != 0
        suffix = f"{expected & 0xFFFF_FFFF_FFFF_FFFF:016x}"[:12]
        assert tracker.generated_program_name == f"CompositeStudent-{suffix}"

    def test_compile_calls_tracker_start(self):
        """Compile patch calls tracker.start() before original compile."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert tracker._started is True

    def test_compile_calls_finalize_after_success(self):
        """Compile patch calls tracker.finalize() after successful compile."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert tracker._finalized is True

    def test_compile_captures_compiled_program(self):
        """Compile patch calls capture_compiled_program with compile result."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert tracker.compiled_program_state is not None

    def test_compile_sets_error_on_exception(self):
        """Compile patch calls tracker.set_error() if compile raises."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", side_effect=RuntimeError("boom")),
        ):
            with pytest.raises(RuntimeError, match="boom"):
                gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert tracker.status == "failed"
        assert "boom" in tracker.error_message

    def test_compile_uses_trainset_as_valset_when_no_valset(self):
        """When valset is None, compile uses trainset for valset_hash."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        expected_hash = OptimizationTracker.compute_valset_hash(trainset)

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)  # no valset

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert tracker.valset_hash == expected_hash

    def test_compile_builds_config_from_gepa_attrs(self):
        """Compile patch builds config dict from GEPA attributes."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light", seed=42)
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert "auto" in tracker.config
        assert tracker.config["auto"] == "light"
        assert "components" in tracker.config

    def test_compile_enriches_tracker_metric_hash(self):
        """Compile patch computes metric_hash from GEPA's metric function."""
        import dspy

        import cmpnd
        from cmpnd.identity import compute_metric_hash

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        def my_metric(example, prediction, trace=None):
            return example.answer == prediction.answer

        gepa = dspy.GEPA(metric=my_metric, auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        expected_hash = compute_metric_hash(my_metric)
        assert tracker.metric_hash == expected_hash
        assert tracker.metric_name == "my_metric"

    def test_compile_no_metric_hash_when_no_metric(self):
        """Compile patch leaves metric_hash as None when GEPA has no metric."""
        import dspy

        import cmpnd

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            cmpnd.auto_instrument()

        gepa = dspy.GEPA(auto="light")
        student = _FakeStudent()
        trainset = [{"question": "What is 2+2?"}]

        with (
            mock.patch("cmpnd.exporter.get_exporter", return_value=None),
            mock.patch.object(dspy.GEPA, "_cmpnd_original_compile", return_value=student),
        ):
            gepa.compile(student, trainset=trainset)

        tracker = gepa._cmpnd_gepa_callback._tracker
        assert tracker.metric_hash is None
        assert tracker.metric_name is None


# ---------------------------------------------------------------------------
# Tests for Task 7 & 8: New GEPA signal fields and callbacks
# ---------------------------------------------------------------------------


class TestCandidateDataNewFields:
    """Test new fields on CandidateData: val_scores_by_id, displaced_from_pareto_at."""

    def test_default_values(self):
        c = CandidateData(candidate_idx=0, instructions={"a": "do stuff"})
        assert c.val_scores_by_id == {}
        assert c.validation_trace_ids == []
        assert c.displaced_from_pareto_at is None

    def test_to_api_dict_includes_new_fields(self):
        c = CandidateData(
            candidate_idx=0,
            instructions={"a": "do stuff"},
            val_scores_by_id={"ex1": 0.8, "ex2": 0.9},
            validation_trace_ids=[UUID("0199e25f-cae7-7000-8000-000000000001")],
            displaced_from_pareto_at=5,
        )
        d = c.to_api_dict()
        assert d["val_scores_by_id"] == {"ex1": 0.8, "ex2": 0.9}
        assert d["validation_trace_ids"] == ["0199e25f-cae7-7000-8000-000000000001"]
        assert d["displaced_from_pareto_at"] == 5

    def test_to_api_dict_defaults(self):
        c = CandidateData(candidate_idx=0, instructions={})
        d = c.to_api_dict()
        assert d["val_scores_by_id"] == {}
        assert d["validation_trace_ids"] == []
        assert d["displaced_from_pareto_at"] is None


def _make_tracker_and_callback():
    """Create a tracker + CmpndGEPACallback pair for testing."""
    from cmpnd.optimizers.gepa_callback import CmpndGEPACallback
    from cmpnd.optimizers.tracker import OptimizationTracker

    tracker = OptimizationTracker(
        optimizer_type="GEPA",
        program_name="TestProgram",
        config={"auto": "light"},
    )
    callback = CmpndGEPACallback(tracker, defer_finalize=True)
    return tracker, callback


class TestOnValsetEvaluated:
    """Test on_valset_evaluated callback and application to CandidateData."""

    def test_scores_applied_to_candidates_on_extract(self):
        """Valset scores should be applied to CandidateData during _extract_candidates_from_state."""
        tracker, callback = _make_tracker_and_callback()

        # Simulate valset evaluated for candidate 0
        callback.on_valset_evaluated(
            {
                "iteration": 1,
                "candidate_idx": 0,
                "candidate": {"a": "inst0"},
                "scores_by_val_id": {"ex1": 0.9, "ex2": 0.7},
                "average_score": 0.8,
                "num_examples_evaluated": 2,
                "total_valset_size": 10,
                "parent_ids": [],
                "is_best_program": False,
                "outputs_by_val_id": None,
            }
        )

        # Create a fake GEPAState
        state = mock.MagicMock()
        state.program_candidates = [{"a": "inst0"}]
        state.parent_program_for_candidate = [[None]]
        state.prog_candidate_objective_scores = [{"obj1": 0.8}]
        state.prog_candidate_val_subscores = [{"ex1": 0.9, "ex2": 0.7}]
        state.num_metric_calls_by_discovery = [0]
        state.program_at_pareto_front_valset = {}

        callback._extract_candidates_from_state(state)

        assert len(tracker.candidates) == 1
        assert tracker.candidates[0].val_scores_by_id == {"ex1": 0.9, "ex2": 0.7}

    def test_fresh_validation_traces_are_applied_to_the_matching_candidate(self):
        """A full validation claims only trace IDs carried by that candidate's outputs."""
        import dspy

        cmpnd_callback = _make_callback()
        fresh_trace_id = uuid4()
        other_trace_id = uuid4()
        cached_trace_id = uuid4()
        cmpnd_callback._unclaimed_eval_trace_ids = [[other_trace_id], [fresh_trace_id]]
        dspy.configure(callbacks=[cmpnd_callback])

        tracker, callback = _make_tracker_and_callback()
        try:
            callback.on_valset_evaluated(
                {
                    "iteration": 1,
                    "candidate_idx": 0,
                    "candidate": {"a": "inst0"},
                    "scores_by_val_id": {"ex1": 0.9, "ex2": 0.7},
                    "outputs_by_val_id": {
                        "ex1": SimpleNamespace(_cmpnd_trace_id=str(fresh_trace_id)),
                        # Cached evidence is exact output, but this run did not
                        # produce its trace, so it must not be claimed.
                        "ex2": SimpleNamespace(_cmpnd_trace_id=str(cached_trace_id)),
                    },
                }
            )

            state = mock.MagicMock()
            state.program_candidates = [{"a": "inst0"}]
            state.parent_program_for_candidate = [[None]]
            state.prog_candidate_objective_scores = [{"obj1": 0.8}]
            state.prog_candidate_val_subscores = [{"ex1": 0.9, "ex2": 0.7}]
            state.num_metric_calls_by_discovery = [0]
            state.program_at_pareto_front_valset = {}

            callback._extract_candidates_from_state(state)

            assert tracker.candidates[0].validation_trace_ids == [fresh_trace_id]
            assert cmpnd_callback._unclaimed_eval_trace_ids == [[other_trace_id]]
        finally:
            dspy.configure(callbacks=[])


class TestProgressEmitCoalescing:
    """The mid-run emit from accept/reject/minibatch increments the running
    tallies and is time-coalesced (CMP-555)."""

    def test_events_increment_tallies_and_emit(self):
        tracker, callback = _make_tracker_and_callback()

        with (
            mock.patch.object(tracker, "send_progress_update") as emit,
            mock.patch("cmpnd.optimizers.gepa_callback.time.monotonic", side_effect=[10.0, 100.0, 200.0]),
        ):
            callback.on_minibatch_sampled({"iteration": 1, "minibatch_ids": [1], "trainset_size": 10})
            callback.on_candidate_accepted({"iteration": 1, "new_candidate_idx": 1, "new_score": 0.9})
            callback.on_candidate_rejected({"iteration": 1, "old_score": 0.9, "new_score": 0.1, "reason": "x"})
        assert tracker.minibatch_index == 1
        assert tracker.candidates_accepted == 1
        assert tracker.candidates_rejected == 1
        # 10s / 100s / 200s are all > _EMIT_COALESCE_SECONDS apart → each emits.
        assert emit.call_count == 3

    def test_merge_verdicts_count_among_the_candidates_and_the_merges(self):
        """A merge's verdict is a candidate verdict and a merge verdict, so serve can show
        proposals' verdicts apart from merges'."""
        tracker, callback = _make_tracker_and_callback()
        with mock.patch.object(tracker, "send_progress_update", autospec=True):
            callback.on_candidate_rejected({"iteration": 1, "old_score": 0.9, "new_score": 0.1, "reason": "x"})
            callback.on_merge_accepted({"iteration": 2, "new_candidate_idx": 1, "parent_ids": [0, 1]})
            callback.on_candidate_accepted({"iteration": 2, "new_candidate_idx": 1, "new_score": 0.9})
            callback.on_merge_rejected({"iteration": 3, "parent_ids": [0, 1], "reason": "x"})
        progress = tracker.to_progress_dict()
        assert (progress["candidates_accepted"], progress["candidates_rejected"]) == (1, 2)
        assert (progress["merges_accepted"], progress["merges_rejected"]) == (1, 1)

    def test_rapid_events_are_coalesced(self):
        tracker, callback = _make_tracker_and_callback()
        with (
            mock.patch.object(tracker, "send_progress_update") as emit,
            mock.patch("cmpnd.optimizers.gepa_callback.time.monotonic", side_effect=[10.0, 10.5, 11.0]),
        ):
            callback.on_candidate_accepted({"iteration": 1})
            callback.on_candidate_accepted({"iteration": 1})
            callback.on_candidate_accepted({"iteration": 1})
        # First emits at t=10.0; the next two land inside 1.5s → coalesced away.
        assert emit.call_count == 1
        # Counters still advance on every event, coalesced or not.
        assert tracker.candidates_accepted == 3

        # No error, no candidates affected
