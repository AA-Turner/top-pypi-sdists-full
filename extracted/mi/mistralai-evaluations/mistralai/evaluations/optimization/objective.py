"""Objective + gate helpers shared by every optimizer runtime.

Pure functions (no I/O) so both the in-process SDK runtime and the workflow runtime derive
the objective the same way, from the same source of truth — the evaluators' ``Goal``s.
"""

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Literal

from mistralai.evaluations.statistics import NumericStatistics, effective_statistic_values

if TYPE_CHECKING:
    from mistralai.evaluations.goal import GoalSpec
    from mistralai.evaluations.models import Evaluator, RunEvaluator


def _run_level_goals(evaluator: "Evaluator") -> "list[tuple[GoalSpec, str]]":
    """Every goal that gates the run, paired with the canonical statistic id it targets.

    When ``statistics`` is omitted this is the historical ``aggregate_goal`` or per-generation
    ``goal`` (targeting ``metric`` or ``avg``). When ``statistics`` is explicit the per-generation
    ``goal`` is never promoted to a run-level gate: only a legacy ``aggregate_goal`` and the
    statistic-level goals gate, each against its own declared statistic (``avg``, ``p95``, …).
    """
    goals: list[tuple[GoalSpec, str]] = []
    if evaluator.statistics is None:
        legacy = evaluator.aggregate_goal or evaluator.goal
        if legacy is not None:
            goals.append((legacy, legacy.metric or "avg"))
        return goals
    if evaluator.aggregate_goal is not None:
        goals.append((evaluator.aggregate_goal, evaluator.aggregate_goal.metric or "avg"))
    goals.extend((spec.goal, spec.id) for spec in evaluator.statistics if spec.goal is not None)
    return goals


def effective_goal(evaluator: "Evaluator") -> "GoalSpec | None":
    """The primary run-level goal (for objective sign and the mutator's target display).

    The ``aggregate_goal`` if set; else, when ``statistics`` is omitted, the per-generation
    ``goal``; else the first declared statistic-level goal. The per-generation ``goal`` is never
    promoted once ``statistics`` is explicit.
    """
    goals = _run_level_goals(evaluator)
    return goals[0][0] if goals else None


def _statistic_value(stat: NumericStatistics, stat_id: str) -> float | None:
    """The value of the statistic ``stat_id`` (``avg``/``min``/``max``/``std``/``p95``…), or None
    when it isn't present or isn't evaluable (empty sample). Reads the declared ``values`` first,
    then the always-computed avg/min/max/std compatibility projection for legacy metric targets."""
    for value in effective_statistic_values(stat):
        if value.id == stat_id:
            return value.value
    return {"avg": stat.avg, "min": stat.min, "max": stat.max, "std": stat.std}.get(stat_id)


def declared_direction(evaluator: "Evaluator") -> Literal["maximize", "minimize"] | None:
    """The direction the evaluator declares: its explicit ``direction`` if set, else inferred from
    its run-level goals, else None (no direction). The objective is the evaluator's average, so a
    goal on ``avg`` is authoritative for the sign; failing that, a latency
    ``percentile(95, goal=lte(...))`` still resolves to minimize when the level goals agree, while a
    secondary ceiling never flips it."""
    if evaluator.direction is not None:
        return evaluator.direction
    goals = _run_level_goals(evaluator)
    # A goal on the objective statistic (the average) is authoritative for the objective's sign.
    for goal, stat_id in goals:
        if stat_id == "avg" and goal.operator in ("gte", "lte"):
            return "minimize" if goal.operator == "lte" else "maximize"
    # No avg goal: infer only when the level goals (excluding the spread stat ``std``) unanimously
    # agree, so a lone latency percentile ``lte`` minimizes but a secondary goal can't flip the sign.
    operators = {goal.operator for goal, stat_id in goals if stat_id != "std" and goal.operator in ("gte", "lte")}
    if operators == {"lte"}:
        return "minimize"
    if operators == {"gte"}:
        return "maximize"
    return None


def resolved_direction(evaluator: "Evaluator") -> Literal["maximize", "minimize"]:
    """The objective's sign: the declared direction, else maximize. The optimizer needs a sign for
    every evaluator; what is sent to AI Studio is :func:`declared_direction`, which stays None."""
    return declared_direction(evaluator) or "maximize"


