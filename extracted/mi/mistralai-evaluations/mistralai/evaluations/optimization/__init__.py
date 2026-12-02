"""Prompt / harness optimization for the observability SDK.

Public surface:
- :class:`Tunable` / :class:`TunableSystem` — declare the search space.
- :class:`SimpleOptimizer` — greedy hill-climb; the simple, easy-to-follow baseline.
- :class:`GEPA` — the reflective, Pareto-based optimizer (more robust, more advanced).
- ``client.evaluation.optimize(...)`` is the in-process runner (see ``_managers`` / ``runtime``).

The optimizer *core* is runtime-agnostic; the workflow runtime reuses the same ``search``.
"""

from mistralai.evaluations.optimization.diff import MAX_TRIAL_DIFF_BYTES
from mistralai.evaluations.optimization.gepa import GEPA
from mistralai.evaluations.optimization.result import (
    OptimizeCandidate,
    OptimizeResult,
    OptimizeVariant,
    build_result,
)
from mistralai.evaluations.optimization.search_space import Scalar, Tunable, TunableSystem
from mistralai.evaluations.optimization.simple import SimpleOptimizer
from mistralai.evaluations.optimization.types import (
    Candidate,
    DatasetSplit,
    EvaluationRequest,
    Failure,
    MutationRequest,
    MutationResult,
    Mutator,
    OptimizationResult,
    OptimizationStopReason,
    OptimizeContext,
    Optimizer,
    OptimizeVariantRaw,
    SplitFunction,
    TrajectoryDisplay,
    TrajectoryView,
    TrialResolution,
)

__all__ = [
    "GEPA",
    "SimpleOptimizer",
    "Scalar",
    "Tunable",
    "TunableSystem",
    # Public result surface (shared with the workflow plugin)
    "OptimizeResult",
    "OptimizeVariant",
    "OptimizeCandidate",
    "build_result",
    # Engine core (advanced / runtime-internal)
    "Candidate",
    "MAX_TRIAL_DIFF_BYTES",
    "DatasetSplit",
    "EvaluationRequest",
    "Failure",
    "MutationRequest",
    "MutationResult",
    "Mutator",
    "OptimizationStopReason",
    "OptimizationResult",
    "OptimizeContext",
    "Optimizer",
    "OptimizeVariantRaw",
    "SplitFunction",
    "TrajectoryDisplay",
    "TrajectoryView",
    "TrialResolution",
]
