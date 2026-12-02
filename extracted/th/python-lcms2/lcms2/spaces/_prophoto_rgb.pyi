from ._rgb import RGBSpace

__all__ = ["ProPhotoRGBSpace", "prophoto_rgb"]

class ProPhotoRGBSpace(RGBSpace):
    name: str

prophoto_rgb: ProPhotoRGBSpace