def run_declared_direction(evaluator: "RunEvaluator") -> Literal["maximize", "minimize"] | None:
    """Direction of a run-level evaluator's main value: its explicit direction if set, else inferred from
    the goal on the value (``lte`` -> minimize, ``gte`` -> maximize), else None. Goals on metrics never
    count. Run evaluators have no ``aggregate_goal``, so this can't go through :func:`declared_direction`."""
    if evaluator.value_direction is not None:
        return evaluator.value_direction
    value_goal = next((goal for goal in evaluator.goals if goal.metric is None), None)
    if value_goal is None:
        return None
    if value_goal.operator == "lte":
        return "minimize"
    if value_goal.operator == "gte":
        return "maximize"
    return None


def run_resolved_direction(evaluator: "RunEvaluator") -> Literal["maximize", "minimize"]:
    """:func:`run_declared_direction`, else maximize."""
    return run_declared_direction(evaluator) or "maximize"


def direction(evaluator: "Evaluator") -> float:
    """+1 to maximize, -1 to minimize — from the evaluator's resolved direction."""
    return -1.0 if resolved_direction(evaluator) == "minimize" else 1.0


def directions(evaluators: "list[Evaluator]") -> dict[str, float]:
    return {e.name: direction(e) for e in evaluators}


def windows(evaluators: "list[Evaluator]") -> dict[str, tuple[float, float]]:
    """Per-evaluator normalization window used for **scoring** — an unspecified window
    (``min_value``/``max_value`` left ``None``) falls back to the [0,1] identity here, without
    fabricating a declared bound on the evaluator itself."""
    return {
        e.name: (0.0 if e.min_value is None else e.min_value, 1.0 if e.max_value is None else e.max_value)
        for e in evaluators
    }


def _normalize(raw: float, lo: float, hi: float) -> float:
    """Min-max ``raw`` into [0,1] against ``[lo, hi]``, clipped. Degenerate window → 0.0."""
    span = hi - lo
    if span <= 0:
        return 0.0
    t = (raw - lo) / span
    return 0.0 if t < 0.0 else 1.0 if t > 1.0 else t


def combine(
    scores: Mapping[str, float],
    dirs: Mapping[str, float],
    weights: Mapping[str, float],
    windows: Mapping[str, tuple[float, float]] | None = None,
) -> float:
    """Weighted mean of per-metric scores, each min-max normalized to [0,1] against its window
    and flipped for ``minimize`` metrics so higher is always better. ``weight=0`` drops a metric
    from the objective (still gated elsewhere). Missing window defaults to the [0,1] identity."""
    windows = windows or {}
    total = 0.0
    weight_sum = 0.0
    for name, sign in dirs.items():
        if name not in scores:
            continue
        weight = weights.get(name, 1.0)
        lo, hi = windows.get(name, (0.0, 1.0))
        norm = _normalize(scores[name], lo, hi)
        if sign < 0:
            norm = 1.0 - norm
        total += weight * norm
        weight_sum += weight
    return total / weight_sum if weight_sum else 0.0


def averages(statistics: Mapping[str, Any]) -> dict[str, float]:
    """Per-evaluator averages from a run's numeric statistics.

    Reads the always-computed internal average (the compatibility projection), *not* the declared
    public ``values`` — so the optimizer objective is unchanged whether or not the evaluator declares
    ``Statistic.avg()``. An empty sample (``avg is None``) contributes no objective signal.
    """
    return {
        name: stat.avg
        for name, stat in statistics.items()
        if isinstance(stat, NumericStatistics) and stat.avg is not None
    }


def _target_str(goal: "GoalSpec", stat_id: str) -> str | None:
    """Human-readable gate target, prefixed with the statistic it targets when it isn't ``avg``
    (so a ``min`` goal reads ``min >= 0.8``, and a ``p95`` goal reads ``p95 <= 500``)."""
    if goal.operator is None:
        return None
    prefix = f"{stat_id} " if stat_id != "avg" else ""
    if goal.operator == "gte":
        return f"{prefix}>= {goal.value}"
    if goal.operator == "lte":
        return f"{prefix}<= {goal.value}"
    if goal.operator == "between":
        return f"{prefix}in [{goal.min}, {goal.max}]"
    return None


