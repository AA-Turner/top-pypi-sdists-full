"""Pure-FASM `reportlab.pdfbase.pdfmetrics` font registry."""

from __future__ import annotations

from .ttfonts import TTFont

_REGISTERED_FONTS: list[str] = ["Helvetica", "Helvetica-Bold"]


def registerFont(font: TTFont) -> None:
    if font.fontName not in _REGISTERED_FONTS:
        _REGISTERED_FONTS.append(font.fontName)


def getRegisteredFontNames() -> list[str]:
    return list(_REGISTERED_FONTS)
