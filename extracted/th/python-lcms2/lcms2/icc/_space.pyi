from typing import Any
from .._constants import DEFAULT_COPYRIGHT, DEFAULT_ICC_VERSION
from .._types import IntentLike
from ..spaces import ColorSpace
from ._io.profile import ICCProfile
from ._writer.result import ICCWriteResult

__all__ = ["ICCSpace"]

class ICCSpace(ColorSpace):
    icc: Any
    description: Any
    kind: Any

    def __init__(self, source: str | bytes | ICCProfile) -> None: ...
    def to_icc_profile(
        self,
        path: str | None = None,
        *,
        version: int | tuple = DEFAULT_ICC_VERSION,
        intent: IntentLike | None = None,
        grid_size: int | None = None,
        description: str | None = None,
        copyright: str = DEFAULT_COPYRIGHT,
        force_clut: bool = False,
        strict: bool = False,
    ) -> ICCWriteResult: ...
