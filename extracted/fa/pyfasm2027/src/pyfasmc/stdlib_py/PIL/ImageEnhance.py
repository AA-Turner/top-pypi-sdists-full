"""Pure-FASM compiled `PIL.ImageEnhance` subset operating on RGBA pixel buffers."""

from __future__ import annotations

from .Image import Image, pack_rgba


class _EnhancerBase:
    image: Image

    def __init__(self, image: Image) -> None:
        self.image = image

    def _scale_rgb(self, factor: float, pivot: float) -> Image:
        out = Image(self.image.mode, self.image.width, self.image.height, 0)
        n: int = len(self.image.pixels)
        i: int = 0
        while i < n:
            px: int = self.image.pixels[i]
            a: int = (px >> 24) & 255
            r: int = (px >> 16) & 255
            g: int = (px >> 8) & 255
            b: int = px & 255
            nr: int = int(pivot + (float(r) - pivot) * factor)
            ng: int = int(pivot + (float(g) - pivot) * factor)
            nb: int = int(pivot + (float(b) - pivot) * factor)
            out.pixels[i] = pack_rgba(nr, ng, nb, a)
            i += 1
        return out


class Brightness(_EnhancerBase):
    def enhance(self, factor: float) -> Image:
        return self._scale_rgb(factor, 0.0)


class Contrast(_EnhancerBase):
    def enhance(self, factor: float) -> Image:
        return self._scale_rgb(factor, 128.0)


class Color(_EnhancerBase):
    def enhance(self, factor: float) -> Image:
        out = Image(self.image.mode, self.image.width, self.image.height, 0)
        n: int = len(self.image.pixels)
        i: int = 0
        while i < n:
            px: int = self.image.pixels[i]
            a: int = (px >> 24) & 255
            r: int = (px >> 16) & 255
            g: int = (px >> 8) & 255
            b: int = px & 255
            lum: float = 0.299 * float(r) + 0.587 * float(g) + 0.114 * float(b)
            nr: int = int(lum + (float(r) - lum) * factor)
            ng: int = int(lum + (float(g) - lum) * factor)
            nb: int = int(lum + (float(b) - lum) * factor)
            out.pixels[i] = pack_rgba(nr, ng, nb, a)
            i += 1
        return out


class Sharpness(_EnhancerBase):
    def enhance(self, factor: float) -> Image:
        _f: float = factor
        return self.image.copy()
