from ._rgb import RGBSpace

__all__ = ["XYZD50Space", "xyz_d50"]

class XYZD50Space(RGBSpace):
    name: str

xyz_d50: XYZD50Space
