"""Pure-FASM `pygame.key` facade."""

from __future__ import annotations

from _pyfasmc_native import pg_key_down

from ._core import (
    K_BACKSPACE,
    K_DOWN,
    K_ESCAPE,
    K_LALT,
    K_LCTRL,
    K_LEFT,
    K_LSHIFT,
    K_RALT,
    K_RCTRL,
    K_RETURN,
    K_RIGHT,
    K_RSHIFT,
    K_SHIFT,
    K_SPACE,
    K_TAB,
    K_UP,
    KMOD_ALT,
    KMOD_CTRL,
    KMOD_SHIFT,
)


def get_pressed() -> list[bool]:
    out: list[bool] = []
    vk: int = 0
    while vk < 256:
        out.append(pg_key_down(vk))
        vk += 1
    return out


def get_mods() -> int:
    mods: int = 0
    if pg_key_down(K_LSHIFT) or pg_key_down(K_RSHIFT) or pg_key_down(K_SHIFT):
        mods = mods | KMOD_SHIFT
    if pg_key_down(K_LCTRL) or pg_key_down(K_RCTRL):
        mods = mods | KMOD_CTRL
    if pg_key_down(K_LALT) or pg_key_down(K_RALT):
        mods = mods | KMOD_ALT
    return mods


def set_repeat(delay_ms: int = 0, interval_ms: int = 0) -> None:
    _d: int = delay_ms
    _i: int = interval_ms
    return


def name(key: int) -> str:
    if key == K_SPACE:
        return "space"
    if key == K_RETURN:
        return "return"
    if key == K_ESCAPE:
        return "escape"
    if key == K_BACKSPACE:
        return "backspace"
    if key == K_TAB:
        return "tab"
    if key == K_LEFT:
        return "left"
    if key == K_RIGHT:
        return "right"
    if key == K_UP:
        return "up"
    if key == K_DOWN:
        return "down"
    if 48 <= key <= 57:
        return "0123456789"[key - 48]
    if 65 <= key <= 90:
        return "abcdefghijklmnopqrstuvwxyz"[key - 65]
    return "key_" + str(key)
