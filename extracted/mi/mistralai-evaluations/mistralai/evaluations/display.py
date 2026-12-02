from __future__ import annotations

import json
import math
from collections.abc import Callable, Iterable, Mapping
from typing import TYPE_CHECKING, Any, Literal

from colorama import Fore, Style

from mistralai.evaluations.display_format import EvaluatorFormatting, format_score_value, format_statistic_value
from mistralai.evaluations.goal import GoalSpec
from mistralai.evaluations.statistics import (
    CategoricalStatistics,
    EvaluatorStatistics,
    NumericStatistics,
    coverage_ratio,
    effective_statistic_values,
    successful_score_count,
)
from mistralai.evaluations.utils import serialize_for_json

if TYPE_CHECKING:
    from mistralai.evaluations.api_models import (
        EvaluationRunResponse,
        EvaluationRunScoreResponse,
        EvaluatorResponse,
        GoalResultItem,
    )
    from mistralai.evaluations.models import (
        EvaluationRun,
        EvaluationRunRecord,
        Evaluator,
        Generation,
        RunEvaluator,
        _Score,
    )
    from mistralai.evaluations.optimization.types import OptimizationResult

Level = Literal["run", "records", "generations", "scores"]
Mode = Literal["text", "json"]


def _indent(indent: int) -> str:
    parts = [f"{Fore.LIGHTBLACK_EX}│ {Style.RESET_ALL}" if i % 2 == 0 else "  " for i in range(indent)]
    return "".join(parts)


def _print_section_title(title: str, indent: int) -> None:
    print(f"{_indent(indent)}{Style.BRIGHT}{title}{Style.RESET_ALL}")


def _format_value(value: Any, max_length: int = 400, color: str = "") -> str:
    if isinstance(value, str):
        formatted = f'"{value}"' if len(value) <= max_length else f'"{value[:max_length]}..."'
    else:
        formatted = str(value)
        if len(formatted) > max_length:
            formatted = formatted[:max_length] + "..."
    return f"{color}{formatted}{Style.RESET_ALL}"


def _print_field(
    label: str, value: Any, indent: int, color: str = "", label_color: str = Style.DIM, max_length: int = 400
) -> None:
    formatted = _format_value(value, max_length=max_length, color=color)
    print(f"{_indent(indent)}{label_color}{label}:{Style.RESET_ALL} {formatted}")


_ARROWS = {"maximize": "↑", "minimize": "↓"}
_ARROWS_LEGEND = "↑ higher is better, ↓ lower is better"


def _arrow(evaluator: EvaluatorFormatting | None, metric: str | None = None) -> str:
    direction = evaluator.direction_of(metric) if evaluator is not None else None
    return f" {Style.DIM}{_ARROWS[direction]}{Style.RESET_ALL}" if direction is not None else ""


def _format_statistic(stat: EvaluatorStatistics, evaluator: EvaluatorFormatting | None) -> tuple[str, str]:
    if isinstance(stat, NumericStatistics):
        # The effective declared statistics, headline (first) first. Falls back to the historical
        # avg/min/max/std/count for old-shape payloads without a persisted declaration.
        parts = ", ".join(
            f"{value.id}={_statistic_text(value.id, value.value, evaluator)}"
            for value in effective_statistic_values(stat)
        )
        return "numeric", f"{parts} (sample_count={stat.sample_count}){_format_coverage(stat)}".lstrip()
    if isinstance(stat, CategoricalStatistics):
        return "categorical", f"frequencies={stat.frequencies}, count={stat.count}{_format_coverage(stat)}"
    return "unsupported", f"count={stat.count}{_format_coverage(stat)}"


def _format_coverage(stat: EvaluatorStatistics) -> str:
    """`` scored 3 / expected 4 (task errors 1, scorer errors 0)``, or nothing without counters."""
    if stat.expected_count is None:
        return ""
    return (
        f" scored {successful_score_count(stat)} / expected {stat.expected_count} "
        f"(task errors {stat.task_error_count or 0}, scorer errors {stat.scorer_error_count or 0})"
    )


