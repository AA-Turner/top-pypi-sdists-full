from typing import Any
from ._profile import Profile

__all__ = ["open_source"]

def open_source(
    profile_cls: type[Profile],
    source: Any,
    white_point: Any,
    degrees: int,
    temperature: float | None,
) -> tuple[Any, bytes | None]: ...
