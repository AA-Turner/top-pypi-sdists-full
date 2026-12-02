import numpy as np
from typing import Any
from ..spaces import ColorSpace

GAMUTS: tuple[str, str, str]

def resolve_space(space: Any) -> ColorSpace: ...

def gamut_map_oklab(lab: np.ndarray, mode: str = 'chroma') -> np.ndarray: ...

def oklab_to_lch(lab: np.ndarray) -> np.ndarray: ...

def lch_to_lab(lch: np.ndarray) -> np.ndarray: ...

def oklch_to_srgb(lch: np.ndarray, mode: str = 'chroma') -> np.ndarray: ...

def interpolate(
    colors: np.ndarray,
    space: ColorSpace,
    positions: np.ndarray,
    n: int,
    gamut: str,
) -> np.ndarray: ...
