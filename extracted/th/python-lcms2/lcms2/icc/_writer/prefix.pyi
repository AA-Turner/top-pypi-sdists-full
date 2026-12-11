import numpy as np
from collections.abc import Callable
from typing import TypeAlias
from .._tracer.tracing import Node
from .context import Context

_Prefix: TypeAlias = tuple[np.ndarray, np.ndarray, list, Callable[[np.ndarray], np.ndarray]]

def evaluate(root: Node, x: np.ndarray, subs: dict[int, np.ndarray] | None = None) -> np.ndarray: ...
def shaper_prefix(root: Node | None) -> _Prefix | None: ...
def prefix_b2a(ctx: Context, grid: int) -> bytes | None: ...
