"""Pure-FASM compiled `PIL.ImageFont` subset with metric estimation."""

from __future__ import annotations


class ImageFont:
    """Base font descriptor matching `PIL.ImageFont.ImageFont`."""

    path: str
    size: int

    def __init__(self, path: str = "default", size: int = 12) -> None:
        self.path = path
        self.size = size if size > 0 else 12

    def getbbox(self, text: str) -> tuple[int, int, int, int]:
        char_w: int = (self.size * 6) // 10
        if char_w < 1:
            char_w = 1
        return (0, 0, len(text) * char_w, self.size)

    def getlength(self, text: str) -> float:
        return float(len(text)) * (float(self.size) * 0.6)


class FreeTypeFont(ImageFont):
    """Font descriptor providing approximate glyph bounding boxes without libfreetype."""


def truetype(font: str, size: int = 12) -> FreeTypeFont:
    return FreeTypeFont(font, size)


def load_default(size: int = 12) -> FreeTypeFont:
    return FreeTypeFont("default", size)
