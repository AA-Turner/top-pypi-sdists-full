"""Reading the backend's link answer."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from tracebloc.utils.constants import (
    KEYPOINT_DETECTION,
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TIME_SERIES_CLASSIFICATION,
    TIME_SERIES_FORECASTING,
    TIME_TO_EVENT_PREDICTION,
)

#: The categories whose match point is the model file's ``num_feature_points``.
_FEATURE_POINT_CATEGORIES = (
    TABULAR_CLASSIFICATION,
    TABULAR_REGRESSION,
    TIME_TO_EVENT_PREDICTION,
    KEYPOINT_DETECTION,
    TIME_SERIES_FORECASTING,
    TIME_SERIES_CLASSIFICATION,
)


def match_point_name(category: Any, key: str) -> str:
    """The name a message gives the match point ``key``: the one the user sets
    in the model file, not the backend's, where the two differ."""
    return "num_feature_points" if category in _FEATURE_POINT_CATEGORIES else key


def compared_keys(content: Mapping[str, Any], keys: Iterable[str] | None) -> list[str]:
    """The match-point ``keys`` the link compared: those its ``match_points``
    carry, since a backend leaves out the ones the model's framework does not
    pin. All of ``keys`` when the answer carries no ``match_points`` object."""
    match_points: object = content.get("match_points")
    if not isinstance(match_points, dict):
        return list(keys or ())
    return [key for key in keys or () if key in match_points]
