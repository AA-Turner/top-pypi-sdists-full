"""Pure-FASM `tkinter.colorchooser` backed by native Win32 `ChooseColorW`."""

from __future__ import annotations

from _pyfasmc_native import dlg_choose_color, os_getenv, pg_active_hwnd
from customtkinter import CTkBaseClass


def _hex_to_rgb_int(spec: str) -> int:
    s: str = spec.strip()
    if len(s) == 7 and s[0] == "#":
        digits: str = "0123456789abcdef"
        ls: str = s[1:].lower()
        val: int = 0
        i: int = 0
        while i < 6:
            d: int = digits.find(ls[i])
            if d < 0:
                return 0
            val = (val << 4) | d
            i += 1
        return val
    return 0


def _rgb_to_hex(rgb: int) -> str:
    digits: str = "0123456789abcdef"
    out: str = "#"
    shift: int = 20
    while shift >= 0:
        out = out + digits[(rgb >> shift) & 15]
        shift -= 4
    return out


def askcolor(
    color: str = "",
    title: str = "",
    initialcolor: str = "",
    parent: CTkBaseClass | None = None,
) -> tuple[tuple[int, int, int] | None, str | None]:
    _t: str = title
    _p: CTkBaseClass | None = parent
    init_hex: str = color if len(color) > 0 else initialcolor
    if os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1":
        if len(init_hex) > 0:
            return None, init_hex
        return None, None
    picked: int = dlg_choose_color(pg_active_hwnd(), _hex_to_rgb_int(init_hex))
    if picked < 0:
        return None, None
    r: int = (picked >> 16) & 255
    g: int = (picked >> 8) & 255
    b: int = picked & 255
    return (r, g, b), _rgb_to_hex(picked)
