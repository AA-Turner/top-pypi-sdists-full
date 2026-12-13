"""Coords and labels stored within their limits: a byte copy of contracts/probe_contracts/coordinates/coordinates.py."""

from probe.foundation.coordinates.coordinates import (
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
