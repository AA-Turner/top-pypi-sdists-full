"""Synthetic paired observations only. No model is run."""

import json
from typing import Any

import pytest

from lazaret_ml.bench.behaviour import evaluate


def pair(case: str, before: bool | None, after: bool | None, **labels: str) -> dict[str, Any]:
    return {
        "id": case,
        "split": "test",
        "family": "arithmetic",
        "condition": "reformatted",
        "control_correct": before,
        "variant_correct": after,
        **labels,
    }


def test_paired_accuracy_uses_the_same_complete_pairs() -> None:
    rows = [
        pair("1", True, False),
        pair("2", True, True),
        pair("3", True, True),
        pair("4", False, False),
        pair("5", False, True),
        pair("6", True, None),
        pair("7", None, False),
    ]
    del rows[-1]["control_correct"]
    report = evaluate(rows)
    stats = report["splits"]["test"]["overall"]
    assert (stats["total"], stats["scored"], stats["error"]) == (7, 5, 2)
    assert stats["regressed"] == stats["improved"] == 1
    assert stats["control_accuracy"]["rate"] == stats["variant_accuracy"]["rate"] == 3 / 5
    assert stats["regression_rate"] == pytest.approx(
        {"numerator": 1, "denominator": 3, "rate": 1 / 3, "lower": 0.061492, "upper": 0.79234},
        abs=1e-6,
    )
    assert report["differences"] == {}
    assert json.loads(json.dumps(report, allow_nan=False)) == evaluate(rows[::-1])


def test_worst_condition_uses_only_originally_correct_answers_and_reports_ties() -> None:
    rows = [
        pair("1", True, True),
        pair("2", True, False, condition="spacing"),
        pair("3", True, False, condition="casing", family="spelling"),
        pair("4", False, True, condition="punctuation"),
        pair("5", None, None, condition="missing"),
    ]
    stats = evaluate(rows)["splits"]["test"]
    assert stats["families"]["spelling"]["total"] == 1
    assert stats["conditions"]["missing"]["control_accuracy"]["rate"] is None
    assert stats["conditions"]["punctuation"]["regression_rate"]["rate"] is None
    assert stats["worst_condition"] == {"rate": 1, "conditions": ["casing", "spacing"]}
    assert evaluate(rows[-2:])["splits"]["test"]["worst_condition"] is None


def test_comparable_cells_only_and_deltas_are_relative_to_development() -> None:
    rows = [
        pair("1", True, True, split="development"),
        pair("2", True, False),
        pair("3", True, True),
        pair("4", False, True, split="challenge"),
        pair("5", True, False, family="spelling"),
        pair("6", True, False, condition="casing"),
        pair("7", None, True, split="development", condition="casing"),
    ]
    deltas = evaluate(rows)["differences"]
    assert deltas["test"] == [
        {
            "family": "arithmetic",
            "condition": "reformatted",
            "control_accuracy": 0,
            "variant_accuracy": -0.5,
            "regression_rate": 0.5,
        }
    ]
    assert deltas["challenge"][0]["control_accuracy"] == -1
    assert deltas["challenge"][0]["regression_rate"] is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", " "),
        ("family", None),
        ("condition", 0),
        ("split", "train"),
        ("control_correct", 1),
        ("variant_correct", "false"),
    ],
)
def test_invalid_observation(field: str, value: Any) -> None:
    with pytest.raises(ValueError, match=field):
        evaluate([{**pair("1", None, None), field: value}])


def test_ids_are_unique_across_splits() -> None:
    with pytest.raises(ValueError, match="duplicate"):
        evaluate([pair("1", True, True), pair("1", True, True, split="development")])
    assert evaluate([]) == {"splits": {}, "differences": {}}
