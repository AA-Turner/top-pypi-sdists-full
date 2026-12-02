"""Renamed SDK methods kept one release: `make_renamed` builds an old name that warns and calls the new one."""

from __future__ import annotations

import functools
import warnings
from collections.abc import Callable
from typing import Any


def make_renamed(method: Callable[..., Any], old_name: str) -> Callable[..., Any]:
    """`old_name` as a deprecated alias of ``method``, with its signature; it warns on every call."""

    @functools.wraps(method)
    def call_renamed(self: Any, *args: Any, **kwargs: Any) -> Any:
        warnings.warn(
            f"`{old_name}` is renamed `{method.__name__}` (the Episodes page's words); the old name goes next release",
            DeprecationWarning,
            stacklevel=2,
        )
        return method(self, *args, **kwargs)

    call_renamed.__name__ = call_renamed.__qualname__ = old_name
    call_renamed.__doc__ = f"Deprecated: renamed `{method.__name__}`."
    return call_renamed
