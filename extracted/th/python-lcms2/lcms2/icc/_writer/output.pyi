from collections.abc import Sequence
from ..._constants import DEFAULT_A2B_GRID, DEFAULT_B2A_GRID, DEFAULT_COPYRIGHT
from ...spaces import ColorSpace
from .result import ICCWriteResult

def write_output_profile(
    colorspace: ColorSpace,
    *,
    version: Sequence[int] = (4, 4, 0),
    media_white: Sequence[float] | None = None,
    a2b_grid: int = DEFAULT_A2B_GRID,
    b2a_grid: int = DEFAULT_B2A_GRID,
    description: str | None = None,
    copyright: str = DEFAULT_COPYRIGHT,
) -> ICCWriteResult: ...
