import os
from collections.abc import Sequence
from typing import TypeAlias
from numpy.typing import ArrayLike
from ._constants import Flag, Intent
from ._profile import Profile
from .spaces import ColorSpace

__all__ = ["ColorSpaceLike", "FlagLike", "IntentLike", "ProfileLike", "WhitePointLike"]

IntentLike: TypeAlias = Intent | int | str
FlagLike: TypeAlias = Flag | int | str
WhitePointLike: TypeAlias = str | float | Sequence[float] | ArrayLike
ProfileLike: TypeAlias = Profile | str | os.PathLike[str] | bytes | bytearray | memoryview | ColorSpace | None
ColorSpaceLike: TypeAlias = ColorSpace | str
