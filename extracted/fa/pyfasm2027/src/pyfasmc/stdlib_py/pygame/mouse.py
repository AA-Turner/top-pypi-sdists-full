"""Pure-FASM `pygame.mouse` facade."""

from __future__ import annotations

from _pyfasmc_native import (
    pg_active_hwnd,
    pg_mouse_buttons,
    pg_mouse_x,
    pg_mouse_y,
    pg_set_cursor_visible,
)


def get_pos() -> tuple[int, int]:
    hwnd: int = pg_active_hwnd()
    if hwnd == 0:
        return 0, 0
    return pg_mouse_x(hwnd), pg_mouse_y(hwnd)


def get_pressed() -> tuple[bool, bool, bool]:
    mask: int = pg_mouse_buttons()
    return (mask & 1) != 0, (mask & 2) != 0, (mask & 4) != 0


def set_visible(visible: bool) -> None:
    pg_set_cursor_visible(visible)


def get_focused() -> bool:
    return pg_active_hwnd() != 0
