"""dspy.GEPA monkey-patch for automatic optimization tracking.

Extracted from ``cmpnd/__init__.py`` so its first-party imports can be
module-style (``from . import identity``); basedpyright can't resolve
``from . import <submodule>`` inside the package's own ``__init__``.

``patch_gepa()`` is invoked lazily from ``cmpnd.auto_instrument()`` so importing
``cmpnd`` doesn't drag in dspy / the optimizers (and transitively litellm).
"""

import contextvars
import functools
from collections.abc import Callable

from . import context

_gepa_patched = False

# Set by a client's optimize_program while it owns the run. The class patch reads
# it at compile entry: when a client owns the optimization, the patch does not
# also track it — the client records the run on its own account, and a second
# global-account record would both misattribute and duplicate it.
_client_owns_optimization: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "cmpnd_client_owns_optimization", default=False
)

# TrackedGEPA reserves its own run before invoking this native optimizer. Match
# the instance so an unrelated optimizer nested inside it still gets a run.
_tracked_compile_optimizer: contextvars.ContextVar[object | None] = contextvars.ContextVar(
    "cmpnd_tracked_compile_optimizer", default=None
)


# Marks a metric wrapper _judge_metric_calls installed, so a compile nested in another
# (TrackedGEPA under auto_instrument) leaves the outer wrapper in place. An attribute
# on our own wrapper, read with getattr, because the user's metric may be any
# callable: a dataclass instance is unhashable, so no set or dict can hold it.
_JUDGED_METRIC_MARK = "_cmpnd_judges_metric_calls"


def _judge_metric_calls(gepa) -> Callable[[], None]:
    """Run each of ``gepa``'s metric calls as the metric phase; return the undo.

    dspy.GEPA reads its metric from ``metric_fn`` once its compile starts, so
    swapping in a wrapper for the compile's span reaches every metric call, those
    DSPy Evaluate makes and those GEPA's feedback makes. A trace a grading module
    roots inside a call is then tagged ``optimization_phase: metric``, as a hosted
    run's judge traces are, while the rollout the metric grades ran before it and
    carries no phase. The wrapper keeps the metric's signature (``functools.wraps``)
    for DSPy's checks of it, and the undo restores the optimizer's own metric.
    """
    metric = getattr(gepa, "metric_fn", None)
    if not callable(metric) or getattr(metric, _JUDGED_METRIC_MARK, False) is True:
        return lambda: None

    @functools.wraps(metric)
    def judged_metric(*args, **kwargs):
        with context.optimization_phase("metric"):
            return metric(*args, **kwargs)

    setattr(judged_metric, _JUDGED_METRIC_MARK, True)
    gepa.metric_fn = judged_metric

    def restore() -> None:
        if getattr(gepa, "metric_fn", None) is judged_metric:
            gepa.metric_fn = metric

    return restore


# True while a tracked compile runs: DspyAdapter's proposal step then runs as the
# reflection phase. A contextvar, so a compile in another thread or task is unaffected.
_reflect_proposals_var: contextvars.ContextVar[bool] = contextvars.ContextVar("cmpnd_reflect_proposals", default=False)

# Marks the proposal-step wrapper _reflect_proposals installed on DspyAdapter.
_REFLECTED_PROPOSAL_MARK = "_cmpnd_reflects_proposals"


def _reflect_proposals() -> Callable[[], None]:
    """Run each proposal step of a GEPA compile as the reflection phase; return the undo.

    dspy.GEPA proposes new texts through ``DspyAdapter.propose_new_texts``, which
    calls whichever proposer the run has: DSPy's default ``InstructionProposer``
    (a ``dspy.Predict`` of its own), a custom ``instruction_proposer``, or the code
    proposer for ``dspy.Flex`` components. Each of those can root a dspy module
    trace, which without a phase would be taken for a rollout of the run. Wrapping
    the adapter's one proposal step covers all three in one place. The wrapper is
    installed on the class once and acts only while a tracked compile has set
    ``_reflect_proposals_var``. The undo resets that flag.
    """
    try:
        from dspy.teleprompt.gepa.gepa_utils import (  # pyright: ignore[reportMissingTypeStubs]  # dspy ships no stub for it
            DspyAdapter,
        )
    except ImportError:
        return lambda: None
    propose = getattr(DspyAdapter, "propose_new_texts", None)
    if callable(propose) and getattr(propose, _REFLECTED_PROPOSAL_MARK, False) is not True:

        @functools.wraps(propose)
        def reflected_propose(self, *args, **kwargs):
            if not _reflect_proposals_var.get():
                return propose(self, *args, **kwargs)
            with context.optimization_phase("reflection"):
                return propose(self, *args, **kwargs)

        setattr(reflected_propose, _REFLECTED_PROPOSAL_MARK, True)
        DspyAdapter.propose_new_texts = reflected_propose  # pyright: ignore[reportAttributeAccessIssue]

    token = _reflect_proposals_var.set(True)
    return lambda: _reflect_proposals_var.reset(token)


