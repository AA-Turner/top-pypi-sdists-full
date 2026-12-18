"""Tests for TrackedGEPA optimizer instrumentation."""

from datetime import datetime, timezone
from unittest import mock

import pytest

from cmpnd.configuration import configure
from cmpnd.context import clear_context
from cmpnd.exporter import BatchExporter

# Skip all tests if dspy is not installed
dspy = pytest.importorskip("dspy")


def _make_trainset(n: int = 5) -> list:
    """Create a trainset of real dspy.Example objects (avoids MagicMock infinite recursion in _safe_serialize)."""
    return [dspy.Example(question=f"q{i}", answer=f"a{i}").with_inputs("question") for i in range(n)]


def _start_exporter():
    exporter = mock.create_autospec(BatchExporter, instance=True)
    exporter.export_optimization_start.return_value = "op_TRACKED00001"
    return exporter


class MockLM:
    """Mock language model for testing."""

    def __init__(self, model_name: str = "openai/gpt-4o"):
        self.model = model_name


class MockSignature:
    """Mock DSPy signature for testing."""

    def __init__(self, inputs: list[str], outputs: list[str], instructions: str = ""):
        self.input_fields = {name: mock.MagicMock() for name in inputs}
        self.output_fields = {name: mock.MagicMock() for name in outputs}
        self.instructions = instructions

        # Add field types
        for name, field in self.input_fields.items():
            field.annotation = str
        for name, field in self.output_fields.items():
            field.annotation = str


class MockPredictor:
    """Mock DSPy Predict module for testing."""

    def __init__(self, signature: MockSignature):
        self.signature = signature


class MockModule:
    """Mock DSPy Module for testing."""

    def __init__(self, name: str = "TestModule", predictors: list[tuple[str, MockPredictor]] | None = None):
        self._name = name
        self._predictors = predictors or []

        # Add root signature for program_signature_hash
        if predictors:
            self.predict = predictors[0][1]
            self.signature = predictors[0][1].signature

    def named_predictors(self):
        return iter(self._predictors)

    def dump_state(self, json_mode: bool = False) -> dict:
        return {"module": self._name, "parameters": {}}

    @property
    def __class__(self):
        """Return a mock class with the correct name."""
        class_mock = type(self._name, (), {})
        return class_mock


class MockEvalResult:
    """Mock evaluation result from DspyAdapter.evaluate()."""

    def __init__(self, scores: list[float], trajectories=None):
        self.scores = scores
        self.trajectories = trajectories


class MockGEPAResult:
    """Mock result from GEPA.compile()."""

    def __init__(self, candidates: list, scores: list[float], best_idx: int = 0):
        self.candidates = candidates
        self.val_aggregate_scores = scores
        self.parents = [None] + [0] * (len(candidates) - 1)  # First candidate has no parent
        self.discovery_eval_counts = list(range(len(candidates)))
        self.per_val_instance_best_candidates = [{0}]  # First candidate is Pareto member
        self.best_idx = best_idx
        self.total_metric_calls = sum(range(len(candidates) * 10))
        self.detailed_results = self


class TestTrackedGEPACreation:
    """Tests for TrackedGEPA initialization."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_tracked_gepa_creation(self):
        """Test TrackedGEPA can be created with auto preset."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        # Mock the GEPA import
        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock()
        mock_gepa_class.return_value = mock_gepa_instance

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light", seed=42)

        assert gepa._gepa_kwargs["auto"] == "light"
        assert gepa._gepa_kwargs["seed"] == 42
        assert gepa._tracker is None  # Not created until compile()

    def test_tracked_gepa_with_reflection_lm(self):
        """Test TrackedGEPA captures reflection LM model name."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        reflection_lm = MockLM("anthropic/claude-3-5-sonnet")
        mock_gepa_class = mock.MagicMock()

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light", reflection_lm=reflection_lm)

        assert gepa._get_reflection_model_name() == "anthropic/claude-3-5-sonnet"

    def test_tracked_gepa_repr(self):
        """Test TrackedGEPA string representation."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="medium")

        assert "TrackedGEPA" in repr(gepa)
        assert "medium" in repr(gepa)


