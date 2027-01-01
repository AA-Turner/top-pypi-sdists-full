"""Pure-FASM icon installer for best_pygame.window_icons (no ctypes.windll)."""

from __future__ import annotations

from typing import Any

from pygame import display, draw
from pygame._core import Font, Surface


def install_pygame_icon(stem: str) -> None:
    surf: Surface = Surface(64, 64)
    surf.fill_rgba(0, 0, 0, 0)
    draw.rect_rgba_tuple(surf, (30, 64, 175, 255), (2, 2, 60, 60), 0, 14)
    draw.rect_rgba_tuple(surf, (147, 197, 253, 255), (2, 2, 60, 60), 2, 14)
    letter: str = stem[:1].upper() if len(stem) > 0 else "G"
    f: Font = Font("Lucida Sans Unicode", 34, True)
    txt: Surface = f.render(letter, 255, 255, 255)
    surf.blit(txt, (64 - txt.width) // 2, (64 - txt.height) // 2)
    display.set_icon(surf)


def apply_tk_window_icon(root: Any = 0, stem: str = "") -> None:
    _r: Any = root
    _s: str = stem
    return


def install_tk_icons(root: Any = 0, stem: str = "") -> None:
    _r: Any = root
    _s: str = stem
    return
