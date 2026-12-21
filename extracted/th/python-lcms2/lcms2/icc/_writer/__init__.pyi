from collections.abc import Sequence
from ..._constants import DEFAULT_COPYRIGHT, DEFAULT_RENDERING_INTENT
from ...spaces import ColorSpace
from .result import ICCWriteResult

__all__ = ["write_icc_bytes"]

def write_icc_bytes(
    colorspace: ColorSpace,
    *,
    version: Sequence[int] = (4, 4, 0),
    rendering_intent: int = DEFAULT_RENDERING_INTENT,
    grid_size: int | None = None,
    description: str | None = None,
    copyright: str = DEFAULT_COPYRIGHT,
    force_clut: bool = False,
    strict: bool = False,
) -> ICCWriteResult: ...