def gate(evaluator: "Evaluator", statistics: Mapping[str, Any]) -> bool | None:
    """Per-evaluator gate: the AND of every threshold ``Goal`` the evaluator declares (the legacy
    ``aggregate_goal``/``goal`` and each statistic-level goal), each checked against the statistic
    it targets. ``None`` when the evaluator declares no threshold goal — nothing to gate on."""
    threshold_goals = [(goal, stat_id) for goal, stat_id in _run_level_goals(evaluator) if goal.operator is not None]
    if not threshold_goals:
        return None
    stat = statistics.get(evaluator.name)
    if not isinstance(stat, NumericStatistics):
        return False  # a real threshold we can't verify fails closed
    for goal, stat_id in threshold_goals:
        value = _statistic_value(stat, stat_id)
        if value is None or goal.evaluate(value) is False:
            return False
    return True


def passes_gates(evaluators: "list[Evaluator]", statistics: Mapping[str, Any]) -> bool:
    """True iff every evaluator's :func:`gate` passes. A candidate that fails a hard target (e.g.
    conciseness avg >= 0.3, or latency p95 <= 500) can't be crowned the winner. Statistic-level
    goals participate here on their own declared statistic, not just avg/min/max/std."""
    return all(gate(evaluator, statistics) is not False for evaluator in evaluators)


def _reported_goal(evaluator: "Evaluator", stat: Any) -> "tuple[GoalSpec, str] | None":
    """The goal to surface in the mutator report: the first *failing* threshold goal (so the shown
    target/actual explain a ``False`` verdict rather than a passing secondary goal), else the first
    threshold goal."""
    threshold = [(goal, stat_id) for goal, stat_id in _run_level_goals(evaluator) if goal.operator is not None]
    if not threshold:
        return None
    if isinstance(stat, NumericStatistics):
        for goal, stat_id in threshold:
            value = _statistic_value(stat, stat_id)
            if value is None or goal.evaluate(value) is False:
                return goal, stat_id
    return threshold[0]


def gate_report(
    evaluators: "list[Evaluator]",
    statistics: Mapping[str, Any],
    *,
    record_count: int | None = None,
    failed_record_count: int = 0,
) -> list[dict[str, Any]]:
    """Per-evaluator breakdown for the mutator: the objective's value (``avg``), the gate target
    (with the statistic it targets) plus the actual value on that statistic, and the pass/fail
    verdict. Computed here — where the real ``Goal`` and full statistics live — so a goal on
    ``min``/``max``/``std`` is reported against the right stat, never a lossy avg-only view.

    With ``record_count``, each entry also says how many records failed: they are not in ``avg``."""
    report: list[dict[str, Any]] = []
    for evaluator in evaluators:
        stat = statistics.get(evaluator.name)
        avg = stat.avg if isinstance(stat, NumericStatistics) else None
        entry: dict[str, Any] = {"name": evaluator.name, "avg": avg, "target": None, "actual": None, "passed": None}
        if record_count is not None:
            entry["records"] = record_count
            entry["failed_records"] = failed_record_count
        reported = _reported_goal(evaluator, stat)
        if reported is not None:
            goal, stat_id = reported
            entry["target"] = _target_str(goal, stat_id)
            if isinstance(stat, NumericStatistics):
                entry["actual"] = _statistic_value(stat, stat_id)
            entry["passed"] = gate(evaluator, statistics)
        report.append(entry)
    return report


def objective_spec(evaluator: "Evaluator", weight: float) -> dict[str, Any]:
    """Serializable description of one objective, so the mutator knows what each metric
    means, which way is better, and any target — not just an opaque number."""
    dir_str = "lower is better" if resolved_direction(evaluator) == "minimize" else "higher is better"
    primary = next((pair for pair in _run_level_goals(evaluator) if pair[0].operator is not None), None)
    target = _target_str(primary[0], primary[1]) if primary is not None else None
    return {
        "name": evaluator.name,
        "description": evaluator.description or "",
        "direction": dir_str,
        "target": target,
        "weight": weight,
        "min_value": evaluator.min_value,
        "max_value": evaluator.max_value,
    }
