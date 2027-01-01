"""Pure-FASM compiled `openpyxl.styles` module (cell styling metadata classes)."""

from __future__ import annotations


class Color:
    """ARGB/RGB color descriptor compatible with `openpyxl.styles.Color`."""

    rgb: str
    theme: int
    tint: float

    def __init__(self, rgb: str = "FF000000", theme: int = -1, tint: float = 0.0) -> None:
        self.rgb = rgb
        self.theme = theme
        self.tint = tint

    def __str__(self) -> str:
        return self.rgb


class Font:
    """Font style metadata compatible with `openpyxl.styles.Font`."""

    name: str
    size: float
    bold: bool
    italic: bool
    underline: str
    strike: bool
    color: Color

    def __init__(
        self,
        name: str = "Calibri",
        size: float = 11.0,
        bold: bool = False,
        italic: bool = False,
        underline: str = "",
        strike: bool = False,
        color: str = "FF000000",
    ) -> None:
        self.name = name
        self.size = size
        self.bold = bold
        self.italic = italic
        self.underline = underline
        self.strike = strike
        self.color = Color(color)


class Alignment:
    """Cell alignment metadata compatible with `openpyxl.styles.Alignment`."""

    horizontal: str
    vertical: str
    wrap_text: bool
    indent: int

    def __init__(
        self,
        horizontal: str = "general",
        vertical: str = "bottom",
        wrap_text: bool = False,
        indent: int = 0,
    ) -> None:
        self.horizontal = horizontal
        self.vertical = vertical
        self.wrap_text = wrap_text
        self.indent = indent


class PatternFill:
    """Fill style metadata compatible with `openpyxl.styles.PatternFill`."""

    fill_type: str
    fgColor: str
    bgColor: str
    start_color: Color

    def __init__(
        self,
        fill_type: str = "",
        fgColor: str = "FFFFFFFF",
        bgColor: str = "FFFFFFFF",
        start_color: str = "",
    ) -> None:
        self.fill_type = fill_type
        self.fgColor = fgColor
        self.bgColor = bgColor
        sc: str = start_color if start_color != "" else fgColor
        self.start_color = Color(sc)


class Side:
    """Border side metadata compatible with `openpyxl.styles.Side`."""

    style: str
    color: str

    def __init__(self, style: str = "", color: str = "FF000000") -> None:
        self.style = style
        self.color = color


class Border:
    """Cell border metadata compatible with `openpyxl.styles.Border`."""

    left: Side
    right: Side
    top: Side
    bottom: Side

    def __init__(
        self,
        left: Side | None = None,
        right: Side | None = None,
        top: Side | None = None,
        bottom: Side | None = None,
    ) -> None:
        self.left = left if left is not None else Side()
        self.right = right if right is not None else Side()
        self.top = top if top is not None else Side()
        self.bottom = bottom if bottom is not None else Side()