class TestTrackedGEPAConfig:
    """Tests for TrackedGEPA configuration building."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_build_config_with_auto_preset(self):
        """Test config building captures auto preset, read from the real dspy.GEPA it built."""
        import dspy

        from cmpnd.optimizers.gepa import TrackedGEPA

        gepa = TrackedGEPA(
            metric=lambda gold, pred, trace=None, pred_name=None, pred_trace=None: 1.0,
            auto="heavy",
            seed=123,
            reflection_lm=dspy.LM(model="openai/gpt-4o", api_key="unused"),
        )

        sig = MockSignature(["question"], ["answer"])
        pred = MockPredictor(sig)
        student = MockModule("QA", [("predict", pred)])

        config = gepa._build_config(student)

        assert config["auto"] == "heavy"
        assert config["seed"] == 123
        assert "components" in config
        assert len(config["components"]) == 1
        assert config["components"][0]["name"] == "predict"

    def test_build_config_extracts_components(self):
        """Test config building extracts component signatures."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        sig1 = MockSignature(["context", "question"], ["answer"])
        sig2 = MockSignature(["answer"], ["verified"])
        pred1 = MockPredictor(sig1)
        pred2 = MockPredictor(sig2)
        student = MockModule("Pipeline", [("retriever", pred1), ("verifier", pred2)])

        config = gepa._build_config(student)

        assert len(config["components"]) == 2
        assert config["components"][0]["name"] == "retriever"
        assert config["components"][0]["inputs"] == ["context", "question"]
        assert config["components"][0]["outputs"] == ["answer"]
        assert config["components"][1]["name"] == "verifier"


class TestTrackedGEPAMetricCallsBudget:
    """Tests for max metric calls computation."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_explicit_max_metric_calls(self):
        """Test explicit max_metric_calls is used."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(max_metric_calls=500)

        sig = MockSignature(["q"], ["a"])
        pred = MockPredictor(sig)
        student = MockModule("Test", [("p", pred)])

        budget = gepa._compute_max_metric_calls(student, [1, 2, 3], None)

        assert budget == 500

    def test_max_full_evals_budget(self):
        """Test budget from max_full_evals."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock_gepa_class.return_value
        # Set max_metric_calls to None so it falls through to max_full_evals logic
        mock_gepa_instance.max_metric_calls = None
        mock_gepa_instance.max_full_evals = 10

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(max_full_evals=10)

        sig = MockSignature(["q"], ["a"])
        pred = MockPredictor(sig)
        student = MockModule("Test", [("p", pred)])

        trainset = list(range(50))
        valset = list(range(100))

        budget = gepa._compute_max_metric_calls(student, trainset, valset)

        # Should be max_full_evals * (valset_size + trainset_size)
        assert budget == 10 * (100 + 50)

    def test_auto_preset_budget_computation(self):
        """Test budget computation for auto preset."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock_gepa_class.return_value
        # Set these to None so it falls through to auto preset budget computation
        mock_gepa_instance.max_metric_calls = None
        mock_gepa_instance.max_full_evals = None
        mock_gepa_instance.auto = "light"

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        sig = MockSignature(["q"], ["a"])
        pred = MockPredictor(sig)
        student = MockModule("Test", [("p", pred)])

        budget = gepa._compute_max_metric_calls(student, list(range(50)), list(range(100)))

        # Should compute a reasonable budget based on GEPA's formula
        assert budget > 0


