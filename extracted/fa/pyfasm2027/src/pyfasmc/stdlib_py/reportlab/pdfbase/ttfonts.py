"""Pure-FASM `reportlab.pdfbase.ttfonts` descriptor."""

from __future__ import annotations


class TTFont:
    """TrueType font descriptor matching `reportlab.pdfbase.ttfonts.TTFont`."""

    fontName: str
    filename: str

    def __init__(self, name: str, filename: str) -> None:
        self.fontName = name
        self.filename = filename
