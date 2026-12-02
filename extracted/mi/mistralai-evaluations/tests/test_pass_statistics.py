"""Tests for the pass@k / pass^k statistics (``Statistic.pass_at`` / ``Statistic.pass_k``)."""

import pydantic
import pytest

from mistralai.evaluations import Evaluator
from mistralai.evaluations.execution import _update_record_statistics, refresh_run_statistics
from mistralai.evaluations.goal import GoalSpec
from mistralai.evaluations.models import EvaluationRun, EvaluationRunRecord, Generation, _Score
from mistralai.evaluations.statistic import (
    PassStatisticSpec,
    Statistic,
    StatisticSpec,
    resolve_pass_statistic_k,
)
from mistralai.evaluations.statistics import (
    EvaluatorStatistics,
    NumericStatistics,
    UnsupportedStatistics,
    compute_statistics,
)


def _values(result: EvaluatorStatistics) -> dict[str, tuple[float | None, int | None]]:
    assert isinstance(result, NumericStatistics)
    assert result.values is not None
    return {v.id: (v.value, v.sample_count) for v in result.values}


# --- Declaration (spec) -----------------------------------------------------


def test_factory_ids_and_wire_shape() -> None:
    assert Statistic.pass_at(5, threshold=0.5).id == "pass_at_5"
    assert Statistic.pass_k(3, threshold=1).id == "pass_k_3"
    # k=None (unresolved) is a readable placeholder until the run's num_generations resolves it.
    assert Statistic.pass_at(threshold=0.5).id == "pass_at_num_generations"
    spec = Statistic.pass_at(5, threshold=0.5, goal=GoalSpec(operator="gte", value=0.5))
    dumped = spec.model_dump(mode="json")
    assert dumped["kind"] == "pass_at"
    assert dumped["k"] == 5
    assert dumped["threshold"] == 0.5
    assert dumped["goal"]["operator"] == "gte"


@pytest.mark.parametrize("k", [0, -1, True, 2.5, "2"])
def test_spec_rejects_invalid_k(k: object) -> None:
    with pytest.raises(pydantic.ValidationError):
        PassStatisticSpec(kind="pass_at", k=k, threshold=0.5)


def test_spec_threshold_required_and_strict() -> None:
    with pytest.raises(pydantic.ValidationError):
        PassStatisticSpec(kind="pass_at", k=2)  # type: ignore[call-arg]
    with pytest.raises(pydantic.ValidationError):
        PassStatisticSpec(kind="pass_k", k=2, threshold="0.5")
    assert PassStatisticSpec(kind="pass_k", k=2, threshold=1).threshold == 1


def test_spec_goal_must_not_set_metric() -> None:
    with pytest.raises(pydantic.ValidationError, match="must not set 'metric'"):
        PassStatisticSpec(kind="pass_at", k=2, threshold=0.5, goal=GoalSpec(operator="gte", value=0.5, metric="avg"))


def test_duplicate_pass_ids_rejected_on_evaluator() -> None:
    with pytest.raises(pydantic.ValidationError, match="duplicate statistic"):
        Evaluator(
            name="acc",
            scorer=lambda i, o: 1,
            statistics=[Statistic.pass_at(threshold=0.5), Statistic.pass_at(threshold=0.6)],
        )
    with pytest.raises(pydantic.ValidationError, match="duplicate statistic"):
        Evaluator(
            name="acc",
            scorer=lambda i, o: 1,
            statistics=[Statistic.pass_at(5, threshold=0.5), Statistic.pass_at(5, threshold=0.6)],
        )
    # Different k (or kinds) coexist.
    Evaluator(
        name="acc",
        scorer=lambda i, o: 1,
        statistics=[
            Statistic.pass_at(3, threshold=0.5),
            Statistic.pass_at(5, threshold=0.5),
            Statistic.pass_k(3, threshold=0.5),
        ],
    )


