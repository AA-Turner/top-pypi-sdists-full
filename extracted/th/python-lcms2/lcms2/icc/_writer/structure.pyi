import numpy as np
from collections.abc import Sequence
from typing import Any, TypeAlias
from numpy.typing import ArrayLike
from . import curves as cv
from .context import Context

Stage: TypeAlias = tuple[Any, ...]
Chain: TypeAlias = Sequence[Stage]

def identity(t: ArrayLike) -> np.ndarray: ...
def chain_as_curves_matrix(
    chain: Chain | None,
    n: int,
) -> tuple[list[cv.CurveFn], np.ndarray, np.ndarray] | None: ...
def chain_as_matrix_curves(
    chain: Chain | None,
    n: int,
) -> tuple[np.ndarray, np.ndarray, list[cv.CurveFn]] | None: ...
def stage_ranges(chain: Chain, samples: np.ndarray) -> list[list[tuple[float, float]] | None] | None: ...
def eval_chain(chain: Chain, x: np.ndarray) -> np.ndarray: ...
def chains(ctx: Context) -> tuple[list[Stage] | None, list[Stage] | None]: ...