class TestTrackedGEPACallbackInjection:
    """Tests for CmpndGEPACallback injection into gepa_kwargs."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        from cmpnd.context import set_current_optimization_run_id

        set_current_optimization_run_id(None)
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_compile_injects_callback_into_gepa_kwargs(self):
        """Test compile() injects a CmpndGEPACallback into gepa_kwargs['callbacks']."""
        from cmpnd.optimizers.gepa import TrackedGEPA
        from cmpnd.optimizers.gepa_callback import CmpndGEPACallback

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock(log_dir=None)
        mock_gepa_class.return_value = mock_gepa_instance

        # Track what callbacks were set when compile was called
        injected_callbacks = []

        def capture_compile(*args, **kwargs):
            cbs = mock_gepa_instance.gepa_kwargs.get("callbacks", [])
            injected_callbacks.extend(cbs)
            # Return a mock result
            sig = MockSignature(["q"], ["a"])
            pred = MockPredictor(sig)
            result = MockModule("Result", [("p", pred)])
            result.detailed_results = MockGEPAResult(candidates=[result], scores=[0.9], best_idx=0)
            return result

        mock_gepa_instance.compile.side_effect = capture_compile
        mock_gepa_instance.gepa_kwargs = {}

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        sig = MockSignature(["q"], ["a"])
        pred = MockPredictor(sig)
        student = MockModule("Test", [("p", pred)])
        trainset = _make_trainset(5)

        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=_start_exporter()):
            with mock.patch("dspy.settings") as mock_settings:
                mock_settings.lm = MockLM()
                gepa.compile(student, trainset=trainset)

        # Verify a CmpndGEPACallback was injected
        assert len(injected_callbacks) == 1
        assert isinstance(injected_callbacks[0], CmpndGEPACallback)

    def test_compile_preserves_existing_callbacks(self):
        """Test compile() preserves existing callbacks in gepa_kwargs."""
        from cmpnd.optimizers.gepa import TrackedGEPA
        from cmpnd.optimizers.gepa_callback import CmpndGEPACallback

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock(log_dir=None)
        mock_gepa_class.return_value = mock_gepa_instance

        existing_callback = mock.MagicMock()
        injected_callbacks = []

        def capture_compile(*args, **kwargs):
            cbs = mock_gepa_instance.gepa_kwargs.get("callbacks", [])
            injected_callbacks.extend(cbs)
            sig = MockSignature(["q"], ["a"])
            pred = MockPredictor(sig)
            result = MockModule("Result", [("p", pred)])
            result.detailed_results = MockGEPAResult(candidates=[result], scores=[0.9], best_idx=0)
            return result

        mock_gepa_instance.compile.side_effect = capture_compile
        mock_gepa_instance.gepa_kwargs = {"callbacks": [existing_callback]}

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        sig = MockSignature(["q"], ["a"])
        pred = MockPredictor(sig)
        student = MockModule("Test", [("p", pred)])
        trainset = _make_trainset(5)

        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=_start_exporter()):
            with mock.patch("dspy.settings") as mock_settings:
                mock_settings.lm = MockLM()
                gepa.compile(student, trainset=trainset)

        # Should have both the existing callback and the CmpndGEPACallback
        assert len(injected_callbacks) == 2
        assert injected_callbacks[0] is existing_callback
        assert isinstance(injected_callbacks[1], CmpndGEPACallback)

    def test_compile_removes_callback_after_completion(self):
        """Test compile() removes CmpndGEPACallback from gepa_kwargs after completion."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock(log_dir=None)
        mock_gepa_class.return_value = mock_gepa_instance

        def mock_compile(*args, **kwargs):
            sig = MockSignature(["q"], ["a"])
            pred = MockPredictor(sig)
            result = MockModule("Result", [("p", pred)])
            result.detailed_results = MockGEPAResult(candidates=[result], scores=[0.9], best_idx=0)
            return result

        mock_gepa_instance.compile.side_effect = mock_compile
        mock_gepa_instance.gepa_kwargs = {}

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        sig = MockSignature(["q"], ["a"])
        pred = MockPredictor(sig)
        student = MockModule("Test", [("p", pred)])
        trainset = _make_trainset(5)

        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=_start_exporter()):
            with mock.patch("dspy.settings") as mock_settings:
                mock_settings.lm = MockLM()
                gepa.compile(student, trainset=trainset)

        # After compile, callbacks should be empty (our callback removed)
        assert mock_gepa_instance.gepa_kwargs["callbacks"] == []

    def test_compile_removes_callback_on_error(self):
        """Test compile() removes CmpndGEPACallback from gepa_kwargs even on error."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock(log_dir=None)
        mock_gepa_class.return_value = mock_gepa_instance
        mock_gepa_instance.compile.side_effect = ValueError("Test error")
        mock_gepa_instance.gepa_kwargs = {}

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        sig = MockSignature(["q"], ["a"])
        pred = MockPredictor(sig)
        student = MockModule("Test", [("p", pred)])
        trainset = _make_trainset(5)

        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=_start_exporter()):
            with mock.patch("dspy.settings") as mock_settings:
                mock_settings.lm = MockLM()
                with pytest.raises(ValueError):
                    gepa.compile(student, trainset=trainset)

        # After error, callbacks should be empty (our callback removed)
        assert mock_gepa_instance.gepa_kwargs["callbacks"] == []


class TestTrackedGEPACompile:
    """Tests for TrackedGEPA.compile() integration."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        from cmpnd.context import set_current_optimization_run_id

        set_current_optimization_run_id(None)
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_compile_creates_tracker(self):
        """Test compile() creates an OptimizationTracker."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        # Create mock GEPA that returns a result
        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock(log_dir=None)
        mock_gepa_class.return_value = mock_gepa_instance

        sig = MockSignature(["question"], ["answer"])
        pred = MockPredictor(sig)
        result_module = MockModule("OptimizedQA", [("predict", pred)])
        result_module.detailed_results = MockGEPAResult(candidates=[result_module], scores=[0.85], best_idx=0)
        mock_gepa_instance.compile.return_value = result_module
        mock_gepa_instance.gepa_kwargs = {}

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        # Create student module
        student = MockModule("QA", [("predict", pred)])
        trainset = _make_trainset(10)

        # Mock exporter
        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=_start_exporter()):
            with mock.patch("dspy.settings") as mock_settings:
                mock_settings.lm = MockLM("openai/gpt-4o")
                gepa.compile(student, trainset=trainset)

        # Verify tracker was created
        assert gepa._tracker is not None
        # Lower case is the canonical spelling the optimize API's own optimizer name
        # carries, and this pins the producer to it.
        # Fixtures elsewhere in this file still pass `"GEPA"` on purpose: a tracker records
        # what it is given, so those exercise the accept side, not the canonical spelling.
        assert gepa._tracker.optimizer_type == "gepa"
        assert gepa._tracker.program_name == "QA"  # Name passed to MockModule

    def test_compile_tags_result_with_optimization_id(self):
        """Test compile() tags result module with optimization run ID."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock(log_dir=None)
        mock_gepa_class.return_value = mock_gepa_instance

        sig = MockSignature(["q"], ["a"])
        pred = MockPredictor(sig)
        result_module = MockModule("Result", [("p", pred)])
        result_module.detailed_results = MockGEPAResult(candidates=[result_module], scores=[0.9], best_idx=0)
        mock_gepa_instance.compile.return_value = result_module
        mock_gepa_instance.gepa_kwargs = {}

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        student = MockModule("Test", [("p", pred)])
        trainset = _make_trainset(5)

        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=_start_exporter()):
            with mock.patch("dspy.settings") as mock_settings:
                mock_settings.lm = MockLM()
                result = gepa.compile(student, trainset=trainset)

        # Result should have optimization_run_id tag
        assert hasattr(result, "_optimization_run_id")
        assert result._optimization_run_id == str(gepa._tracker.optimization_run_id)

    def test_compile_handles_error(self):
        """Test compile() properly handles and tracks errors."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock(log_dir=None)
        mock_gepa_class.return_value = mock_gepa_instance
        mock_gepa_instance.compile.side_effect = ValueError("Test error")
        mock_gepa_instance.gepa_kwargs = {}

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        sig = MockSignature(["q"], ["a"])
        pred = MockPredictor(sig)
        student = MockModule("Test", [("p", pred)])
        trainset = _make_trainset(5)

        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=_start_exporter()):
            with mock.patch("dspy.settings") as mock_settings:
                mock_settings.lm = MockLM()
                with pytest.raises(ValueError, match="Test error"):
                    gepa.compile(student, trainset=trainset)

        # Tracker should have recorded the error
        assert gepa._tracker is not None
        assert gepa._tracker.status == "failed"
        assert "Test error" in gepa._tracker.error_message


class TestTrackedGEPAMetricHash:
    """Tests for metric hash capture in TrackedGEPA.compile()."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        from cmpnd.context import set_current_optimization_run_id

        set_current_optimization_run_id(None)
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_compile_captures_metric_hash(self):
        """TrackedGEPA.compile() captures metric_hash from underlying GEPA."""
        from cmpnd.identity import compute_metric_hash
        from cmpnd.optimizers.gepa import TrackedGEPA

        def my_metric(example, prediction, trace=None):
            return example.answer == prediction.answer

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock(log_dir=None)
        mock_gepa_class.return_value = mock_gepa_instance
        mock_gepa_instance.metric_fn = my_metric
        mock_gepa_instance.metric = my_metric

        sig = MockSignature(["question"], ["answer"])
        pred = MockPredictor(sig)
        result_module = MockModule("OptimizedQA", [("predict", pred)])
        result_module.detailed_results = MockGEPAResult(candidates=[result_module], scores=[0.85], best_idx=0)
        mock_gepa_instance.compile.return_value = result_module
        mock_gepa_instance.gepa_kwargs = {}

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        student = MockModule("QA", [("predict", pred)])
        trainset = _make_trainset(5)

        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=_start_exporter()):
            with mock.patch("dspy.settings") as mock_settings:
                mock_settings.lm = MockLM()
                gepa.compile(student, trainset=trainset)

        expected_hash = compute_metric_hash(my_metric)
        assert gepa._tracker.metric_hash == expected_hash
        assert gepa._tracker.metric_name == "my_metric"

    def test_compile_no_metric_hash_without_metric(self):
        """TrackedGEPA.compile() leaves metric_hash as None when GEPA has no metric."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock(log_dir=None)
        mock_gepa_class.return_value = mock_gepa_instance
        # Ensure no metric attribute (GEPA stores as metric_fn)
        del mock_gepa_instance.metric_fn
        del mock_gepa_instance.metric

        sig = MockSignature(["question"], ["answer"])
        pred = MockPredictor(sig)
        result_module = MockModule("OptimizedQA", [("predict", pred)])
        result_module.detailed_results = MockGEPAResult(candidates=[result_module], scores=[0.85], best_idx=0)
        mock_gepa_instance.compile.return_value = result_module
        mock_gepa_instance.gepa_kwargs = {}

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        student = MockModule("QA", [("predict", pred)])
        trainset = _make_trainset(5)

        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=_start_exporter()):
            with mock.patch("dspy.settings") as mock_settings:
                mock_settings.lm = MockLM()
                gepa.compile(student, trainset=trainset)

        assert gepa._tracker.metric_hash is None
        assert gepa._tracker.metric_name is None


class TestTrackedGEPAHashes:
    """Tests for hash computation in TrackedGEPA."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_program_signature_hash_via_module_reflection(self):
        """GEPA now routes program identity through compute_program_hash,
        so trace and optimization_runs share one IR-based hash."""
        import dspy

        from cmpnd.identity import compute_program_hash

        student = dspy.Predict("question, context -> answer")
        hash_value = compute_program_hash(student)

        assert isinstance(hash_value, int)
        assert hash_value != 0
        assert -(2**63) <= hash_value < 2**63

    def test_program_signature_hash_returns_none_for_none_module(self):
        """compute_program_hash(None) returns None — callers
        fold with ``or 0`` for the trace-side DEFAULT-0 hash column."""
        from cmpnd.identity import compute_program_hash

        assert compute_program_hash(None) is None


