from ._rgb import RGBSpace

__all__ = ["XYZD65Space", "xyz_d65"]

class XYZD65Space(RGBSpace):
    name: str
    icc_colour_space_signature: bytes

xyz_d65: XYZD65Space
