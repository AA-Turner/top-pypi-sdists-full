import numpy as np
from collections.abc import Sequence
from typing import Any

_UNARY: dict
_BINARY: dict
_VARIADIC: dict
_CONSTANTS: dict

def _branch_layout(ops: Sequence[tuple[str, Any]], i: int) -> tuple[int, int, int, bool]: ...

def eval_calc_element(
    decoded: dict,
    x: np.ndarray,
    out_ch: int,
) -> np.ndarray: ...