# --- k resolution -----------------------------------------------------------


def test_resolve_pass_statistic_k() -> None:
    assert resolve_pass_statistic_k(None, 4) is None
    specs: list[StatisticSpec] = [Statistic.pass_at(threshold=0.5), Statistic.pass_k(2, threshold=0.5), Statistic.avg()]
    resolved = resolve_pass_statistic_k(specs, 4)
    assert resolved is not None
    assert [type(s).__name__ for s in resolved] == [
        "PassStatisticSpec",
        "PassStatisticSpec",
        "SimpleNumericStatisticSpec",
    ]
    assert isinstance(resolved[0], PassStatisticSpec) and resolved[0].k == 4
    assert resolved[0].id == "pass_at_4"
    # The original declaration is untouched.
    assert isinstance(specs[0], PassStatisticSpec) and specs[0].k is None


def test_evaluation_run_resolves_k_to_num_generations() -> None:
    def task(ctx: object) -> str:
        return "x"

    run = EvaluationRun(
        task=task,
        evaluators=[
            Evaluator(
                name="acc",
                scorer=lambda i, o: 1,
                statistics=[Statistic.pass_at(threshold=0.5), Statistic.pass_k(2, threshold=0.5)],
            )
        ],
        dataset=[{"q": "1+1"}],
        num_generations=4,
    )
    specs = run.evaluators[0].statistics
    assert specs is not None
    assert [(s.kind, getattr(s, "k", None), s.id) for s in specs] == [
        ("pass_at", 4, "pass_at_4"),
        ("pass_k", 2, "pass_k_2"),
    ]


# --- Estimator --------------------------------------------------------------


def test_pass_estimator_two_records() -> None:
    # r1: n=4, c=2 -> pass_at = 1 - C(2,2)/C(4,2) = 5/6, pass_k = C(2,2)/C(4,2) = 1/6
    # r2: n=4, c=3 -> pass_at = 1 - C(1,2)/C(4,2) = 1,   pass_k = C(3,2)/C(4,2) = 1/2
    result = compute_statistics(
        [1.0, 0.0, 1.0, 0.0, 1.0, 1.0, 1.0, 0.0],
        [Statistic.pass_at(2, threshold=0.5), Statistic.pass_k(2, threshold=0.5), Statistic.avg()],
        record_keys=["r1"] * 4 + ["r2"] * 4,
    )
    assert isinstance(result, NumericStatistics)
    assert _values(result) == {
        "pass_at_2": (pytest.approx(11 / 12), 2),
        "pass_k_2": (pytest.approx(1 / 3), 2),
        "avg": (0.625, None),
    }
    assert result.sample_count == 8


def test_pass_n_equals_k_reduces_to_any_all_passed() -> None:
    any_passed = compute_statistics(
        [1.0, 1.0, 0.0],
        [Statistic.pass_at(3, threshold=0.5), Statistic.pass_k(3, threshold=0.5)],
        record_keys=["r1"] * 3,
    )
    assert _values(any_passed) == {"pass_at_3": (1.0, 1), "pass_k_3": (0.0, 1)}
    all_passed = compute_statistics(
        [1.0, 1.0, 1.0],
        [Statistic.pass_at(3, threshold=0.5), Statistic.pass_k(3, threshold=0.5)],
        record_keys=["r1"] * 3,
    )
    assert _values(all_passed) == {"pass_at_3": (1.0, 1), "pass_k_3": (1.0, 1)}


def test_pass_c_zero_and_c_n() -> None:
    c_zero = compute_statistics(
        [0.0, 0.2, 0.4, 0.49],
        [Statistic.pass_at(2, threshold=0.5), Statistic.pass_k(2, threshold=0.5)],
        record_keys=["r1"] * 4,
    )
    assert _values(c_zero) == {"pass_at_2": (0.0, 1), "pass_k_2": (0.0, 1)}
    c_n = compute_statistics(
        [1.0, 0.9, 0.8],
        [Statistic.pass_at(2, threshold=0.5), Statistic.pass_k(2, threshold=0.5)],
        record_keys=["r1"] * 3,
    )
    assert _values(c_n) == {"pass_at_2": (1.0, 1), "pass_k_2": (1.0, 1)}


