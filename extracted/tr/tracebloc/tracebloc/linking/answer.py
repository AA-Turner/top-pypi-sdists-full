"""Reading the backend's link answer."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


def compared_keys(content: Mapping[str, Any], keys: Iterable[str] | None) -> list[str]:
    """The match-point ``keys`` the link compared: those its ``match_points``
    carry, since a backend leaves out the ones the model's framework does not
    pin. All of ``keys`` when the answer carries no ``match_points`` object."""
    match_points: object = content.get("match_points")
    if not isinstance(match_points, dict):
        return list(keys or ())
    return [key for key in keys or () if key in match_points]
