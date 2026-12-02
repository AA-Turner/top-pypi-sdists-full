from pydantic import JsonValue

from mistralai.evaluations.statistics import (
    CategoricalStatistics,
    NumericStatistics,
    UnsupportedStatistics,
    classify_and_compute,
)


def test_classify_and_compute_with_numeric_values() -> None:
    scores: list[JsonValue] = [1, 2, 3, 4, 5.0]
    result = classify_and_compute(scores)
    assert isinstance(result, NumericStatistics)
    assert result.avg == 3.0
    assert result.min == 1.0
    assert result.max == 5.0
    assert result.count == 5


def test_classify_and_compute_with_strings() -> None:
    scores: list[JsonValue] = ["red", "blue", "red", "red", "green"]
    result = classify_and_compute(scores)
    assert isinstance(result, CategoricalStatistics)
    assert result.frequencies == {"red": 3, "blue": 1, "green": 1}
    assert result.count == 5


def test_classify_and_compute_with_booleans() -> None:
    scores: list[JsonValue] = [True, True, False]
    result = classify_and_compute(scores)
    assert isinstance(result, CategoricalStatistics)
    assert result.frequencies == {"true": 2, "false": 1}
    assert result.count == 3


def test_classify_and_compute_with_dicts() -> None:
    scores: list[JsonValue] = [{"a": 1}, {"b": 1}]
    result = classify_and_compute(scores)
    assert isinstance(result, UnsupportedStatistics)
    assert result.count == 2


def test_classify_and_compute_with_mixed_types() -> None:
    scores: list[JsonValue] = [1, "string", None]
    result = classify_and_compute(scores)
    assert isinstance(result, UnsupportedStatistics)
    assert result.count == 3


def test_classify_and_compute_with_empty_list() -> None:
    result = classify_and_compute([])
    assert isinstance(result, UnsupportedStatistics)
    assert result.count == 0


def test_classify_and_compute_std_is_population_std() -> None:
    scores: list[JsonValue] = [2, 4]
    result = classify_and_compute(scores)
    assert isinstance(result, NumericStatistics)
    assert result.avg == 3.0
    assert result.std == 1.0  # population std of [2, 4] = 1.0
