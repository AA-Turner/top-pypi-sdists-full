"""Pure-FASM `tkinter.messagebox` backed by native Win32 `MessageBoxW` (headless-guarded)."""

from __future__ import annotations

from _pyfasmc_native import dlg_message_box, os_getenv, pg_active_hwnd


def _is_headless() -> bool:
    return os_getenv("PYFASMC_HEADLESS_DIALOG", "") == "1"


def showinfo(title: str = "", message: str = "") -> str:
    if _is_headless():
        print("[INFO] " + title + ": " + message)
        return "ok"
    _rc: int = dlg_message_box(pg_active_hwnd(), title, message, 0x40)
    return "ok"


def showwarning(title: str = "", message: str = "") -> str:
    if _is_headless():
        print("[WARN] " + title + ": " + message)
        return "ok"
    _rc: int = dlg_message_box(pg_active_hwnd(), title, message, 0x30)
    return "ok"


def showerror(title: str = "", message: str = "") -> str:
    if _is_headless():
        print("[ERROR] " + title + ": " + message)
        return "ok"
    _rc: int = dlg_message_box(pg_active_hwnd(), title, message, 0x10)
    return "ok"


def askyesno(title: str = "", message: str = "") -> bool:
    if _is_headless():
        _t: str = title
        _m: str = message
        return False
    return dlg_message_box(pg_active_hwnd(), title, message, 0x24) == 6


def askokcancel(title: str = "", message: str = "") -> bool:
    if _is_headless():
        _t: str = title
        _m: str = message
        return False
    return dlg_message_box(pg_active_hwnd(), title, message, 0x21) == 1


def askretrycancel(title: str = "", message: str = "") -> bool:
    if _is_headless():
        _t: str = title
        _m: str = message
        return False
    return dlg_message_box(pg_active_hwnd(), title, message, 0x35) == 4


def askyesnocancel(title: str = "", message: str = "") -> bool | None:
    if _is_headless():
        _t: str = title
        _m: str = message
        return None
    rc: int = dlg_message_box(pg_active_hwnd(), title, message, 0x23)
    if rc == 6:
        return True
    if rc == 7:
        return False
    return None