def test_pass_excludes_records_with_fewer_than_k_scores() -> None:
    # r2 has a single successful score (e.g. its other generation errored): excluded when k=2.
    result = compute_statistics(
        [1.0, 0.0, 1.0, 0.0, 1.0],
        [Statistic.pass_at(2, threshold=0.5), Statistic.pass_k(2, threshold=0.5)],
        record_keys=["r1"] * 4 + ["r2"],
    )
    # Only r1 counts: pass_at = 5/6, pass_k = 1/6.
    assert _values(result) == {"pass_at_2": (pytest.approx(5 / 6), 1), "pass_k_2": (pytest.approx(1 / 6), 1)}
    assert isinstance(result, NumericStatistics)
    assert result.sample_count == 5


def test_pass_no_included_records_is_null() -> None:
    result = compute_statistics(
        [1.0, 0.0],
        [Statistic.pass_at(2, threshold=0.5)],
        record_keys=["r1", "r2"],
    )
    assert _values(result) == {"pass_at_2": (None, 0)}


def test_pass_without_record_keys_treats_each_score_as_its_own_record() -> None:
    result = compute_statistics(
        [1.0, 0.0, 1.0], [Statistic.pass_at(1, threshold=0.5), Statistic.pass_k(1, threshold=0.5)]
    )
    assert _values(result) == {"pass_at_1": (pytest.approx(2 / 3), 3), "pass_k_1": (pytest.approx(2 / 3), 3)}
    # With k > 1 and no record keys, every record has n=1 < k: nothing is included.
    result = compute_statistics([1.0, 1.0], [Statistic.pass_at(2, threshold=0.5)])
    assert _values(result) == {"pass_at_2": (None, 0)}


def test_pass_threshold_is_inclusive() -> None:
    result = compute_statistics(
        [0.5, 0.4999, 1.0, 0.5],
        [Statistic.pass_k(2, threshold=0.5)],
        record_keys=["r1"] * 4,
    )
    # c=3 (0.5 counts), n=4: pass_k = C(3,2)/C(4,2) = 1/2.
    assert _values(result) == {"pass_k_2": (0.5, 1)}


def test_pass_empty_sample() -> None:
    result = compute_statistics([], [Statistic.pass_at(2, threshold=0.5)])
    assert isinstance(result, NumericStatistics)
    assert _values(result) == {"pass_at_2": (None, 0)}
    assert result.sample_count == 0


def test_pass_non_numeric_scores_are_unsupported() -> None:
    result = compute_statistics(["a", "b"], [Statistic.pass_at(2, threshold=0.5)], record_keys=["r1", "r1"])
    assert isinstance(result, UnsupportedStatistics)
    assert result.count == 2


def test_pass_k_none_raises_clear_error_at_compute_time() -> None:
    with pytest.raises(ValueError, match="k=None"):
        compute_statistics([1.0, 1.0], [Statistic.pass_at(threshold=0.5)], record_keys=["r1", "r1"])


# --- Execution path (record grouping end to end) ----------------------------


