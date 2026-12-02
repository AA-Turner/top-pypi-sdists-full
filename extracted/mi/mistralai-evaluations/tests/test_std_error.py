import math

import pytest

from mistralai.evaluations.statistic import PassStatisticSpec, SimpleNumericStatisticSpec, StatisticSpec
from mistralai.evaluations.statistics import NumericStatistics, compute_statistics


def _numeric(values: list[float], record_keys: list[str] | None) -> NumericStatistics:
    result = compute_statistics(values, None, record_keys=record_keys)
    assert isinstance(result, NumericStatistics)
    return result


def test_one_score_per_record_matches_the_classic_standard_error() -> None:
    values = [0.0, 1.0, 1.0, 0.0, 1.0, 0.25]
    n = len(values)
    avg = sum(values) / n
    sample_std = math.sqrt(sum((v - avg) ** 2 for v in values) / (n - 1))
    result = _numeric(values, [str(i) for i in range(n)])
    assert result.std_error == pytest.approx(sample_std / math.sqrt(n))


def test_generations_of_a_record_are_clustered() -> None:
    # Two records of 3 identical generations: SE = sqrt(2/1 × (1.5² + 1.5²)) / 6 = 0.5.
    result = _numeric([1, 1, 1, 0, 0, 0], ["a", "a", "a", "b", "b", "b"])
    assert result.std_error == pytest.approx(0.5)


@pytest.mark.parametrize("record_keys", [None, ["a", "a", "a"]], ids=["no-record-keys", "single-record"])
def test_no_std_error_without_two_records(record_keys: list[str] | None) -> None:
    assert _numeric([1, 0, 1], record_keys).std_error is None


@pytest.mark.parametrize(
    "specs",
    [
        [PassStatisticSpec(kind="pass_at", k=2, threshold=0.5)],
        [SimpleNumericStatisticSpec(kind="avg", weight_key="w")],
    ],
    ids=["pass-at-k", "weighted-avg"],
)
def test_no_std_error_when_the_headline_is_not_the_plain_avg(specs: list[StatisticSpec]) -> None:
    result = compute_statistics(
        [1, 0, 1, 1],
        specs,
        metadata_values=[{"w": 1}] * 4,
        record_keys=["a", "a", "b", "b"],
        generation_keys=["0", "1", "0", "1"],
    )
    assert isinstance(result, NumericStatistics)
    assert result.std_error is None
