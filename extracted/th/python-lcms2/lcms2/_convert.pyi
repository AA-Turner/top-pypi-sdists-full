import numpy as np
from typing import Any
from numpy.typing import ArrayLike, DTypeLike
from ._types import ColorSpaceLike, ProfileLike

__all__ = ["convert"]

def convert(
    data: ArrayLike | str,
    src: ProfileLike | ColorSpaceLike,
    dst: ProfileLike | ColorSpaceLike,
    *,
    out: np.ndarray | None = None,
    out_dtype: DTypeLike | None = None,
    normalized: bool = False,
    **options: Any,
) -> np.ndarray: ...
