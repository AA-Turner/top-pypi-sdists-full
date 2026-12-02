"""TrackedGEPA - Instrumented GEPA optimizer for cmpnd observability."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from .. import _gepa_patch, callback, identity, program_naming
from . import gepa_callback, tracker

if TYPE_CHECKING:
    from dspy import Example, Module

logger = logging.getLogger(__name__)

# Lazy imports to avoid import errors if dspy/gepa not installed
_GEPA: Any = None


def _get_gepa_classes() -> Any:
    """Lazy import of GEPA."""
    global _GEPA

    if _GEPA is None:
        try:
            from dspy import GEPA

            _GEPA = GEPA  # pyright: ignore[reportConstantRedefinition]
        except ImportError as e:
            raise ImportError(
                "dspy with GEPA support is required for TrackedGEPA. Install with: pip install dspy gepa"
            ) from e

    return _GEPA


class TrackedGEPA:
    """GEPA optimizer with full cmpnd instrumentation.

    Drop-in replacement for dspy.GEPA that captures:
    - Reflective datasets (input/output/feedback triplets)
    - Proposal prompts and results
    - Iteration-level context
    - Candidate evolution and lineage

    All optimization data is automatically exported to the cmpnd backend.

    Usage:
        >>> from cmpnd.optimizers import TrackedGEPA
        >>> import dspy
        >>>
        >>> cmpnd.configure(api_key="ct_xxx")
        >>> dspy.configure(lm=lm, callbacks=[cmpnd.CmpndCallback()])
        >>>
        >>> gepa = TrackedGEPA(auto="light", reflection_lm=reflection_lm)
        >>> optimized = gepa.compile(student, trainset, valset)
        >>>
        >>> # Optimization data is automatically exported to cmpnd

    Args:
        All arguments are passed through to dspy.GEPA.

        Key GEPA parameters:
        - auto: Budget preset ("light", "medium", "heavy")
        - max_full_evals: Number of full evaluations
        - max_metric_calls: Raw metric call budget
        - reflection_lm: LM for generating improved instructions
        - seed: Random seed for reproducibility
        - log_dir: Directory for GEPA's native logs

    See dspy.GEPA documentation for full parameter list.
    """

    def __init__(self, *args, **kwargs):
        import warnings

        warnings.warn(
            "TrackedGEPA is deprecated. Use cmpnd.auto_instrument() instead, "
            "then use dspy.GEPA directly. TrackedGEPA will be removed in a future release.",
            DeprecationWarning,
            stacklevel=2,
        )

        GEPA = _get_gepa_classes()

        # Store kwargs for config tracking
        self._gepa_kwargs = kwargs.copy()

        # Create underlying GEPA instance
        self._gepa = GEPA(*args, **kwargs)

        # Tracker will be created when compile() is called
        self._tracker: tracker.OptimizationTracker | None = None

    def compile(
        self,
        student: Module,
        *,
        trainset: list[Example],
        teacher: Module | None = None,
        valset: list[Example] | None = None,
    ) -> Module:
        """Compile the student program using GEPA optimization.

        This wraps GEPA.compile() to capture optimization data by injecting
        a CmpndGEPACallback into GEPA's callback list. The callback handles
        all event capture natively through GEPA's callback protocol.

        Args:
            student: The DSPy program to optimize
            trainset: Training examples for optimization
            teacher: Optional teacher program (passed through to GEPA)
            valset: Validation examples (defaults to trainset if not provided)

        Returns:
            Optimized DSPy program, with a detailed_results attribute when track_stats=True
        """
        # Build config and extract model names
        config = self._build_config(student)
        model_name = self._get_model_name()
        reflection_model_name = self._get_reflection_model_name()

        # Compute hashes for comparison grouping
        effective_valset = valset if valset is not None else trainset

        # Individual hashes for dataset dedup
        trainset_hash = tracker.OptimizationTracker.compute_valset_hash(trainset)
        valset_individual_hash = tracker.OptimizationTracker.compute_valset_hash(effective_valset)

        # Combined hash for run grouping
        if valset is not None:
            combined = list(trainset) + list(valset)
            dataset_hash = tracker.OptimizationTracker.compute_valset_hash(combined)
        else:
            dataset_hash = trainset_hash

        # Backward compat: valset_hash is now the combined dataset_hash
        valset_hash = dataset_hash

        component_signature_hash = identity.compute_signature_hash(config.get("components", []))

        # Initialize optimization tracking
        self._tracker = tracker.OptimizationTracker(
            optimizer_type="gepa",
            program_name=student.__class__.__name__,
            config=config,
            model_name=model_name,
            reflection_model_name=reflection_model_name,
            valset_hash=valset_hash,
            component_signature_hash=component_signature_hash,
        )

        # This path builds its tracker without `enrich_from_program`, so it types the
        # program's `dspy.Flex` components itself.
        self._tracker.component_types = tracker.code_component_types(student)

        # A run that declares neither a program id nor a program name takes the name the
        # SDK generates for the student, the name its rollouts' traces carry, and
        # resolves it when the run starts.
        if self._tracker.program_id is None and callback._declared_program_name() is None:
            self._tracker.generated_program_name = program_naming.generated_program_name(student)

        # Store both sets for dataset payload building
        self._tracker._trainset = list(trainset)
        self._tracker._valset = list(effective_valset)

        # Set hash attributes
        self._tracker.trainset_hash = trainset_hash
        self._tracker.valset_individual_hash = valset_individual_hash
        self._tracker.dataset_hash = dataset_hash

        # Metric identity
        metric_fn = getattr(self._gepa, "metric_fn", None) or getattr(self._gepa, "metric", None)
        if metric_fn is not None and callable(metric_fn):
            self._tracker.metric_hash = identity.compute_metric_hash(metric_fn)
            self._tracker.metric_name = getattr(metric_fn, "__name__", None) or str(metric_fn)

        # Log hashes for debugging model sweep grouping
        logger.info(
            f"Optimization hashes for model sweep grouping: "
            f"component_signature_hash={component_signature_hash}, valset_hash={valset_hash}, model={model_name}"
        )

        # Compute and set max metric calls budget
        self._tracker.max_metric_calls = self._compute_max_metric_calls(student, trainset, valset)

        # Create callback with defer_finalize=True so we can capture_compiled_program
        # before finalizing
        gcb = gepa_callback.CmpndGEPACallback(self._tracker, defer_finalize=True)

        # Inject callback into GEPA's gepa_kwargs
        existing_callbacks = self._gepa.gepa_kwargs.get("callbacks") or []
        self._gepa.gepa_kwargs["callbacks"] = existing_callbacks + [gcb]
        restore_attribution = None
        restore_metric = None
        restore_proposer = None

        try:
            restore_attribution = gcb.start_trace_attribution()
            restore_metric = _gepa_patch._judge_metric_calls(self._gepa)
            restore_proposer = _gepa_patch._reflect_proposals()
            # Run optimization (trainset/valset are keyword-only in GEPA)
            compile_token = _gepa_patch._tracked_compile_optimizer.set(self._gepa)
            try:
                result = self._gepa.compile(student, trainset=trainset, teacher=teacher, valset=valset)
            finally:
                _gepa_patch._tracked_compile_optimizer.reset(compile_token)

            # Capture the compiled program state
            self._tracker.capture_compiled_program(result)

            # Finalize and export (deferred from callback's on_optimization_end)
            self._tracker.finalize()

            # Tag the compiled program with its optimization run ID, so traces from
            # this program link back to this optimization. **After finalize**, because
            # that is the last point at which the run can acquire one: a tracker that
            # never start()ed reserves its id on the terminal flush, and tagging first
            # would stamp the program with "None" for a run that does exist.
            if hasattr(result, "__dict__"):
                result._optimization_run_id = str(self._tracker.optimization_run_id)
                logger.debug(f"Tagged compiled program with optimization_run_id={self._tracker.optimization_run_id}")

            return result

        # `BaseException` for the reason `_gepa_patch._patched_compile` documents: the
        # run must stop claiming progress however it ends, and a rejected model request
        # reaches here as something that is not an `Exception`, by design. Re-raised
        # either way.
        except BaseException as e:
            if self._tracker:
                # The **sole** reporter of a failure: `on_error` no longer finalizes, so
                # this is where the failure is classified — `interrupted` when a
                # checkpoint would re-adopt this very run, terminal `failed` otherwise.
                # Either way the `running` row start() sent stops reading as in-flight.
                self._tracker.finalize_error(e)
            raise

        finally:
            if restore_proposer is not None:
                restore_proposer()
            if restore_metric is not None:
                restore_metric()
            if restore_attribution is not None:
                restore_attribution()
            # Remove our callback from gepa_kwargs
            cbs = self._gepa.gepa_kwargs.get("callbacks", [])
            self._gepa.gepa_kwargs["callbacks"] = [cb for cb in cbs if cb is not gcb]

    def _build_config(self, student: Module) -> dict[str, Any]:
        """Build config dict for tracking."""
        config = {}

        # Extract key GEPA parameters
        for key in ["auto", "max_full_evals", "max_metric_calls", "seed", "log_dir"]:
            if key in self._gepa_kwargs:
                config[key] = self._gepa_kwargs[key]
            elif hasattr(self._gepa, key):
                value = getattr(self._gepa, key)
                if value is not None:
                    config[key] = value

        # Extract component/predictor names and signatures from the student module
        components = []
        if hasattr(student, "named_predictors"):
            for name, pred in student.named_predictors():
                component_info: dict[str, Any] = {"name": name}
                if hasattr(pred, "signature"):
                    sig = pred.signature
                    # Get input/output field names
                    if hasattr(sig, "input_fields"):
                        component_info["inputs"] = list(sig.input_fields.keys())
                    if hasattr(sig, "output_fields"):
                        component_info["outputs"] = list(sig.output_fields.keys())
                components.append(component_info)

        if components:
            config["components"] = components

        return config

    def _get_model_name(self) -> str:
        """Extract the current model name from dspy.settings.

        Returns the model identifier string (e.g., 'openai/gpt-4o', 'anthropic/claude-3')
        or empty string if not available.
        """
        try:
            import dspy

            lm = dspy.settings.lm
            if lm is not None and hasattr(lm, "model"):
                return lm.model or ""
        except Exception:
            pass
        return ""

    def _get_reflection_model_name(self) -> str:
        """Extract the reflection LM model name from GEPA kwargs.

        Returns the model identifier string for the reflection LM
        or empty string if not available.
        """
        reflection_lm = self._gepa_kwargs.get("reflection_lm")
        if reflection_lm is not None and hasattr(reflection_lm, "model"):
            return reflection_lm.model or ""
        return ""

    def _compute_max_metric_calls(self, student: Module, trainset: list[Any], valset: list[Any] | None) -> int:
        """Compute the maximum metric calls budget for this optimization.

        Thin adapter that resolves this optimizer's explicit/auto settings (from
        the kwargs or the underlying GEPA instance) and delegates the arithmetic
        to the shared ``tracker.estimate_max_metric_calls`` — the single source
        of the estimate that the ``_gepa_patch`` path also uses.
        """
        explicit = self._gepa_kwargs.get("max_metric_calls")
        if not explicit and hasattr(self._gepa, "max_metric_calls"):
            explicit = self._gepa.max_metric_calls

        max_full_evals = self._gepa_kwargs.get("max_full_evals")
        if max_full_evals is None and hasattr(self._gepa, "max_full_evals"):
            max_full_evals = self._gepa.max_full_evals

        auto_setting = self._gepa_kwargs.get("auto")
        if auto_setting is None and hasattr(self._gepa, "auto"):
            auto_setting = self._gepa.auto

        return tracker.estimate_max_metric_calls(
            student=student,
            trainset=trainset,
            valset=valset,
            max_metric_calls=explicit,
            max_full_evals=max_full_evals,
            auto=auto_setting,
        )

    # Proxy methods/attributes to underlying GEPA instance
    def __getattr__(self, name: str) -> Any:
        """Proxy attribute access to underlying GEPA instance."""
        if name.startswith("_"):
            raise AttributeError(f"'{type(self).__name__}' has no attribute '{name}'")
        return getattr(self._gepa, name)

    def __repr__(self) -> str:
        return f"TrackedGEPA({self._gepa_kwargs})"
