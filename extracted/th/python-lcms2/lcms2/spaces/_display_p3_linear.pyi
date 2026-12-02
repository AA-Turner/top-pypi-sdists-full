from ._rgb import RGBSpace

__all__ = ["DisplayP3LinearSpace", "display_p3_linear"]

class DisplayP3LinearSpace(RGBSpace):
    name: str

display_p3_linear: DisplayP3LinearSpace
