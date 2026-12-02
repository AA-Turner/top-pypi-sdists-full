from ._rgb import RGBSpace

__all__ = ["Rec2100LinearSpace", "rec2100_linear"]

class Rec2100LinearSpace(RGBSpace):
    name: str

rec2100_linear: Rec2100LinearSpace
