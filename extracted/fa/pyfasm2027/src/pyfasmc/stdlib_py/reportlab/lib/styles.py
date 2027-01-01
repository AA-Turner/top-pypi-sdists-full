"""Pure-FASM `reportlab.lib.styles` subset."""

from __future__ import annotations

from .colors import Color


class ParagraphStyle:
    """Paragraph typography settings matching common `ParagraphStyle` fields."""

    name: str
    fontName: str
    fontSize: float
    leading: float
    textColor: Color | None
    spaceBefore: float
    spaceAfter: float
    alignment: int

    def __init__(
        self,
        name: str,
        fontName: str = "Helvetica",
        fontSize: float = 10.0,
        leading: float = 12.0,
        textColor: Color | None = None,
        spaceBefore: float = 0.0,
        spaceAfter: float = 0.0,
        alignment: int = 0,
    ) -> None:
        self.name = name
        self.fontName = fontName
        self.fontSize = fontSize
        self.leading = leading
        self.textColor = textColor
        self.spaceBefore = spaceBefore
        self.spaceAfter = spaceAfter
        self.alignment = alignment
