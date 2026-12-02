import pytest

from mistralai.evaluations.helpers import get_score
from mistralai.evaluations.models import (
    EvaluationRunRecord,
    Generation,
    RunEvaluatorRecord,
    Score,
    _Score,
)


def _mean_score(scores: list[Score]) -> Score:
    values = [float(s.value) for s in scores if isinstance(s.value, int | float)]
    return Score(value=sum(values) / len(values))


def _make_record(scores: dict[str, list[_Score]]) -> RunEvaluatorRecord:
    generations = [Generation(output="output", scores=scores)]
    return RunEvaluatorRecord(
        input={"question": "test"},
        output=EvaluationRunRecord(input_record={"question": "test"}, generations=generations),
    )


def test_single_score() -> None:
    record = _make_record({"accuracy": [_Score(value=1)]})
    result = get_score(record, "accuracy")
    assert result.value == 1


def test_returns_score_object_with_metadata() -> None:
    record = _make_record({"accuracy": [_Score(value=1, rationale="correct answer")]})
    result = get_score(record, "accuracy")
    assert result.value == 1
    assert result.rationale == "correct answer"


def test_skips_error_scores() -> None:
    record = _make_record({"accuracy": [_Score(value=None, status="error", error="timeout")]})
    with pytest.raises(ValueError, match="No scores found"):
        get_score(record, "accuracy")


def test_skips_error_scores_returns_successful() -> None:
    record = _make_record(
        {
            "accuracy": [
                _Score(value=None, status="error", error="timeout"),
                _Score(value=1),
            ],
        }
    )
    result = get_score(record, "accuracy")
    assert result.value == 1


def test_no_scores_raises() -> None:
    record = _make_record({"accuracy": []})
    with pytest.raises(ValueError, match="No scores found"):
        get_score(record, "accuracy")


def test_missing_evaluator_raises() -> None:
    record = _make_record({})
    with pytest.raises(ValueError, match="No scores found"):
        get_score(record, "nonexistent")


def test_multiple_scores_without_aggregate_raises() -> None:
    record = _make_record({"accuracy": [_Score(value=1), _Score(value=3)]})
    with pytest.raises(ValueError, match="Found 2 scores"):
        get_score(record, "accuracy")


def test_multiple_generations_without_aggregate_raises() -> None:
    gen1 = Generation(output="a", scores={"accuracy": [_Score(value=2)]})
    gen2 = Generation(output="b", scores={"accuracy": [_Score(value=4)]})
    record = RunEvaluatorRecord(
        input={"q": "test"},
        output=EvaluationRunRecord(input_record={"q": "test"}, generations=[gen1, gen2]),
    )
    with pytest.raises(ValueError, match="Found 2 scores"):
        get_score(record, "accuracy")


def test_multiple_scores_with_aggregate() -> None:
    record = _make_record({"accuracy": [_Score(value=1), _Score(value=3)]})
    result = get_score(
        record,
        "accuracy",
        aggregate=_mean_score,
    )
    assert result.value == 2.0


def test_multiple_generations_with_aggregate() -> None:
    gen1 = Generation(output="a", scores={"accuracy": [_Score(value=2)]})
    gen2 = Generation(output="b", scores={"accuracy": [_Score(value=4)]})
    record = RunEvaluatorRecord(
        input={"q": "test"},
        output=EvaluationRunRecord(input_record={"q": "test"}, generations=[gen1, gen2]),
    )
    result = get_score(
        record,
        "accuracy",
        aggregate=_mean_score,
    )
    assert result.value == 3.0
