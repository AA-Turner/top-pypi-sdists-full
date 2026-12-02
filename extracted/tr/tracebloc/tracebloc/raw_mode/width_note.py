"""The note a refused tabular link adds when its ``num_feature_points`` is
not a width the dataset links."""

from collections.abc import Mapping
from typing import Any

from tracebloc.utils.constants import TABULAR_CLASSIFICATION, TABULAR_REGRESSION

#: The match-point answer's key for the dataset's width under one-hot
#: encoding: absent from a backend that links the raw count only, ``None``
#: when the dataset's schema declares no categories.
ONE_HOT_EXPECTED = "one_hot_expected"

_START_REFUSAL = (
    "a PyTorch model that does not take the width the run feeds is refused "
    "when the run starts, and the refusal names the width.\n\n"
)


def _note(expected: object, result: Mapping[str, Any]) -> str:
    if ONE_HOT_EXPECTED not in result:
        return (
            f"num_feature_points must be the dataset's raw column count, "
            f"{expected}, even for a run that will use one-hot encoding. "
            "One-hot encoding feeds the model one column per category "
            "value, so that run's input is wider: a PyTorch model that "
            "does not take it is refused when the run starts, and the "
            "refusal names the width.\n\n"
        )
    one_hot = result[ONE_HOT_EXPECTED]
    if one_hot is None:
        return (
            f"num_feature_points must be the dataset's raw column count, "
            f"{expected}. Its schema does not declare the categories of its "
            "categorical columns, so the link cannot accept a one-hot width, "
            "and a run that uses one-hot encoding feeds a wider input: "
            + _START_REFUSAL
        )
    if one_hot == expected:
        return (
            f"num_feature_points must be the dataset's column count, "
            f"{expected}; one-hot encoding does not widen this dataset.\n\n"
        )
    return (
        f"num_feature_points must be the dataset's raw column count, "
        f"{expected}, or its width under one-hot encoding, {one_hot}. Declare "
        "the one that matches the encoding the run will use: " + _START_REFUSAL
    )


def raw_width_note(
    content: Mapping[str, Any], category: str | None, features: Mapping[str, object] | None
) -> str:
    """Which ``num_feature_points`` a tabular dataset links, when the model
    declared another, or ``""`` when it matched."""
    if category not in (TABULAR_CLASSIFICATION, TABULAR_REGRESSION) or not features:
        return ""
    match_points: Mapping[str, Any] = content.get("match_points") or {}
    for key, declared in features.items():
        result: Mapping[str, Any] = match_points.get(key) or {}
        expected = result.get("expected")
        if (
            expected is not None
            and expected != declared
            and result.get(ONE_HOT_EXPECTED) != declared
        ):
            return _note(expected, result)
    return ""
