"""Partition values: canonical strings inside the factory, and their conversion to what the registry
and the SDK use.

Inside the factory a value is a canonical string (``2026-08-01``, ``us``); ``to_sdk_partitions`` turns
those into the ``date`` / ``datetime`` / ``TimePartition`` / ``str`` values the SDK publishes and
queries with, and ``from_sdk_partitions`` reads them back. Ranges are expanded client side at the
dimension's granularity.
"""

from __future__ import annotations

import itertools
import re
from datetime import date, datetime
from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Mapping, Optional, Sequence, Union, cast

from flyte.artifacts import TimePartition

from flyteplugins.union.factory._granularity import (
    _GRANULARITIES,
    Daily,
    DimensionType,
    Hourly,
    TimeRange,
    _Granularity,
)

if TYPE_CHECKING:
    from flyte.remote import PartitionSchema

    from flyteplugins.union.factory._internal.handle import ArtifactHandle

FACTORY_ATTR = "flyte.io/factory"


MATERIALIZATION_ATTR = "flyte.io/materialization"


CONSUMED_ATTR_PREFIX = "flyte.io/consumed/"


def dimension_type_name(t: DimensionType) -> str:
    if isinstance(t, _Granularity):
        return t.name
    if t is str:
        return "str"
    if t is int:
        return "int"
    raise TypeError(
        f"Unsupported partition dimension type {t!r}; use str, int, factory.Daily, factory.Hourly, "
        "factory.Weekly, or factory.Monthly"
    )


_BY_NAME: Dict[str, DimensionType] = {"str": str, "int": int, **{g.name: g for g in _GRANULARITIES}}


def dimension_type_from_name(name: str) -> DimensionType:
    return _BY_NAME[name]


def granularity_from_registry(name: str) -> _Granularity:
    """The dimension type for a registry granularity name (``hour``, ``day``, ``week``, ``month``)."""
    for g in _GRANULARITIES:
        if g.registry == name:
            return g
    raise ValueError(f"Unknown registry granularity {name!r}")


def dimensions_from_schema(schema: "PartitionSchema") -> Dict[str, DimensionType]:
    """The factory's view of a registry schema: the time key first, then the string keys."""
    out: Dict[str, DimensionType] = {}
    if schema.time_key:
        out[schema.time_key] = granularity_from_registry(schema.granularity or "day")
    for k in schema.keys:
        out[k] = str
    return out


def schema_difference(declared: Mapping[str, DimensionType], schema: "PartitionSchema") -> Optional[str]:
    """Why ``declared`` does not match a registry schema, or None when it does.

    Names must agree as a set, the time key must be the same dimension, and its granularity
    must match. Order and ``str`` versus ``int`` do not matter: the registry stores strings.
    """
    registry = dimensions_from_schema(schema)
    if set(declared) != set(registry):
        return f"declared {describe_dimensions(declared)} but the registry has {describe_dimensions(registry)}"
    for d, t in declared.items():
        r = registry[d]
        if isinstance(t, _Granularity) != isinstance(r, _Granularity):
            return f"{d!r} is {dimension_type_name(t)} here but {dimension_type_name(r)} in the registry"
        if isinstance(t, _Granularity) and isinstance(r, _Granularity) and t.registry != r.registry:
            return f"{d!r} is {t.name} here but {r.name} in the registry"
    return None


def describe_dimensions(dims: Mapping[str, DimensionType]) -> str:
    return "{" + ", ".join(f"{d}: {dimension_type_name(t)}" for d, t in dims.items()) + "}" if dims else "no partitions"


def to_sdk_partitions(handle: "ArtifactHandle", values: Mapping[str, str]) -> Dict[str, Any]:
    """The SDK partition values for canonical strings: ``date`` for Daily, ``datetime`` for Hourly,
    ``TimePartition`` for Weekly and Monthly, ``str`` otherwise. Only dimensions present in
    ``values`` are included, so a partial selection scopes a query."""
    out: Dict[str, Any] = {}
    for d, t in handle.partitions.items():
        if d not in values:
            continue
        out[d] = to_sdk_value(t, values[d])
    return out


def to_sdk_value(t: DimensionType, value: Any) -> Any:
    """One canonical value as the SDK publishes it."""
    if isinstance(t, _Granularity):
        dt = t.parse(format_value(t, value))
        if t is Daily:
            return dt.date()
        if t is Hourly:
            return dt
        return TimePartition(dt.date(), cast("Any", t.registry))
    return format_value(t, value)


