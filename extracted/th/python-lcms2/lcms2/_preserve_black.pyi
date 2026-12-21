import numpy as np
from collections.abc import Callable, Sequence
from typing import Any
from ._profile import Profile

__all__ = ["black_ink", "put_black"]

def black_ink(
    profiles: Sequence[Profile],
    intent: Any,
    mode: bool | str,
    transform: Callable[..., Any],
) -> tuple[str, int, np.ndarray, np.ndarray]: ...
def put_black(
    data: np.ndarray,
    out: np.ndarray,
    mode: str,
    n: int,
    levels: np.ndarray,
    black: np.ndarray,
) -> None: ...
