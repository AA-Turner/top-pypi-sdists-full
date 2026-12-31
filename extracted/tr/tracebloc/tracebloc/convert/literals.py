"""Values written into generated code as Python source."""

from __future__ import annotations

import math
from typing import Any, cast


class _NotFinite(float):
    """A float whose ``repr`` is code: a bare ``inf`` or ``nan`` names nothing."""

    def __repr__(self) -> str:
        return f"float({float.__repr__(self)!r})"


def as_source(value: Any) -> Any:
    """``value`` with every infinity and NaN in it, in a list, tuple or dict too,
    replaced by an equal float whose ``repr`` Python can run."""
    if isinstance(value, float):
        return value if math.isfinite(value) else _NotFinite(value)
    if type(value) is dict:
        items = cast("dict[Any, Any]", value).items()
        return {as_source(key): as_source(item) for key, item in items}
    if type(value) is list:
        return [as_source(item) for item in cast("list[Any]", value)]
    if type(value) is tuple:
        return tuple(as_source(item) for item in cast("tuple[Any, ...]", value))
    return value