def from_sdk_partitions(handle: "ArtifactHandle", partitions: Mapping[str, Any]) -> Dict[str, str]:
    """Canonical strings for the partitions the SDK read off a version, for the handle's dimensions.

    Dimensions the version does not carry are left out, so a caller can tell a partial match.
    """
    out: Dict[str, str] = {}
    for d, t in handle.partitions.items():
        if d in partitions:
            out[d] = format_value(t, partitions[d])
    return out


def format_value(t: DimensionType, value: Any) -> str:
    """Canonical string form of a partition value for keys, action names, and the registry."""
    if isinstance(t, _Granularity):
        if isinstance(value, TimePartition):
            value = value.value
        if isinstance(value, str):
            return t.format(t.parse(value))
        if isinstance(value, (date, datetime)):
            return t.format(value)
        raise TypeError(f"Time partition value must be a date, datetime, or string, got {type(value).__name__}")
    if t is int:
        return str(int(value))
    return str(value)


def parse_value(t: DimensionType, text: str) -> Any:
    """Python value for a canonical string, used when binding a partition to a task parameter."""
    if isinstance(t, _Granularity):
        return t.parse(text)
    if t is int:
        return int(text)
    return text


def expand_selector(t: DimensionType, selector: Union[str, Sequence[Any], Any]) -> List[str]:
    """Expand one dimension's selector into canonical values.

    Accepts a single value, a list, a comma list ``"a,b"``, or a range ``"a..b"`` (time and
    int dimensions). Ranges are inclusive and expand at the dimension's granularity.
    """
    if isinstance(selector, (list, tuple)):
        return [format_value(t, v) for v in selector]
    if isinstance(selector, str):
        if ".." in selector:
            lo, hi = selector.split("..", 1)
            return _expand_range(t, lo.strip(), hi.strip())
        if "," in selector:
            return [format_value(t, s.strip()) for s in selector.split(",") if s.strip()]
    return [format_value(t, selector)]


def _expand_range(t: DimensionType, lo: str, hi: str) -> List[str]:
    if isinstance(t, _Granularity):
        start, end = t.parse(lo), t.parse(hi)
        if end < start:
            raise ValueError(f"Range end {hi} is before start {lo}")
        out: List[str] = []
        cur = start
        while cur <= end:
            out.append(t.format(cur))
            cur = t.advance(cur)
        return out
    if t is int:
        a, b = int(lo), int(hi)
        if b < a:
            raise ValueError(f"Range end {b} is before start {a}")
        return [str(i) for i in range(a, b + 1)]
    raise ValueError(f"Ranges are only supported for time and int dimensions, not {dimension_type_name(t)}")


def product(selectors: Mapping[str, List[str]]) -> List[Dict[str, str]]:
    """Cartesian product of per-dimension value lists, in declaration order."""
    dims = list(selectors)
    return [dict(zip(dims, combo)) for combo in itertools.product(*(selectors[d] for d in dims))]


def partition_key(values: Mapping[str, str], dims: Iterable[str]) -> str:
    """Stable, human-readable key such as ``2026-08-01, us``; dims in declaration order."""
    return ", ".join(values[d] for d in dims)


def window_values(t: DimensionType, end: str, rng: TimeRange) -> List[str]:
    """The trailing window of partition values ending at ``end`` (inclusive).

    The window is the ``rng`` of time ending where the partition holding ``end`` ends, and the
    result is every partition that overlaps it. So a Daily ``days=3`` ending on the 3rd is the
    1st, 2nd and 3rd, and a Weekly window shorter than a week is still the week holding ``end``.
    """
    if not isinstance(t, _Granularity):
        raise ValueError("window() requires a time dimension")
    if t.step is None:
        raise ValueError(f"window() is not supported on {t.name} dimensions; use Daily, Hourly, or Weekly")
    end_dt = t.parse(end)
    window_end = t.advance(end_dt)
    # The partition holding the window's start overlaps it; never start after the end partition.
    start_dt = min(t.floor(window_end - rng.delta), end_dt)
    out: List[str] = []
    cur = start_dt
    while cur <= end_dt:
        out.append(t.format(cur))
        cur = t.advance(cur)
    return out


def k8s_label(value: str, max_len: int = 63) -> str:
    """Make a string safe as a Kubernetes label value: run labels land on pods."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", str(value)).strip("-._")
    cleaned = cleaned[:max_len].strip("-._")
    return cleaned or "none"