def _statistic_text(stat_id: str, value: float | None, evaluator: EvaluatorFormatting | None) -> str:
    if evaluator is None:
        return str(value)
    return evaluator.format_statistic(stat_id, value)


def _print_statistics(
    statistics: dict[str, EvaluatorStatistics],
    indent: int,
    evaluators: Mapping[str, EvaluatorFormatting],
) -> None:
    if len(statistics) == 0:
        return
    with_direction = any(
        (evaluator := evaluators.get(name)) is not None and evaluator.direction_of() is not None for name in statistics
    )
    legend = f" ({_ARROWS_LEGEND})" if with_direction else ""
    print(f"{_indent(indent)}{Style.DIM}statistics{legend}:{Style.RESET_ALL}")
    for name, stat in statistics.items():
        evaluator = evaluators.get(name)
        stat_type, formatted = _format_statistic(stat, evaluator)
        print(
            f"{_indent(indent + 1)}{Fore.YELLOW}{name}:{Style.RESET_ALL} "
            f"{Fore.MAGENTA}({stat_type}) {formatted}{Style.RESET_ALL}{_arrow(evaluator)}"
        )


def _format_expect(spec: GoalSpec, stat_id: str, fmt: Callable[[float | None], str] = str) -> str:
    if spec.operator == "gte":
        return f"{stat_id} >= {fmt(spec.value)}"
    if spec.operator == "lte":
        return f"{stat_id} <= {fmt(spec.value)}"
    if spec.operator == "between":
        return f"{fmt(spec.min)} <= {stat_id} <= {fmt(spec.max)}"
    return str(spec)


def _format_expect_score(spec: GoalSpec, fmt: Callable[[float | None], str] = str) -> str:
    """Format a goal expectation for a single score (no metric prefix)."""
    if spec.operator == "gte":
        return f">= {fmt(spec.value)}"
    if spec.operator == "lte":
        return f"<= {fmt(spec.value)}"
    if spec.operator == "between":
        return f"{fmt(spec.min)} <= score <= {fmt(spec.max)}"
    return str(spec)


def _metric_formatter(
    evaluator: RunEvaluator | EvaluatorResponse | None, metric: str | None
) -> Callable[[float | None], str]:
    """Formats the numbers of a run evaluator goal on its value (``metric=None``) or one metric."""

    def fmt(value: float | None) -> str:
        if evaluator is None or value is None:
            return str(value)
        if metric is None:
            return evaluator.format_score(value)
        return evaluator.format_metric(metric, value)

    return fmt


def _statistic_formatter(evaluator: EvaluatorFormatting | None, stat_id: str) -> Callable[[float | None], str]:
    """Formats the numbers of a goal on statistic ``stat_id`` with the evaluator's display."""
    return lambda value: _statistic_text(stat_id, value, evaluator)


def _statistic_value(stat: NumericStatistics, stat_id: str) -> float | None:
    """The value of the declared statistic ``stat_id``, or ``None`` when it isn't present or isn't
    evaluable (empty sample). Reads the authoritative ``values``, falling back to the avg/min/max/std
    compatibility projection for legacy metric ids."""
    for value in effective_statistic_values(stat):
        if value.id == stat_id:
            return value.value
    return {"avg": stat.avg, "min": stat.min, "max": stat.max, "std": stat.std}.get(stat_id)


def _evaluate_goal(spec: GoalSpec, stat: NumericStatistics, stat_id: str) -> tuple[bool | None, float | None]:
    """Evaluate a goal against the statistic it targets, returning (verdict, actual_value). A missing
    value (empty sample) is not evaluable: verdict ``None``. Below the goal's ``min_coverage`` it fails."""
    actual = _statistic_value(stat, stat_id)
    if actual is None:
        return None, None
    verdict = spec.evaluate(actual)
    if verdict is True and not spec.covers(coverage_ratio(stat)):
        verdict = False
    return verdict, actual


