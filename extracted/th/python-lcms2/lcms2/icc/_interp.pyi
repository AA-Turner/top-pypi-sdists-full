import numpy as np
from collections.abc import Collection

def sample_clut(
    clut: np.ndarray,
    coords: np.ndarray,
    circular_channels: Collection[int] = ...,
) -> np.ndarray: ...
