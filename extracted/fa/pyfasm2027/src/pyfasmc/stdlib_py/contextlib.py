"""Pure-FASM compiled `contextlib` stdlib module."""

from __future__ import annotations


class _NullContext:
    def close(self) -> None:
        return


def nullcontext() -> _NullContext:
    return _NullContext()


def suppress() -> _NullContext:
    return _NullContext()


def closing(resource: int) -> int:
    return resource


def contextmanager(fn_id: int = 0) -> _NullContext:
    """Marker for compiler-recognized `@contextmanager` imports."""
    _f: int = fn_id
    return _NullContext()
