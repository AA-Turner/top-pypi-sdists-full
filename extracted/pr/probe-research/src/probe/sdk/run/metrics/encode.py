"""One step's metric points, encoded once: the wire points a queued write holds, or the same points as JSON bytes for
a row log. The generated model is built once a group, not once a point. Rules: DESIGN.md, "The encoder"."""

from __future__ import annotations

import json
import math
import uuid
from collections.abc import Iterable
from json.encoder import encode_basestring_ascii
from typing import Any, NamedTuple

from pydantic_core import to_json

from ....models import MetricPointIn
from ...values import unstorable
from ...values.unstorable import StorablePoints

_dump_compact = json.JSONEncoder(separators=(",", ":")).encode
#: Stands for a point's key and its value while the fields around them are dumped. Made up by each process, so no
#: dimension, label or clock can hold it.
_HOLE = uuid.uuid4().hex
#: Rust writes 0.00001 where Python writes 1e-05. (100.00001 holds it too, and is only written twice.)
_RUST_SMALL = "0.0000"
_KNOWN_NUMBERS = [0.0, -0.0, 1.0, -2.5, 0.1 + 0.2, 0.0001, 123456789.125, 9007199254740993.0, 9999999999999998.0]
#: Asked of the pydantic installed here, once: any release may change how it writes a number.
_IS_RUST_SAME = to_json(_KNOWN_NUMBERS).decode()[1:-1].split(",") == [float.__repr__(value) for value in _KNOWN_NUMBERS]
#: How a NUL looks in dumped JSON (a backslash in front of `u0000` looks the same).
_ESCAPED_NUL = "\\u0000"

#: The most characters JSON takes for one float (`-2.2250738585072014e-308`), and for one character of a key (a
#: character past U+FFFF is two `\uXXXX`).
_MAX_NUMBER_CHARS = 24
_MAX_ESCAPE_CHARS = 12

#: Types are told apart by id, in one C loop: a caller's metaclass may refuse to be hashed or compared.
_NUMBER_TYPE_IDS = frozenset({id(float), id(int), id(bool)})
_FLOAT_TYPE_ID = frozenset({id(float)})
_TEXT_TYPE_IDS = frozenset({id(str)})


class PointGroup(NamedTuple):
    """Points of one step that differ only in key and value: ``values`` is ``{key: number}``, never empty."""

    values: dict[str, float]
    dimensions: dict[str, Any]
    labels: dict[str, Any]
    timeline_event_id: str | None
    agg: str | None


class EncodedPoints:
    """Checked points of one step, in order. Both forms come from the same shared fields, so they cannot differ."""

    __slots__ = ("_parts", "count")

    def __init__(self, parts: list["_Part"]) -> None:
        self._parts = parts
        self.count = sum([len(part.values) for part in parts])

    def to_points(self) -> StorablePoints:
        """The wire points, as the generated `MetricBatch` dumps them. A group's points share one `dimensions` and
        one `labels` object: read them, never write to them."""
        return StorablePoints(
            [{**first, "key": key, "value": value} for first, _, values in self._parts for key, value in values.items()]
        )

    def to_bytes(self) -> bytes:
        """The points as one line of compact ASCII JSON, comma-separated, with no brackets: what goes between the
        brackets of a queued op's `"points":[]`, byte for byte."""
        return ",".join([_write_part(part) for part in self._parts]).encode("ascii")

    def get_max_json_chars(self) -> int:
        """At least as long as `json.dumps(self.to_points())`, without dumping a point per key."""
        size = 2
        for _, around, values in self._parts:
            # `json.dumps` puts a space after each comma and colon between fields, and `, ` between points.
            shared = sum([len(text) + text.count(",") + text.count(":") for text in around]) + 2
            size += len(values) * (shared + _MAX_NUMBER_CHARS + 2) + _MAX_ESCAPE_CHARS * len("".join(values))
        return size


class _Part(NamedTuple):
    """One `PointGroup`, checked."""

    #: Its first point in wire form: every field but key and value is the group's.
    first: dict[str, Any]
    #: That point as compact JSON, cut around its key and its value: the text before, between and after them.
    around: tuple[str, str, str]
    values: dict[str, float]


def _write_part(part: _Part) -> str:
    before, between, after = part.around
    numbers = write_numbers(list(part.values.values()))
    keys = map(encode_basestring_ascii, part.values)
    return before + f"{after},{before}".join([f"{key}{between}{number}" for key, number in zip(keys, numbers)]) + after


