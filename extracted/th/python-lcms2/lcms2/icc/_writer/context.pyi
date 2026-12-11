import numpy as np
from collections.abc import Callable, Sequence
from typing import Any
from numpy.typing import ArrayLike
from ...spaces import ColorSpace
from .._tracer.tracing import Node
from .curves import CurveFn

N_VERIFY: int

def normalized_functions(
    colorspace: ColorSpace,
    domain: Sequence[tuple[float, float]],
) -> tuple[Callable[[np.ndarray], np.ndarray], Callable[[np.ndarray], np.ndarray]]: ...

class Context:
    n: Any
    major: int
    grid_size: int | None
    domain: Any
    pcs: Any
    dense: bool
    fwd: Any
    bwd: Any
    trace_failures: dict[str, str]
    periods: Any
    device_samples: Any
    one_way: str | None
    deterministic: Any
    xyz_samples: Any
    xyz_finite: Any

    def __init__(self, colorspace: ColorSpace, version_major: int, grid_size: int | None) -> None: ...
    @property
    def fwd_root(self) -> Node | None: ...
    @property
    def bwd_root(self) -> Node | None: ...
    def forward_curves_matrix(self) -> tuple[list[CurveFn], np.ndarray, np.ndarray] | None: ...
    def backward_matrix_curves(
        self,
        hint: ArrayLike | None = None,
    ) -> tuple[np.ndarray, np.ndarray, list[CurveFn], list[tuple[float, float]]] | None: ...
    def inverts_forward(self) -> bool: ...
    def backward_agrees(self, expected: np.ndarray, actual: np.ndarray) -> bool: ...

def trace_root(
    fn: Callable[[Any], Any],
    n_in: int,
    n_out: int,
    name: str = "function",
    failures: dict[str, str] | None = None,
) -> Node | None: ...
