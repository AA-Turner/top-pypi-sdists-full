from collections.abc import Callable, Mapping, Sequence
from typing import Any
from ._profile import Profile

__all__ = ["ProfileBuilders"]

class ProfileBuilders:
    @classmethod
    def srgb(cls) -> Profile: ...
    @classmethod
    def lab(
        cls,
        white_point: Any = None,
        *,
        version: int = 4,
        degrees: int = 2,
        temperature: float | None = None,
    ) -> Profile: ...
    @classmethod
    def xyz(cls) -> Profile: ...
    @classmethod
    def rgb(
        cls,
        white_point: Any = "D65",
        primaries: Sequence[Sequence[float]] = ((0.64, 0.33), (0.3, 0.6), (0.15, 0.06)),
        gamma: Any = 2.2,
        *,
        degrees: int = 2,
        description: str | None = None,
    ) -> Profile: ...
    @classmethod
    def gray(cls, white_point: Any = "D50", gamma: Any = 2.2, *, degrees: int = 2) -> Profile: ...
    @classmethod
    def abstract(
        cls,
        brightness: float = 0.0,
        contrast: float = 1.0,
        hue: float = 0.0,
        saturation: float = 0.0,
        *,
        temp_src: int = 0,
        temp_dst: int = 0,
        lut_points: int = 17,
    ) -> Profile: ...
    @classmethod
    def ink_limiting(cls, limit: float = 300.0, color_space: str = "CMYK") -> Profile: ...
    @classmethod
    def cmyk(
        cls,
        condition: str = "Coated CMYK",
        *,
        tac: float | None = None,
        gcr: float | None = None,
        black_start: float | None = None,
        black_max: float | None = None,
        version: int = 4,
        primaries: Mapping[str, Sequence[float]] | None = None,
        tvi: Sequence[float] | None = None,
        yule_nielsen: float = 1.0,
        n_channels: int | None = None,
        to_xyz: Callable | None = None,
        from_xyz: Callable | None = None,
        name: str | None = None,
        device_domain: tuple | list | None = None,
        channel_names: Sequence[str] | None = None,
    ) -> Profile: ...
    @classmethod
    def linearization(cls, curves: Sequence[Any], color_space: str = "RGB") -> Profile: ...
