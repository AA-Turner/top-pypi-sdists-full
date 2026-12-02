import numpy as np
from numpy.typing import ArrayLike
from .context import Context

def cube_root(t: ArrayLike) -> np.ndarray: ...

def cube(t: ArrayLike) -> np.ndarray: ...

def write_clut(
    ctx: Context,
    tags: dict,
    notes: list,
    a2b_only: bool = False,
) -> None: ...
