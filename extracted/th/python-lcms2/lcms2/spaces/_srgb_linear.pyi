from ._rgb import RGBSpace

__all__ = ["SRGBLinearSpace", "srgb_linear"]

class SRGBLinearSpace(RGBSpace):
    name: str

srgb_linear: SRGBLinearSpace
