import json
from typing import Any

import pytest

from lazaret_ml.bench.metrics import summarise


def case(number: int, expected: str, observed: str) -> dict[str, Any]:
    return {
        "id": str(number),
        "split": "test",
        "family": "headers",
        "expected": expected,
        "observed": observed,
    }


def test_decisions_and_wilson_intervals() -> None:
    rows = [case(i, "reject", "reject") for i in range(3)]
    rows += [case(3, "reject", "accept"), case(4, "accept", "accept")]
    rows += [case(5, "accept", "reject"), case(6, "accept", "reject")]
    for i, state in enumerate(["error", "unsupported", "not-run"], start=7):
        rows.append(case(i, "reject", state))
    stats = summarise(iter(rows))["test"]["overall"]
    assert (stats["total"], stats["scored"]) == (10, 7)
    assert [stats[key] for key in ("tp", "tn", "fp", "fn")] == [3, 1, 2, 1]
    assert stats["error"] == stats["unsupported"] == stats["not-run"] == 1
    assert stats["precision"]["rate"] == 3 / 5
    assert stats["fpr"]["rate"] == 2 / 3
    assert stats["recall"] == pytest.approx(
        {"numerator": 3, "denominator": 4, "rate": 0.75, "lower": 0.300642, "upper": 0.954413},
        abs=1e-6,
    )


def test_separate_splits_families_and_empty_denominators() -> None:
    rows = [
        case(1, "reject", "reject"),
        {**case(2, "accept", "accept"), "family": "scales"},
        {**case(3, "reject", "accept"), "split": "development"},
        {**case(4, "accept", "error"), "split": "challenge"},
    ]
    results = summarise(rows)
    assert json.loads(json.dumps(results, allow_nan=False)) == summarise(reversed(rows))
    assert results["test"]["overall"]["total"] == 2
    assert results["test"]["families"]["headers"]["recall"]["upper"] == 1
    assert results["test"]["families"]["scales"]["fpr"]["lower"] == 0
    assert results["development"]["overall"]["recall"]["rate"] == 0
    assert results["challenge"]["overall"]["scored"] == 0
    for key in ("precision", "recall", "fpr"):
        assert results["challenge"]["overall"][key] == {
            "numerator": 0,
            "denominator": 0,
            "rate": None,
            "lower": None,
            "upper": None,
        }
    assert summarise([]) == {}


@pytest.mark.parametrize(
    ("field", "value"),
    [("split", "other"), ("id", ""), ("family", None), ("expected", "error"), ("observed", "?")],
)
def test_invalid_inputs_are_rejected(field: str, value: str | None) -> None:
    with pytest.raises(ValueError, match=field):
        summarise([{**case(1, "reject", "error"), field: value}])


def test_duplicate_id_across_splits() -> None:
    row = case(1, "accept", "accept")
    with pytest.raises(ValueError, match="duplicate"):
        summarise([row, {**row, "split": "development"}])
