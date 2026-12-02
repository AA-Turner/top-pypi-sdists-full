from ._rgb import RGBSpace

__all__ = ["Rec2020Space", "rec2020"]

class Rec2020Space(RGBSpace):
    name: str

rec2020: Rec2020Space
