"""Pure-FASM compiled `PIL.ImageFilter` filter descriptors."""

from __future__ import annotations


class Filter:
    """Base image filter descriptor."""

    name: str
    radius: float

    def __init__(self, name: str = "filter", radius: float = 0.0) -> None:
        self.name = name
        self.radius = radius


class GaussianBlur(Filter):
    """Gaussian blur filter descriptor matching `PIL.ImageFilter.GaussianBlur`."""

    def __init__(self, radius: float = 2.0) -> None:
        super().__init__("GaussianBlur", radius)


BLUR: Filter = Filter("BLUR")
CONTOUR: Filter = Filter("CONTOUR")
DETAIL: Filter = Filter("DETAIL")
EDGE_ENHANCE: Filter = Filter("EDGE_ENHANCE")
EDGE_ENHANCE_MORE: Filter = Filter("EDGE_ENHANCE_MORE")
EMBOSS: Filter = Filter("EMBOSS")
FIND_EDGES: Filter = Filter("FIND_EDGES")
SHARPEN: Filter = Filter("SHARPEN")
SMOOTH: Filter = Filter("SMOOTH")
SMOOTH_MORE: Filter = Filter("SMOOTH_MORE")
