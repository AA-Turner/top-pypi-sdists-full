from collections.abc import Sequence
from typing import Any, TypeAlias

__all__ = ["builtin_names", "create_builtin", "lookup_builtin", "resolve_white_point"]

WhitePoint: TypeAlias = str | float | Sequence[float] | None

def builtin_names() -> list[str]: ...
def lookup_builtin(name: str) -> str | None: ...
def create_builtin(name: str) -> tuple[Any, str | None, bytes | None]: ...
def resolve_white_point(
    white_point: WhitePoint,
    degrees: int = 2,
    temperature: float | None = None,
) -> tuple[float, float, float] | None: ...
