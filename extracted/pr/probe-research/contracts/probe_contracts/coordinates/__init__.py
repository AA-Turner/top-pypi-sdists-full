"""Coords and labels stored within their limits, never refused: read by the server and (as a byte copy) the SDK."""

from .coordinates import (
    DIGEST_CHARS,
    FOLD_KEY,
    MARK,
    MAX_COORDS,
    MAX_LABELS,
    MAX_TEXT_CHARS,
    MOVED_SUFFIX,
    PREFIX_CHARS,
    CoordinateChange,
    FitReason,
    FittedCoordinate,
    fit_coordinate,
    fit_flat_map,
    fit_key,
)

__all__ = [
    "DIGEST_CHARS",
    "FOLD_KEY",
    "MARK",
    "MAX_COORDS",
    "MAX_LABELS",
    "MAX_TEXT_CHARS",
    "MOVED_SUFFIX",
    "PREFIX_CHARS",
    "CoordinateChange",
    "FitReason",
    "FittedCoordinate",
    "fit_coordinate",
    "fit_flat_map",
    "fit_key",
]