def test_run_statistics_group_scores_by_record() -> None:
    def task(ctx: object) -> str:
        return "x"

    run = EvaluationRun(
        task=task,
        evaluators=[
            Evaluator(
                name="acc",
                scorer=lambda i, o: 1,
                statistics=[Statistic.pass_at(threshold=0.5), Statistic.pass_k(threshold=0.5)],
            )
        ],
        dataset=[{"q": "a"}, {"q": "b"}],
        num_generations=2,
    )
    run.output_records = [
        EvaluationRunRecord(
            input_record={"q": "a"},
            generations=[
                Generation(output="x", scores={"acc": [_Score(value=1.0), _Score(value=0.0)]}),
                Generation(output="y", scores={"acc": [_Score(value=1.0), _Score(value=1.0)]}),
            ],
        ),
        EvaluationRunRecord(
            input_record={"q": "b"},
            generations=[
                Generation(output="x", scores={"acc": [_Score(value=0.0), _Score(value=0.0)]}),
                Generation(
                    status="error", error="boom", scores={"acc": [_Score(value=None, status="error", error="boom")]}
                ),
            ],
        ),
    ]
    refresh_run_statistics(run)
    stats = run.statistics["acc"]
    assert isinstance(stats, NumericStatistics)
    # Record a: 2 generations scored twice, means 0.5 and 1.0 -> n=2, c=2 -> pass_at = 1, pass_k = 1.
    # Record b: the second generation errored, so only 1 generation (2 scores) < k=2: excluded.
    assert _values(stats) == {"pass_at_2": (1.0, 1), "pass_k_2": (1.0, 1)}


def test_record_statistics_carry_per_record_pass_values() -> None:
    # Record-level statistics expose the per-record estimator (0/1 when n == k, in [0,1] when n > k,
    # null when n < k) so AI Studio can filter records by pass@k / pass^k.
    def task(ctx: object) -> str:
        return "x"

    run = EvaluationRun(
        task=task,
        evaluators=[
            Evaluator(
                name="acc",
                scorer=lambda i, o: 1,
                statistics=[Statistic.pass_at(threshold=0.5), Statistic.pass_k(threshold=0.5)],
            )
        ],
        dataset=[{"q": "a"}],
        num_generations=2,
    )
    evaluator = run.evaluators[0]
    record = EvaluationRunRecord(
        input_record={"q": "a"},
        generations=[
            Generation(output="x", scores={"acc": [_Score(value=1.0)]}),
            Generation(output="y", scores={"acc": [_Score(value=0.0)]}),
        ],
    )
    _update_record_statistics(record, evaluator)
    stats = record.statistics["acc"]
    # n=2 == k, c=1: pass_at_2 = 1 ("any passed"), pass_k_2 = 0 ("all passed").
    assert _values(stats) == {"pass_at_2": (1.0, 1), "pass_k_2": (0.0, 1)}

    # A record with fewer than k successful scores gets no value.
    short_record = EvaluationRunRecord(
        input_record={"q": "b"},
        generations=[Generation(output="x", scores={"acc": [_Score(value=1.0)]})],
    )
    _update_record_statistics(short_record, evaluator)
    assert _values(short_record.statistics["acc"]) == {"pass_at_2": (None, 0), "pass_k_2": (None, 0)}


def test_pass_counts_generations_not_scores() -> None:
    # One record, 3 generations scored twice: means 0.5 (pass), 0.1 (fail), 1.0 (pass) -> n=3, c=2.
    result = compute_statistics(
        [1.0, 0.0, 0.0, 0.2, 1.0, 1.0],
        [Statistic.pass_at(2, threshold=0.5), Statistic.pass_k(2, threshold=0.5)],
        record_keys=["r1"] * 6,
        generation_keys=["g1", "g1", "g2", "g2", "g3", "g3"],
    )
    assert _values(result) == {"pass_at_2": (1.0, 1), "pass_k_2": (pytest.approx(1 / 3), 1)}


def test_pass_errored_generation_drops_record_with_several_scores_per_generation() -> None:
    # k = num_generations = 3 but one generation errored: only 2 generations (4 scores) -> excluded.
    result = compute_statistics(
        [1.0, 1.0, 1.0, 1.0],
        [Statistic.pass_at(3, threshold=0.5)],
        record_keys=["r1"] * 4,
        generation_keys=["g1", "g1", "g2", "g2"],
    )
    assert _values(result) == {"pass_at_3": (None, 0)}
