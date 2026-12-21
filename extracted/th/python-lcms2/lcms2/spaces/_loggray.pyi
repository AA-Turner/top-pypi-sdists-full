import numpy as np
from collections.abc import Callable, Sequence
from typing import Any
from ._base import ColorSpace

__all__ = ["LogGraySpace", "loggray"]

class LogGraySpace(ColorSpace):
    name: str
    n_channels: int
    black: Any
    white: Any

    def __init__(
        self,
        black: float = 0.001,
        white_point: Any = None,
        *,
        n_channels: int | None = None,
        to_xyz: Callable | None = None,
        from_xyz: Callable | None = None,
        name: str | None = None,
        device_domain: tuple | list | None = None,
        channel_names: Sequence[str] | None = None,
    ) -> None:
        """Create the space.

        Parameters
        ----------
        black : float, optional
            Luminance of device value 0. Defaults to 0.001.
        white_point : str or array_like, shape (3,), optional
            White of device value 1: an illuminant name (``"D65"``) or XYZ. Defaults to D50.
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
        **kwargs
            Passed to `ColorSpace`.

        Raises
        ------
        ValueError
            If `black` is not in ``(0, 1)`` or `white_point` does not have shape ``(3,)``.

        Examples
        --------
        >>> from lcms2.spaces import LogGraySpace
        >>> LogGraySpace(black=0.01).black
        0.01
        """
    def to_xyz(self, gray: np.ndarray) -> np.ndarray: ...
    def from_xyz(self, xyz: np.ndarray) -> np.ndarray: ...

loggray: LogGraySpace
