"""Pure-FASM `reportlab.lib.colors` subset."""

from __future__ import annotations


class Color:
    """Normalized RGB color matching `reportlab.lib.colors.Color`."""

    red: float
    green: float
    blue: float
    alpha: float

    def __init__(
        self, red: float = 0.0, green: float = 0.0, blue: float = 0.0, alpha: float = 1.0
    ) -> None:
        self.red = red
        self.green = green
        self.blue = blue
        self.alpha = alpha


def _hex_nibble(ch: str) -> int:
    code: int = ord(ch)
    if 48 <= code <= 57:
        return code - 48
    if 65 <= code <= 70:
        return code - 55
    if 97 <= code <= 102:
        return code - 87
    return 0


def _hex_byte(s: str, pos: int) -> float:
    return float((_hex_nibble(s[pos]) << 4) | _hex_nibble(s[pos + 1])) / 255.0


def HexColor(val: str) -> Color:
    s: str = val.strip()
    if s.startswith("#"):
        s = s[1:]
    if len(s) == 3:
        r: float = float(_hex_nibble(s[0]) * 17) / 255.0
        g: float = float(_hex_nibble(s[1]) * 17) / 255.0
        b: float = float(_hex_nibble(s[2]) * 17) / 255.0
        return Color(r, g, b, 1.0)
    if len(s) >= 6:
        return Color(_hex_byte(s, 0), _hex_byte(s, 2), _hex_byte(s, 4), 1.0)
    return Color(0.0, 0.0, 0.0, 1.0)