def write_numbers(values: list[float]) -> list[str]:
    """Each of ``values`` as `json.dumps` writes it. Python looks for the shortest digits one float at a time, half of
    a big `log()`'s time; pydantic's Rust finds the same digits at a sixth of that, and differs only in when and how
    it writes an exponent: those are written again by Python."""
    if not (_IS_RUST_SAME and math.isfinite(sum(values))):  # NaN or an infinity (or a sum past the largest float)
        return json.dumps(values)[1:-1].split(", ")
    text = to_json(values).decode()[1:-1]
    numbers = text.split(",")
    if "e" in text or _RUST_SMALL in text:
        return [float.__repr__(value) if "e" in number or _RUST_SMALL in number else number
                for value, number in zip(values, numbers)]
    return numbers


def encode_points(
    groups: Iterable[PointGroup], *, kind: str, step: int | None, wall_clock: Any
) -> EncodedPoints | None:
    """``groups`` checked and ready to write; None when one holds what only the per-point path (`build_point_models`,
    then `Delivery.write`'s walks) refuses in its own words or converts: a key that is not plain storable text, or a
    NUL. Raises what the generated model raises for a field the points share."""
    groups = list(groups)
    if not all([_has_plain_keys(group.values) for group in groups]):
        return None
    parts = []
    for group in groups:
        first = _build_first_model(group, kind=kind, step=step, wall_clock=wall_clock).model_dump(
            mode="json", exclude_none=True
        )
        text = _dump_compact({**first, "key": _HOLE, "value": _HOLE})
        # The dump first: C code, where the walk makes a call per field.
        if _ESCAPED_NUL in text and unstorable.has_nul(first):
            return None
        before, between, after = text.split(f'"{_HOLE}"')
        parts.append(_Part(first, (before, between, after), group.values))
    return EncodedPoints(parts)


def validate_points(group: PointGroup, *, kind: str, wall_clock: Any) -> None:
    """Raise now what `encode_points` or the per-point path would raise for a row held back (`commit=False`)."""
    if _has_plain_keys(group.values):
        _build_first_model(group, kind=kind, step=None, wall_clock=wall_clock)
    else:
        build_point_models([group], kind=kind, step=None, wall_clock=wall_clock)


def build_point_models(
    groups: Iterable[PointGroup], *, kind: str, step: int | None, wall_clock: Any
) -> list[MetricPointIn]:
    """One generated model a point: the slow path, for what `encode_points` answers None to."""
    return [
        _build_model(key, value, group, kind=kind, step=step, wall_clock=wall_clock)
        for group in groups
        for key, value in group.values.items()
    ]


def can_hold_long_key(values: dict[str, float]) -> bool:
    """Whether a key may pass `MAX_METRIC_KEY_BYTES`, told from lengths alone (UTF-8 takes at most 4 bytes a
    character); a key that is not text counts as "may"."""
    if not _has_only_text_keys(values):
        return True
    limit = unstorable.MAX_METRIC_KEY_BYTES // 4
    return len("".join(values)) > limit and max(map(len, values)) > limit


def read_numbers(metrics: Any) -> dict[str, float] | None:
    """A `log()` call's row as floats when it is a plain dict of plain numbers (nothing to flatten, upload or record),
    else None. Another mapping, a `dict` subclass too, may answer `items()` and `dict()` differently."""
    if type(metrics) is not dict:
        return None
    type_ids = set(map(id, map(type, metrics.values())))
    if type_ids == _FLOAT_TYPE_ID:
        return metrics.copy()
    if type_ids <= _NUMBER_TYPE_IDS:
        return {key: float(value) for key, value in metrics.items()}
    return None


def _has_only_text_keys(values: dict[str, float]) -> bool:
    return _TEXT_TYPE_IDS.issuperset(map(id, map(type, values)))


def _has_plain_keys(values: dict[str, float]) -> bool:
    """Every key is exact `str` with no NUL and no lone surrogate. All keys at once, no Python call a key."""
    if not _has_only_text_keys(values):
        return False
    text = "".join(values)
    if unstorable.NUL in text:
        return False
    if text.isascii():
        return True
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _build_first_model(group: PointGroup, *, kind: str, step: int | None, wall_clock: Any) -> MetricPointIn:
    key, value = next(iter(group.values.items()))
    return _build_model(key, value, group, kind=kind, step=step, wall_clock=wall_clock)


def _build_model(
    key: str, value: float, group: PointGroup, *, kind: str, step: int | None, wall_clock: Any
) -> MetricPointIn:
    return MetricPointIn(
        key=key,
        kind=kind,
        value=value,
        step_index=step,
        wall_clock=wall_clock,
        dimensions=group.dimensions,
        labels=group.labels or None,
        timeline_event_id=group.timeline_event_id,
        agg=group.agg,
    )

