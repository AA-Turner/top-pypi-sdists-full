"""Pure-FASM `pygame.display` facade over active Win32/GDI32 window state."""

from __future__ import annotations

from _pyfasmc_native import (
    pg_active_hwnd,
    pg_active_surf,
    pg_flip,
    pg_set_active_window,
    pg_set_caption,
    pg_set_icon,
    pg_surf_free,
    pg_surf_height,
    pg_surf_width,
)

from ._core import Surface, Window

_pending_title: str = "pyfasmc pygame"
_pending_icon_handle: int = 0
_active_win: Window | None = None


def set_icon(surf: Surface) -> None:
    global _pending_icon_handle
    _pending_icon_handle = surf.handle
    hwnd: int = pg_active_hwnd()
    if hwnd != 0:
        pg_set_icon(hwnd, surf.handle)


def set_mode(size: tuple[int, int], title: str = "") -> Window:
    global _pending_title, _active_win
    w, h = size
    final_title: str = title if len(title) > 0 else _pending_title
    _pending_title = final_title
    cur_win: Window | None = _active_win
    if cur_win is not None:
        if len(title) > 0:
            pg_set_caption(cur_win.hwnd, final_title)
        if w != cur_win.surface.width or h != cur_win.surface.height:
            old_h: int = cur_win.surface.handle
            new_surf: Surface = Surface(w, h)
            cur_win.surface = new_surf
            pg_set_active_window(cur_win.hwnd, new_surf.handle)
            pg_surf_free(old_h)
        if _pending_icon_handle != 0:
            pg_set_icon(cur_win.hwnd, _pending_icon_handle)
        return cur_win
    win: Window = Window(w, h, final_title)
    _active_win = win
    if _pending_icon_handle != 0:
        pg_set_icon(win.hwnd, _pending_icon_handle)
    return win


def set_mode_flags(size: tuple[int, int], flags: int = 0) -> Window:
    _flags: int = flags
    return set_mode(size, "")


def set_caption(title: str) -> None:
    global _pending_title
    _pending_title = title
    hwnd: int = pg_active_hwnd()
    if hwnd != 0:
        pg_set_caption(hwnd, title)


def flip() -> None:
    hwnd: int = pg_active_hwnd()
    surf: int = pg_active_surf()
    if hwnd != 0 and surf != 0:
        pg_flip(hwnd, surf)


class DisplayInfo:
    """Basic display dimensions returned by `pygame.display.Info()`."""

    current_w: int
    current_h: int

    def __init__(self, width: int = 1280, height: int = 720) -> None:
        self.current_w = width
        self.current_h = height


def Info() -> DisplayInfo:
    return DisplayInfo(1280, 720)


def get_surface() -> Surface | None:
    h: int = pg_active_surf()
    if h == 0:
        return None
    cur_win: Window | None = _active_win
    if cur_win is not None and cur_win.surface.handle == h:
        return cur_win.surface
    s: Surface = Surface(1, 1)
    pg_surf_free(s.handle)
    s.handle = h
    s.width = pg_surf_width(h)
    s.height = pg_surf_height(h)
    return s
