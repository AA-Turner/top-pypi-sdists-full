from collections.abc import Callable
from typing import Any, TypeVar

__all__ = ["renamed_keywords", "stacklevel_past_wrappers", "warn_deprecated"]

F = TypeVar("F", bound=Callable[..., Any])

def warn_deprecated(old: str, new: str, stacklevel: int = 3) -> None: ...
def renamed_keywords(owner: str, **renames: str) -> Callable[[F], F]: ...
def stacklevel_past_wrappers(stacklevel: int) -> int: ...
