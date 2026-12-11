import numpy as np
from typing import Any
from numpy.typing import DTypeLike

__all__ = ["convert"]

def convert(
    data: Any,
    src: Any,
    dst: Any,
    *,
    out: np.ndarray | None = None,
    out_dtype: DTypeLike | None = None,
    normalized: bool = False,
    **options: Any,
) -> np.ndarray: ...
