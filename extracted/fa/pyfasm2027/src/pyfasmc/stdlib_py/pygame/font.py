"""Pure-FASM `pygame.font` facade (Unicode Win32 GDI32 rendering)."""

from __future__ import annotations

from ._core import Font


def match_font(name: str, bold: bool = False, italic: bool = False) -> str:
    return name


def SysFont(name: str, size: int, bold: bool = False, italic: bool = False) -> Font:
    first: str = name.split(",")[0].strip()
    return Font(first if len(first) > 0 else "Arial", size, bold)


def get_fonts() -> list[str]:
    return ["arial", "consolas", "courier new", "lucida sans unicode", "segoe ui", "tahoma"]
