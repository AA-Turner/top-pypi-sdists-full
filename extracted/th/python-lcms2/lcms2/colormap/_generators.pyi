from typing import Any
from ._colormap import Colormap

class GeneratorsMixin:
    @classmethod
    def sequential(
        cls,
        hue_start: Any,
        hue_end: Any = None,
        *,
        lightness: tuple[float, float] = (0.15, 0.97),
        chroma: float = 0.12,
        n: int = 256,
        name: str | None = None,
    ) -> Colormap: ...
    @classmethod
    def diverging(
        cls,
        low: Any,
        high: Any,
        *,
        center: Any = "#f2f2f2",
        n: int = 256,
        name: str | None = None,
    ) -> Colormap: ...
    @classmethod
    def cyclic(
        cls,
        hue_start: float = 0.0,
        *,
        lightness: float = 0.7,
        chroma: float = 0.1,
        n: int = 256,
        name: str | None = None,
    ) -> Colormap: ...
    @classmethod
    def qualitative(
        cls,
        k: int,
        *,
        lightness: float = 0.7,
        chroma: float = 0.12,
        hue_start: float = 25.0,
        name: str | None = None,
    ) -> Colormap: ...