class TestTrackedGEPAAttributeProxy:
    """Tests for attribute proxying to underlying GEPA."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_attribute_proxy(self):
        """Test attributes are proxied to underlying GEPA."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock()
        mock_gepa_instance.some_attribute = "test_value"
        mock_gepa_class.return_value = mock_gepa_instance

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        # Access proxied attribute
        assert gepa.some_attribute == "test_value"

    def test_private_attribute_not_proxied(self):
        """Test private attributes are not proxied."""
        from cmpnd.optimizers.gepa import TrackedGEPA

        mock_gepa_class = mock.MagicMock()
        mock_gepa_instance = mock.MagicMock()
        mock_gepa_instance._private = "should not access"
        mock_gepa_class.return_value = mock_gepa_instance

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes") as mock_get:
            mock_get.return_value = mock_gepa_class
            gepa = TrackedGEPA(auto="light")

        # Private attributes should raise AttributeError
        with pytest.raises(AttributeError):
            _ = gepa._nonexistent_private


# ---------------------------------------------------------------------------
# Tracker eval trace ID storage
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Tracker metric_hash / metric_name fields
# ---------------------------------------------------------------------------


class TestTrackerMetricHash:
    """Test that OptimizationTracker exposes metric_hash and metric_name."""

    def test_tracker_metric_hash_in_api_dict(self):
        """metric_hash appears in to_api_dict output."""
        from cmpnd.optimizers.tracker import OptimizationTracker

        tracker = OptimizationTracker(
            optimizer_type="GEPA",
            program_name="TestProgram",
        )
        tracker.metric_hash = "abc123def456abcd"
        tracker.metric_name = "exact_match"
        tracker.start_time = datetime.now(timezone.utc)
        tracker.end_time = datetime.now(timezone.utc)
        tracker.status = "completed"

        api_dict = tracker.to_api_dict()
        assert api_dict["metric_hash"] == "abc123def456abcd"
        assert api_dict["metric_name"] == "exact_match"

    def test_tracker_metric_hash_none_when_not_set(self):
        """metric_hash is None when metric not available."""
        from cmpnd.optimizers.tracker import OptimizationTracker

        tracker = OptimizationTracker(
            optimizer_type="GEPA",
            program_name="TestProgram",
        )
        tracker.start_time = datetime.now(timezone.utc)
        tracker.end_time = datetime.now(timezone.utc)
        tracker.status = "completed"

        api_dict = tracker.to_api_dict()
        assert api_dict["metric_hash"] is None
        assert api_dict["metric_name"] is None