def _coverage_reason(spec: GoalSpec, stat: EvaluatorStatistics) -> str:
    """`` (coverage 50% < 95%)`` when the goal's coverage condition fails, else nothing."""
    coverage = coverage_ratio(stat)
    if spec.min_coverage is None or coverage is None or spec.covers(coverage):
        return ""
    shown, minimum = _coverage_percents(coverage, spec.min_coverage)
    return f" {Fore.RED}(coverage {shown} < {minimum}){Style.RESET_ALL}"


def _coverage_percents(coverage: float, min_coverage: float) -> tuple[str, str]:
    """Both ratios as whole percents, or with one decimal when a coverage below the minimum would round to
    the same number ("74.9% < 75.0%", not "75% < 75%")."""
    shown, minimum = f"{coverage:.0%}", f"{min_coverage:.0%}"
    if coverage < min_coverage and shown == minimum:
        return f"{math.floor(coverage * 1000) / 10:.1f}%", f"{min_coverage:.1%}"
    return shown, minimum


def _fails_uncovered(spec: GoalSpec, stat: EvaluatorStatistics | None, stat_id: str) -> bool:
    """A goal whose statistic has no value (no successful score) fails when its coverage is below its
    ``min_coverage``, as the backend decides; otherwise it stays not evaluable."""
    if stat is None or spec.operator is None:
        return False
    if isinstance(stat, NumericStatistics) and _statistic_value(stat, stat_id) is not None:
        return False
    coverage = coverage_ratio(stat)
    return spec.min_coverage is not None and coverage is not None and not spec.covers(coverage)


def _format_verdict(result: bool | None) -> str:
    if result is True:
        return f"{Fore.GREEN}PASS{Style.RESET_ALL}"
    if result is False:
        return f"{Fore.RED}FAIL{Style.RESET_ALL}"
    return f"{Style.DIM}n/a{Style.RESET_ALL}"


def _get_goal_map(evaluators: list[Evaluator]) -> dict[str, GoalSpec]:
    """Per-generation goals."""
    return {e.name: e.goal for e in evaluators if e.goal is not None}


def _run_level_goal_entries(evaluators: list[Evaluator]) -> dict[str, list[tuple[GoalSpec, str]]]:
    """Run/record-level goals per evaluator, each paired with the statistic id it targets.

    Shares the optimizer/backend definition (:func:`objective._run_level_goals`): the legacy
    ``aggregate_goal`` (or, only when ``statistics`` is omitted, the per-generation ``goal``) plus
    every statistic-level goal from an explicit declaration. So a ``percentile(95, goal=lte(500))``
    is shown, all of an evaluator's goals are shown together (not hidden by ``aggregate_goal``), and
    the per-generation ``goal`` is not shown as a run gate once ``statistics`` is explicit.
    """
    from mistralai.evaluations.optimization import objective

    entries: dict[str, list[tuple[GoalSpec, str]]] = {}
    for evaluator in evaluators:
        goals = objective._run_level_goals(evaluator)
        if goals:
            entries[evaluator.name] = goals
    return entries


