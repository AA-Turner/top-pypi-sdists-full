from ._rgb import RGBSpace

__all__ = ["DisplayP3Space", "display_p3"]

class DisplayP3Space(RGBSpace):
    name: str

display_p3: DisplayP3Space
