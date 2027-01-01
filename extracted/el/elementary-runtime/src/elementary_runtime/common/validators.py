from collections.abc import Callable, Hashable, Sequence
from typing import TypeVar

T = TypeVar("T")
H = TypeVar("H", bound=Hashable)


def require_unique(items: Sequence[H]) -> list[H]:
    seen: set[H] = set()
    for item in items:
        if item in seen:
            raise ValueError("values must be unique")
        seen.add(item)
    return list(items)


def require_unique_attr(attr: str) -> Callable[[Sequence[T]], list[T]]:
    def validator(items: Sequence[T]) -> list[T]:
        seen: set[object] = set()
        for item in items:
            value = getattr(item, attr)
            if value in seen:
                raise ValueError(f"duplicate {attr} {value!r}")
            seen.add(value)
        return list(items)

    return validator
