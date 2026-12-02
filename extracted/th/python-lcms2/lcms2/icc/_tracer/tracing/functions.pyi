from collections.abc import Iterable
from typing import Any
from .array import Operand, TracedArray

def _stack(
    arrays: Iterable[Operand],
    axis: int = -1,
    **kwargs: Any,
) -> TracedArray: ...

def stack_channels(traced_list: Iterable[Operand]) -> TracedArray: ...

FUNCTIONS: dict
