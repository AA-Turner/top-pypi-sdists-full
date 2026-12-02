import numpy as np
from collections.abc import Callable, Iterable, Sequence
from numpy.typing import ArrayLike

def grid_points(ranges: Iterable[tuple[float, float]], grid_size: int) -> np.ndarray: ...

def sample_grid(
    fn: Callable[[np.ndarray], ArrayLike],
    ranges: Sequence[tuple[float, float]],
    grid_size: int,
) -> np.ndarray: ...