def _plural(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def _empty_sample_reasons(generations: list[Generation], evaluators: Iterable[Evaluator]) -> dict[str, str]:
    """Per evaluator with no successful score over these generations (a run, a record or one generation)
    because tasks or scorers failed, why, as AI Studio words it ("0/4 scores, 4 scorer errors"): its goals
    at that scope fail. An evaluator whose scorer returned no value for every record, with nothing failed,
    is left out: its goals stay not evaluable."""
    task_errors = sum(generation.status == "error" for generation in generations)
    reasons: dict[str, str] = {}
    for evaluator in evaluators:
        scores = [
            score
            for generation in generations
            if generation.status != "error"
            for score in generation.scores.get(evaluator.name, [])
        ]
        if any(score.status == "success" and score.value is not None for score in scores):
            continue
        scorer_errors = sum(score.status == "error" for score in scores)
        if task_errors + scorer_errors == 0:
            continue
        # In scores, like the coverage counters: a failed generation loses its ``num_scores`` scores.
        lost_to_tasks = task_errors * evaluator.num_scores
        parts = [f"0/{len(generations) * evaluator.num_scores} scores"]
        if lost_to_tasks:
            parts.append(_plural(lost_to_tasks, "task error"))
        if scorer_errors:
            parts.append(_plural(scorer_errors, "scorer error"))
        reasons[evaluator.name] = ", ".join(parts)
    return reasons


def _print_goals(
    goal_entries: dict[str, list[tuple[GoalSpec, str]]],
    statistics: dict[str, EvaluatorStatistics],
    indent: int,
    evaluators: Mapping[str, EvaluatorFormatting],
    empty_sample_reasons: Mapping[str, str] | None = None,
) -> None:
    """``empty_sample_reasons``: the evaluators whose goals fail for lack of any successful score at this
    scope, with why."""
    if not goal_entries:
        return
    print(f"{_indent(indent)}{Style.DIM}goals:{Style.RESET_ALL}")
    for name, goals in goal_entries.items():
        stat = statistics.get(name)
        reason = (empty_sample_reasons or {}).get(name)
        for spec, stat_id in goals:
            fmt = _statistic_formatter(evaluators.get(name), stat_id)
            spec_str = _format_expect(spec, stat_id, fmt)
            if reason is not None and spec.operator is not None:
                print(
                    f"{_indent(indent + 1)}{Fore.YELLOW}{name}:{Style.RESET_ALL} "
                    f"expect {spec_str} → {_format_verdict(False)} {Style.DIM}({reason}){Style.RESET_ALL}"
                )
                continue
            if stat is not None and _fails_uncovered(spec, stat, stat_id):
                print(
                    f"{_indent(indent + 1)}{Fore.YELLOW}{name}:{Style.RESET_ALL} "
                    f"expect {spec_str} → {_format_verdict(False)}{_coverage_reason(spec, stat)}"
                )
                continue
            if isinstance(stat, NumericStatistics):
                result, actual = _evaluate_goal(spec, stat, stat_id)
                verdict = _format_verdict(result)
                print(
                    f"{_indent(indent + 1)}{Fore.YELLOW}{name}:{Style.RESET_ALL} "
                    f"expect {spec_str} → {stat_id}={fmt(actual)} → {verdict}{_coverage_reason(spec, stat)}"
                )
            else:
                print(f"{_indent(indent + 1)}{Fore.YELLOW}{name}:{Style.RESET_ALL} expect {spec_str}")


def _print_record_goals(
    goal_map: dict[str, GoalSpec],
    generations: list[Generation],
    indent: int,
    evaluators: Mapping[str, Evaluator],
) -> None:
    if not goal_map or len(generations) <= 1:
        return
    print(f"{_indent(indent)}{Style.DIM}goals:{Style.RESET_ALL}")
    reasons_by_generation = [_empty_sample_reasons([gen], evaluators.values()) for gen in generations]
    for name, spec in goal_map.items():
        if spec.operator is None:
            continue
        passed = 0
        total = 0
        metric = spec.metric or "avg"
        for gen, reasons in zip(generations, reasons_by_generation, strict=True):
            stat = gen.statistics.get(name)
            if name in reasons:
                total += 1  # no successful score because the task or the scorer failed: the goal fails
                continue
            if _fails_uncovered(spec, stat, metric):
                total += 1  # no value and coverage below min_coverage: the goal fails
                continue
            if stat is not None and isinstance(stat, NumericStatistics):
                total += 1
                result, _ = _evaluate_goal(spec, stat, metric)
                if result is True:
                    passed += 1
        if total > 0:
            color = Fore.GREEN if passed == total else Fore.RED if passed == 0 else Fore.YELLOW
            print(
                f"{_indent(indent + 1)}{Fore.YELLOW}{name}:{Style.RESET_ALL} "
                f"{color}{passed}/{total} generations passed{Style.RESET_ALL} "
                f"(expect {_format_expect(spec, metric, _statistic_formatter(evaluators.get(name), metric))})"
            )


def _run_goals(evaluator: RunEvaluator | EvaluatorResponse | None) -> list[GoalSpec]:
    return list(evaluator.goals or []) if evaluator is not None else []


def _format_metrics(
    score: _Score, evaluator: RunEvaluator | EvaluatorResponse | None, *, with_verdicts: bool = True
) -> str:
    """The score's metrics in order, each formatted with its display, marked ✓/✗ when a goal targets it
    (unless ``with_verdicts`` is off) and with its direction."""
    goals = {goal.metric: goal for goal in _run_goals(evaluator)} if with_verdicts else {}
    parts = []
    for name, value in score.metrics.items():
        formatted = (
            evaluator.format_metric(name, value) if evaluator is not None else format_statistic_value(value, None)
        )
        part = f"{Style.DIM}{name}{Style.RESET_ALL} {Fore.CYAN}{formatted}"
        goal = goals.get(name)
        if goal is not None and goal.operator is not None:
            part += f" {Fore.GREEN}✓" if goal.evaluate(value) else f" {Fore.RED}✗"
        parts.append(part + Style.RESET_ALL + _arrow(evaluator, name))
    return "  ".join(parts)


def _run_score_verdict(
    score: _Score, number: float | None, evaluator: RunEvaluator | EvaluatorResponse | None
) -> bool | None:
    """The run evaluator's verdict over all its goals, value and metrics: it passes only when every goal
    passes, as AI Studio decides. ``None`` when it has no goal, or a goal could not be evaluated."""
    goals = [goal for goal in _run_goals(evaluator) if goal.operator is not None]
    if not goals:
        return None
    results: list[bool | None] = []
    for goal in goals:
        if goal.metric is None:
            results.append(goal.evaluate(number) if number is not None else None)
            continue
        # A goal on a metric the scorer did not return fails.
        value = score.metrics.get(goal.metric)
        results.append(goal.evaluate(value) if value is not None else False)
    if False in results:
        return False
    if None in results:
        return None
    return True


def _print_run_score(
    name: str,
    score: _Score,
    evaluator: RunEvaluator | EvaluatorResponse | None,
    indent: int,
    *,
    with_verdicts: bool = True,
) -> None:
    """One run score line. ``with_verdicts=False`` leaves the goal verdicts out: a run read back from the
    API prints the server's own verdicts from ``goal_results`` instead."""
    number = score.value if isinstance(score.value, int | float) and not isinstance(score.value, bool) else None
    # Every value goes through the formatter (``true``, compact JSON), as AI Studio shows it.
    value = evaluator.format_score(score.value) if evaluator is not None else format_score_value(score.value, None)
    line = f"{_indent(indent)}{Fore.YELLOW}{name}:{Style.RESET_ALL} {Fore.CYAN}{value}{Style.RESET_ALL}"
    if number is not None:
        line += _arrow(evaluator)
    goals = _run_goals(evaluator)
    value_goal = next((goal for goal in goals if goal.metric is None), None)
    if value_goal is not None and number is not None:
        line += f" (expect {_format_expect_score(value_goal, _metric_formatter(evaluator, None))})"
    if score.metrics:
        line += f"  {_format_metrics(score, evaluator, with_verdicts=with_verdicts)}"
    if not with_verdicts:
        print(line)
        return
    # One verdict for the whole evaluator, after its metrics: a metric goal that fails fails the evaluator.
    if any(goal.operator is not None for goal in goals):
        line += f" → {_format_verdict(_run_score_verdict(score, number, evaluator))}"
    print(line)
    # A goal on a metric the scorer did not return fails: say so, it has no number to show.
    for goal in goals:
        if goal.metric is not None and goal.operator is not None and goal.metric not in score.metrics:
            expect = _format_expect(goal, goal.metric, _metric_formatter(evaluator, goal.metric))
            print(
                f"{_indent(indent + 1)}expect {expect} → {_format_verdict(False)} "
                f"{Style.DIM}(the scorer did not return metric '{goal.metric}'){Style.RESET_ALL}"
            )


def _print_run_scores(
    run_scores: Mapping[str, _Score],
    run_evaluators: Mapping[str, RunEvaluator | EvaluatorResponse],
    indent: int,
    *,
    with_verdicts: bool = True,
) -> None:
    if len(run_scores) == 0:
        return
    print(f"{_indent(indent)}{Style.DIM}run_scores:{Style.RESET_ALL}")
    for evaluator, score in run_scores.items():
        if score.status == "error":
            error_text = f"FAILED: {score.error or 'unknown error'}"
            _print_field(evaluator, error_text, indent + 1, color=Fore.RED, label_color=Fore.YELLOW)
        else:
            _print_run_score(evaluator, score, run_evaluators.get(evaluator), indent + 1, with_verdicts=with_verdicts)
        if score.rationale is not None:
            _print_field("rationale", score.rationale, indent + 2, color=Style.DIM, max_length=200)


def _print_run_tree(run: EvaluationRun, level: Level) -> None:
    goal_map = _get_goal_map(run.evaluators)
    run_level_goals = _run_level_goal_entries(run.evaluators)
    run_evaluators = {e.name: e for e in run.run_evaluators}
    evaluators = {e.name: e for e in run.evaluators}
    _print_section_title("Run", 0)
    if run.name is not None:
        _print_field("name", run.name, 1)
    if run.evaluation_slug is not None:
        _print_field("evaluation_slug", str(run.evaluation_slug), 1)
    _print_field("tags", list(run.tags), 1)
    if len(run.metadata) > 0:
        _print_field("metadata", run.metadata, 1, color=Style.DIM)
    _print_statistics(run.statistics, 1, evaluators)
    _print_failed_records(run, 1)
    all_generations = [generation for record in run.output_records for generation in record.generations]
    _print_goals(run_level_goals, run.statistics, 1, evaluators, _empty_sample_reasons(all_generations, run.evaluators))
    _print_run_scores(run.run_scores, run_evaluators, 1)
    if level in ("records", "generations", "scores"):
        _print_section_title("Records", 1)
        for i, record in enumerate(run.output_records):
            _print_record_tree(record, i, len(run.output_records), level, goal_map, run_level_goals, evaluators)


def _print_failed_records(run: EvaluationRun, indent: int) -> None:
    failed = run.failed_record_count
    if failed == 0:
        return
    print(
        f"{_indent(indent)}{Fore.RED}{failed}/{len(run.output_records)} records failed{Style.RESET_ALL}"
        f"{Style.DIM} (what failed is not in the statistics){Style.RESET_ALL}"
    )


def _print_record_tree(
    record: EvaluationRunRecord,
    i: int,
    total: int,
    level: Level,
    goal_map: dict[str, GoalSpec],
    run_level_goals: dict[str, list[tuple[GoalSpec, str]]],
    evaluators: Mapping[str, Evaluator],
) -> None:
    _print_section_title(f"Record {i + 1}/{total}", 2)
    _print_field("input", dict(record.input_record), 3)
    if len(record.metadata) > 0:
        _print_field("metadata", record.metadata, 3, color=Style.DIM)
    _print_statistics(record.statistics, 3, evaluators)
    record_reasons = _empty_sample_reasons(record.generations, evaluators.values())
    _print_goals(run_level_goals, record.statistics, 3, evaluators, record_reasons)
    _print_record_goals(goal_map, record.generations, 3, evaluators)
    if level in ("generations", "scores"):
        _print_section_title("Generations", 3)
        for i, generation in enumerate(record.generations):
            _print_generation_tree(generation, i, len(record.generations), level, goal_map, evaluators)


def _print_generation_tree(
    generation: Generation,
    i: int,
    total: int,
    level: Level,
    goal_map: dict[str, GoalSpec],
    evaluators: Mapping[str, Evaluator],
) -> None:
    if generation.status == "error":
        _print_section_title(f"Generation {i + 1}/{total} {Fore.RED}[FAILED]{Style.RESET_ALL}", 4)
        _print_field("error", generation.error or "unknown error", 5, color=Fore.RED)
    else:
        _print_section_title(f"Generation {i + 1}/{total}", 4)
        _print_field("output", generation.output, 5, color=Fore.GREEN)
    if len(generation.metadata) > 0:
        _print_field("metadata", generation.metadata, 5, color=Style.DIM)
    _print_statistics(generation.statistics, 5, evaluators)
    # Per-generation goals target avg (or the goal's legacy metric) on the generation's own stat.
    gen_goal_entries: dict[str, list[tuple[GoalSpec, str]]] = {
        name: [(spec, str(spec.metric or "avg"))] for name, spec in goal_map.items()
    }
    _print_goals(
        gen_goal_entries, generation.statistics, 5, evaluators, _empty_sample_reasons([generation], evaluators.values())
    )
    if level == "scores":
        print(f"{_indent(5)}{Style.DIM}scores:{Style.RESET_ALL}")
        for name, scores in generation.scores.items():
            evaluator = evaluators.get(name)
            print(f"{_indent(6)}{Fore.YELLOW}{name}:{Style.RESET_ALL}")
            for j, score in enumerate(scores):
                if score.status == "error":
                    error_text = f"FAILED: {score.error or 'unknown error'}"
                    _print_field(f"[{j + 1}]", error_text, 7, color=Fore.RED, label_color=Fore.RESET)
                else:
                    # Every value goes through the formatter (``true``, ``pass``, compact JSON), as AI Studio shows it.
                    formatted = (
                        evaluator.format_score(score.value)
                        if evaluator is not None
                        else format_score_value(score.value, None)
                    )
                    print(
                        f"{_indent(7)}{Fore.RESET}[{j + 1}]:{Style.RESET_ALL} {Fore.CYAN}{formatted}{Style.RESET_ALL}"
                    )
                if score.rationale is not None:
                    _print_field("rationale", score.rationale, 8, color=Style.DIM, max_length=200)
                if len(score.metadata) > 0:
                    _print_field("metadata", score.metadata, 8, color=Style.DIM)


def show_run(run: EvaluationRun, mode: Mode = "text", level: Level = "run") -> None:
    if mode == "text":
        _print_run_tree(run, level)
        if run.run_url is not None:
            print(f"\n{Style.DIM}View results in AI Studio:{Style.RESET_ALL} {Fore.CYAN}{run.run_url}{Style.RESET_ALL}")
    elif mode == "json":
        exclude: dict[str, bool | dict] = {
            "evaluators": {"__all__": {"scorer"}},
            "run_evaluators": {"__all__": {"scorer"}},
            "task": True,
        }
        if level == "run":
            exclude["dataset"] = True
            exclude["output_records"] = True
        elif level == "records":
            exclude["output_records"] = {"__all__": {"generations"}}
        elif level == "generations":
            exclude["output_records"] = {"__all__": {"generations": {"__all__": {"scores"}}}}

        data = run.model_dump(exclude=exclude)
        print(json.dumps(serialize_for_json(data), indent=2))


def _goal_result_expect(item: GoalResultItem, fmt: Callable[[float | None], str]) -> str:
    if item.operator == "gte":
        return f"{item.metric} >= {fmt(item.target)}"
    if item.operator == "lte":
        return f"{item.metric} <= {fmt(item.target)}"
    if item.operator == "between":
        return f"{fmt(item.target_min)} <= {item.metric} <= {fmt(item.target_max)}"
    return item.metric


def _print_goal_results(run: EvaluationRunResponse, indent: int) -> None:
    """The goals the API evaluated, each threshold and actual value formatted with its evaluator's display."""
    if not run.goal_results:
        return
    run_evaluator_names = {evaluator.name for evaluator in run.run_evaluators}
    print(f"{_indent(indent)}{Style.DIM}goals:{Style.RESET_ALL}")
    for name, result in run.goal_results.items():
        evaluator = next((e for e in (*run.evaluators, *run.run_evaluators) if e.name == name), None)
        for item in result.results:
            if name in run_evaluator_names:
                # A run evaluator goal targets its value ("value") or one metric.
                fmt = _metric_formatter(evaluator, None if item.metric == "value" else item.metric)
            else:
                fmt = _statistic_formatter(evaluator, item.metric)
            print(
                f"{_indent(indent + 1)}{Fore.YELLOW}{name}:{Style.RESET_ALL} expect {_goal_result_expect(item, fmt)} "
                f"→ {item.metric}={fmt(item.actual)} → {_format_verdict(item.passed)}"
            )
        for missing in result.missing:
            print(
                f"{_indent(indent + 1)}{Fore.YELLOW}{name}:{Style.RESET_ALL} {_format_verdict(False)} "
                f"{Style.DIM}({missing.message}){Style.RESET_ALL}"
            )


def _to_score(score: EvaluationRunScoreResponse) -> _Score:
    from mistralai.evaluations.models import _Score

    return _Score(
        value=score.value,
        rationale=score.rationale,
        metrics=[metric.model_dump() for metric in score.metrics or []],
        status="error" if score.status == "error" else "success",
        error=score.error,
    )


def show_run_response(run: EvaluationRunResponse) -> None:
    """A run read back from the API: its statistics, goals and run scores, formatted as AI Studio shows them."""
    _print_section_title("Run", 0)
    _print_field("name", run.name, 1)
    if run.status is not None:
        _print_field("status", run.status, 1)
    _print_field("tags", list(run.tags), 1)
    if len(run.metadata) > 0:
        _print_field("metadata", run.metadata, 1, color=Style.DIM)
    _print_statistics(run.statistics, 1, {evaluator.name: evaluator for evaluator in run.evaluators})
    _print_goal_results(run, 1)
    run_scores = {name: _to_score(score) for name, score in run.run_scores.items()}
    # The server's verdicts are in goal_results above: do not compute a second, local one.
    run_evaluators = {evaluator.name: evaluator for evaluator in run.run_evaluators}
    _print_run_scores(run_scores, run_evaluators, 1, with_verdicts=False)


def show_optimization_result(result: OptimizationResult) -> None:
    """Terminal summary: baseline vs optimized + the search trajectory."""
    baseline, optimized = result.baseline, result.optimized
    if result.improved:
        arrow = f"{Fore.GREEN}↑ improved{Style.RESET_ALL}"
        label = "OPTIMIZED"
    elif optimized.params != baseline.params:
        arrow = f"{Fore.YELLOW}best attempt (no winner){Style.RESET_ALL}"
        label = "BEST TRY "
    else:
        arrow = "no improvement"
        label = "OPTIMIZED"
    bright = Style.BRIGHT
    reset = Style.RESET_ALL
    header = "=== Optimization result ==="
    if result.algorithm:
        header = f"=== Optimization result ({result.algorithm}) ==="
    print(f"\n{bright}{header}{reset}")
    print(f"{bright}INITIAL{reset}   score {baseline.score:.3f}")
    print(f"          {baseline.params}")
    print(f"{bright}{label}{reset} score {optimized.score:.3f} ({result.improvement:+.3f}, {arrow})")
    print(f"          {optimized.params}")
    if optimized.run_url:
        print(f"          {optimized.run_url}")

    trajectory = f"Trajectory ({len(result.candidates)} candidates)"
    print(f"\n{bright}{trajectory}{reset}  (✓/✗ = passes goal thresholds)")
    for candidate in result.candidates:
        gate = f"{Fore.GREEN}✓{Style.RESET_ALL}" if candidate.passed_goals else f"{Fore.RED}✗{Style.RESET_ALL}"
        metrics = "  ".join(f"{name}={value:.2f}" for name, value in candidate.per_evaluator.items())
        parent = f" ←gen{candidate.parent_id}" if candidate.parent_id is not None else " (seed)"
        print(f"  {gate} gen{candidate.gen:<3} agg={candidate.aggregate:.3f}  {metrics}{parent}")
