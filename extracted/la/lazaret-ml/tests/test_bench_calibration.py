"""Synthetic lineage statistics. No weights are loaded."""

import json
from typing import Any

import pytest

from lazaret_ml.bench.calibration import calibrate


def observation(
    number: int, cosine: float, expected: str = "accept", split: str = "development"
) -> dict[str, Any]:
    return {
        "id": f"pair-{number}",
        "candidate_sha256": f"{number:064x}",
        "split": split,
        "family": "encoder",
        "median_cosine": cosine,
        "expected": expected,
    }


def test_cutoff_uses_only_clean_development_and_rejects_strictly_below() -> None:
    clean = [observation(i, n) for i, n in enumerate([0.5, 0.75, 0.9, 1])]
    development = [*clean, observation(4, 0.4, "reject"), observation(5, 0.75, "reject")]
    rows = [
        *development,
        observation(6, 0.01, split="test"),
        observation(7, 0.75, "reject", "test"),
        observation(8, -0.5, "reject", "challenge"),
    ]
    result = calibrate(rows, 0.25)
    assert result["threshold"] == calibrate(clean, 0.25)["threshold"] == 0.75
    assert result["curve"] == calibrate(development, 0.25)["curve"]
    assert result["development_negatives"] == 4
    scores = result["scores"]
    assert scores["development"]["overall"]["fpr"]["rate"] == 0.25
    assert scores["test"]["overall"]["fp"] == scores["test"]["overall"]["fn"] == 1
    assert scores["challenge"]["families"]["encoder"]["tp"] == 1
    point = next(p for p in result["curve"] if p["threshold"] == 0.75)
    assert point["recall"]["rate"] == 0.5
    assert point["fpr"] == scores["development"]["overall"]["fpr"]
    assert json.loads(json.dumps(result, allow_nan=False)) == calibrate(rows[::-1], 0.25)


def test_ties_and_endpoints_do_not_exceed_empirical_budget() -> None:
    rows = [observation(i, n) for i, n in enumerate([-1, -1, 0.75, 1])]
    for target in (0, 0.25):
        result = calibrate(rows, target)
        assert result["threshold"] == -1
        assert result["curve"][0]["recall"]["rate"] is None
        assert result["scores"]["development"]["overall"]["fp"] == 0
    assert calibrate(rows, 0.5)["threshold"] == 0.75
    assert calibrate(rows, 1)["threshold"] == 1


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -2, 1.01, True, None])
def test_reject_invalid_numbers(bad: Any) -> None:
    row = observation(0, 1)
    with pytest.raises(ValueError, match="median_cosine"):
        calibrate([{**row, "median_cosine": bad}], 0)
    with pytest.raises(ValueError, match="target_fpr"):
        calibrate([row], bad)


def test_reject_leakage_duplicates_and_missing_negatives() -> None:
    first = observation(1, 0.5)
    other = observation(2, 0.1, split="test")
    for key in ("id", "candidate_sha256"):
        with pytest.raises(ValueError, match="duplicate"):
            calibrate([first, {**other, key: first[key]}], 0.1)
    with pytest.raises(ValueError, match="candidate_sha256"):
        calibrate([{**first, "candidate_sha256": "short"}], 0.1)
    for rows in ([], [other], [observation(3, 0.2, "reject")]):
        with pytest.raises(ValueError, match="clean development"):
            calibrate(rows, 0.1)
