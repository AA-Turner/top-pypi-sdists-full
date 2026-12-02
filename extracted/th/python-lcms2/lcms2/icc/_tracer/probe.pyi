import numpy as np
from collections.abc import Callable, Sequence
from typing import TypeAlias
from numpy.typing import ArrayLike

_Fn: TypeAlias = Callable[[np.ndarray], np.ndarray]

def probe_curves_then_matrix(
    fn: _Fn,
    n_in: int,
    n_out: int,
    domain: Sequence[tuple[float, float]] | None = None,
    rtol: float = 1e-07,
) -> tuple[list[_Fn], np.ndarray, np.ndarray] | None: ...

def probe_matrix_then_curves(
    fn: _Fn,
    n_in: int,
    n_out: int,
    samples: np.ndarray,
    matrix_hint: ArrayLike | None = None,
    rtol: float = 1e-06,
) -> tuple[np.ndarray, list[_Fn], list[tuple[float, float]]] | None: ...
