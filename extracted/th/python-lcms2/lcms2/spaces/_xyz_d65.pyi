from ._rgb import RGBSpace

__all__ = ["XYZD65Space", "xyz_d65"]

class XYZD65Space(RGBSpace):
    name: str

xyz_d65: XYZD65Space