# ---------------------------------------------------------------------------
# Tracker datasets array (train/val split)
# ---------------------------------------------------------------------------


class TestTrackerDatasets:
    """Tests for datasets array in tracker API output."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_datasets_array_with_separate_train_val(self):
        """When train and val differ, datasets has two entries with correct roles."""
        from cmpnd.optimizers.tracker import OptimizationTracker

        trainset = _make_trainset(5)
        valset = _make_trainset(3)

        tracker = OptimizationTracker(optimizer_type="GEPA", program_name="Test")
        tracker._trainset = list(trainset)
        tracker._valset = list(valset)
        tracker.trainset_hash = OptimizationTracker.compute_valset_hash(trainset)
        tracker.valset_individual_hash = OptimizationTracker.compute_valset_hash(valset)
        tracker.dataset_hash = OptimizationTracker.compute_valset_hash(list(trainset) + list(valset))

        with mock.patch("cmpnd.dataset_sync.check_dataset_exists", return_value=False):
            data = tracker.to_api_dict()

        assert "datasets" in data
        assert "dataset" not in data
        assert len(data["datasets"]) == 2
        roles = {d["role"] for d in data["datasets"]}
        assert roles == {"train", "val"}

    def test_datasets_array_with_trainval(self):
        """When train == val (no valset), datasets has one entry with role trainval."""
        from cmpnd.optimizers.tracker import OptimizationTracker

        trainset = _make_trainset(5)

        tracker = OptimizationTracker(optimizer_type="GEPA", program_name="Test")
        tracker._trainset = list(trainset)
        tracker._valset = list(trainset)
        tracker.trainset_hash = OptimizationTracker.compute_valset_hash(trainset)
        tracker.valset_individual_hash = tracker.trainset_hash
        tracker.dataset_hash = tracker.trainset_hash

        with mock.patch("cmpnd.dataset_sync.check_dataset_exists", return_value=False):
            data = tracker.to_api_dict()

        assert len(data["datasets"]) == 1
        assert data["datasets"][0]["role"] == "trainval"

    def test_train_val_example_hashes_in_api_dict(self):
        """API dict includes train and val example hash arrays."""
        from cmpnd.optimizers.tracker import OptimizationTracker

        trainset = _make_trainset(5)
        valset = _make_trainset(3)

        tracker = OptimizationTracker(optimizer_type="GEPA", program_name="Test")
        tracker._trainset = list(trainset)
        tracker._valset = list(valset)
        tracker.trainset_hash = OptimizationTracker.compute_valset_hash(trainset)
        tracker.valset_individual_hash = OptimizationTracker.compute_valset_hash(valset)
        tracker.dataset_hash = OptimizationTracker.compute_valset_hash(list(trainset) + list(valset))

        with mock.patch("cmpnd.dataset_sync.check_dataset_exists", return_value=False):
            data = tracker.to_api_dict()

        assert "train_example_hashes" in data
        assert "val_example_hashes" in data
        assert len(data["train_example_hashes"]) == 5
        assert len(data["val_example_hashes"]) == 3

    def test_dataset_hash_is_combined(self):
        """dataset_hash on the run is the combined hash, not individual."""
        from cmpnd.optimizers.tracker import OptimizationTracker

        trainset = _make_trainset(5)
        valset = _make_trainset(3)
        combined = list(trainset) + list(valset)

        tracker = OptimizationTracker(optimizer_type="GEPA", program_name="Test")
        tracker._trainset = list(trainset)
        tracker._valset = list(valset)
        tracker.trainset_hash = OptimizationTracker.compute_valset_hash(trainset)
        tracker.valset_individual_hash = OptimizationTracker.compute_valset_hash(valset)
        tracker.dataset_hash = OptimizationTracker.compute_valset_hash(combined)

        with mock.patch("cmpnd.dataset_sync.check_dataset_exists", return_value=False):
            data = tracker.to_api_dict()

        expected_combined = OptimizationTracker.compute_valset_hash(combined)
        assert data["dataset_hash"] == expected_combined


@pytest.mark.skipif(not hasattr(dspy, "Flex"), reason="dspy.Flex is unavailable in this DSPy version")
class TestTrackedGEPAComponentTypes:
    """`TrackedGEPA` builds its tracker without `enrich_from_program`, so it must type
    `dspy.Flex` components itself."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        from cmpnd.context import set_current_optimization_run_id

        set_current_optimization_run_id(None)
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_compile_types_flex_components_as_code(self):
        from cmpnd.optimizers.gepa import TrackedGEPA

        class FlexProgram(dspy.Module):
            def __init__(self):
                super().__init__()
                self.flex = dspy.Flex("question -> answer")

        student = FlexProgram()
        # Doubles built from dspy's real GEPA, so a wrapper call GEPA does not accept
        # fails here instead of passing against a bare MagicMock.
        gepa_instance = mock.create_autospec(dspy.GEPA, instance=True)
        gepa_instance.gepa_kwargs = {}
        gepa_instance.log_dir = None
        gepa_instance.compile.return_value = student
        gepa_class = mock.create_autospec(dspy.GEPA)
        gepa_class.return_value = gepa_instance

        with mock.patch("cmpnd.optimizers.gepa._get_gepa_classes", autospec=True, return_value=gepa_class):
            gepa = TrackedGEPA(metric=lambda gold, pred, trace=None: 1.0, auto="light")

        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=_start_exporter()):
            with dspy.context(lm=MockLM("openai/gpt-4o")):
                gepa.compile(student, trainset=_make_trainset(4))

        assert gepa._tracker is not None
        assert gepa._tracker.component_types == {"flex": "code"}