def _run_tracked_compile(
    gepa,
    student,
    *,
    trainset,
    valset,
    run_original,
    client_config=None,
    exporter_override=None,
):
    """Track one GEPA compile: mint a tracker, start, run the search, finalize.

    Shared by the auto_instrument class patch (global account) and a client's
    optimize_program (the client's config + its own transport). ``run_original``
    runs the actual search and returns the compiled program.

    ``client_config`` scopes the run record to a client: the record takes that
    config's project tags and program id as they are, absent ones included, so a
    client that names no program sends none rather than the global config's. A client
    always runs a named program, so its run never takes a generated name, even when the
    name did not resolve. The global path passes no client config and keeps the
    tracker's global snapshot. With no program id there, the run takes the name the SDK
    generates for the student, the name its rollouts' traces carry, unless the call
    declares a name.
    """
    import dspy

    from . import callback as dspy_callback
    from . import program_naming
    from .optimizers import gepa_callback, tracker

    trk = tracker.OptimizationTracker(optimizer_type="gepa", program_name="")
    if client_config is not None:
        trk.project_tags = client_config.project_tags
        trk.program_id = client_config.program_id
    trk._exporter_override = exporter_override
    callback = gepa_callback.CmpndGEPACallback(trk, defer_finalize=True)

    old_callback = getattr(gepa, "_cmpnd_gepa_callback", None)
    existing = gepa.gepa_kwargs.get("callbacks") or []
    if old_callback is not None:
        existing = [cb for cb in existing if cb is not old_callback]
    gepa.gepa_kwargs["callbacks"] = existing + [callback]
    gepa._cmpnd_gepa_callback = callback

    trk = callback._tracker

    # Build the config dict from the GEPA instance, then hand the live program to
    # the shared enrichment helper (one definition of the optimization_run payload
    # shape, reused by the deploy path).
    config = {}
    for key in ["auto", "max_metric_calls", "max_full_evals", "seed", "log_dir"]:
        val = getattr(gepa, key, None)
        if val is not None:
            config[key] = val

    lm = None
    try:
        lm = dspy.settings.lm
    except Exception:
        pass

    # For an `auto` preset max_metric_calls is None until GEPA's first budget
    # event, so estimate the up-front budget now for the initial "running" record.
    max_metric_calls = getattr(gepa, "max_metric_calls", None)
    if not max_metric_calls:
        max_metric_calls = tracker.estimate_max_metric_calls(
            student=student,
            trainset=trainset,
            valset=valset,
            max_metric_calls=max_metric_calls,
            max_full_evals=getattr(gepa, "max_full_evals", None),
            auto=getattr(gepa, "auto", None),
        )

    tracker.enrich_from_program(
        trk,
        student=student,
        trainset=trainset,
        valset=valset,
        lm=lm,
        reflection_lm=getattr(gepa, "reflection_lm", None),
        config=config,
        metric_fn=getattr(gepa, "metric_fn", None) or getattr(gepa, "metric", None),
        max_metric_calls=max_metric_calls,
    )

    if client_config is None and trk.program_id is None and dspy_callback._declared_program_name() is None:
        trk.generated_program_name = program_naming.generated_program_name(student)

    restore_attribution = callback.start_trace_attribution()
    restore_metric = None
    restore_proposer = None

    try:
        restore_metric = _judge_metric_calls(gepa)
        restore_proposer = _reflect_proposals()
        result = run_original()

        trk.capture_compiled_program(result)
        trk.finalize()

        # Tag the compiled program with the run id, after finalize (the last point
        # the run can acquire one), so the compiled-from link points at a run that
        # exists.
        if hasattr(result, "__dict__"):
            result._optimization_run_id = str(trk.optimization_run_id)

        return result

    # BaseException: a run that ends by ANY route must stop claiming progress on
    # the row start() sent, and a backend model-refusal raises outside Exception.
    except BaseException as e:
        trk.finalize_error(e)
        raise

    finally:
        if restore_proposer is not None:
            restore_proposer()
        if restore_metric is not None:
            restore_metric()
        restore_attribution()


def patch_gepa() -> None:
    """Monkey-patch ``dspy.GEPA.compile`` to record each compile as an optimization run.

    The patched compile registers a ``CmpndGEPACallback`` with GEPA and enriches
    its tracker with the student and datasets before the search runs. It leaves
    the optimizer's construction, and so its defaults such as ``track_stats``, as
    DSPy built them.

    Uses a module-level flag to avoid double-patching.
    """
    global _gepa_patched
    if _gepa_patched:
        return

    import dspy

    GEPA = dspy.GEPA
    GEPA._cmpnd_original_compile = GEPA.compile  # pyright: ignore[reportAttributeAccessIssue]

    def _patched_compile(self, student, *, trainset, teacher=None, valset=None, **kwargs):
        # A client or TrackedGEPA already records this run. TrackedGEPA claims
        # only its own optimizer instance, leaving distinct nested runs tracked.
        if _client_owns_optimization.get() or _tracked_compile_optimizer.get() is self:
            return type(self)._cmpnd_original_compile(
                self, student, trainset=trainset, teacher=teacher, valset=valset, **kwargs
            )

        # Otherwise track the run on the global account, the same body a client's
        # optimize_program drives with its own tags and transport.
        def _search():
            return type(self)._cmpnd_original_compile(
                self, student, trainset=trainset, teacher=teacher, valset=valset, **kwargs
            )

        return _run_tracked_compile(self, student, trainset=trainset, valset=valset, run_original=_search)

    GEPA.compile = _patched_compile
    _gepa_patched = True


def unpatch_gepa() -> None:
    """Restore ``dspy.GEPA.compile`` to pristine. Idempotent."""
    global _gepa_patched
    try:
        import dspy
    except ImportError:
        _gepa_patched = False
        return

    GEPA = dspy.GEPA
    if hasattr(GEPA, "_cmpnd_original_compile"):
        GEPA.compile = GEPA._cmpnd_original_compile  # pyright: ignore[reportAttributeAccessIssue]
        del GEPA._cmpnd_original_compile  # pyright: ignore[reportAttributeAccessIssue]
    _gepa_patched = False
