import numpy as np
from collections.abc import Callable, Mapping, Sequence
from typing import Any
from .._constants import DEFAULT_COPYRIGHT, DEFAULT_ICC_VERSION, DEFAULT_RENDERING_INTENT
from .._types import IntentLike
from ..icc import ICCWriteResult
from ._base import ColorSpace
from ._press import PressModel

__all__ = ["PrintCMYKSpace", "print_cmyk"]

class PrintCMYKSpace(ColorSpace):
    name: str
    n_channels: int
    icc_colour_space_signature: bytes
    has_rendering_intents: bool
    condition: str
    tac: Any
    gcr: Any
    black_start: Any
    black_max: Any
    tvi: Any
    yule_nielsen: Any
    model: PressModel
    media_white: Any

    def __init__(
        self,
        condition: str = "Coated CMYK",
        *,
        primaries: Mapping[str, Sequence[float]] | None = None,
        tac: float | None = None,
        gcr: float | None = None,
        black_start: float | None = None,
        black_max: float | None = None,
        tvi: Sequence[float] | None = None,
        yule_nielsen: float | None = None,
        n_channels: int | None = None,
        to_xyz: Callable | None = None,
        from_xyz: Callable | None = None,
        name: str | None = None,
        device_domain: tuple | list | None = None,
        channel_names: Sequence[str] | None = None,
    ) -> None:
        """Parameters
        ----------
        n_channels
            Number of device channels. Defaults to the class attribute, and to the
            length of `device_domain` when that lists one pair per channel.
        to_xyz
            Maps ``(..., n_channels)`` device values to ``(..., 3)`` XYZ.
            Required unless a subclass overrides `to_xyz`.
        from_xyz
            Maps ``(..., 3)`` XYZ to ``(..., n_channels)`` device values.
            Required unless a subclass overrides `from_xyz`.
        name
            Display name. Defaults to the registered name.
        device_domain
            Device value range written to ICC profiles: one ``(lo, hi)`` pair
            shared by every channel, or one pair per channel. Defaults to the
            class attribute, ``(0.0, 1.0)``. Profile tables cover exactly this
            range and clamp values outside it, so a space that needs negative or
            above-1 device values must declare a wider range, for example
            ``(-0.5, 1.5)``. Each end must be finite and ``lo < hi``.
        channel_names
            One name per channel, unique ignoring case. Defaults to the class attribute, and to the
            conventional names of the ICC data colour space (``"r"``, ``"g"``, ``"b"`` for RGB;
            ``"ch1"`` to ``"chN"`` when there is none).
        """
    def to_xyz(self, cmyk: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...
    def to_icc_profile(
        self,
        path: str | None = None,
        *,
        version: int | tuple = DEFAULT_ICC_VERSION,
        intent: IntentLike = DEFAULT_RENDERING_INTENT,
        grid_size: int | None = None,
        description: str | None = None,
        copyright: str = DEFAULT_COPYRIGHT,
        force_clut: bool = False,
        strict: bool = False,
        **kwargs: Any,
    ) -> ICCWriteResult: ...

print_cmyk: PrintCMYKSpace
