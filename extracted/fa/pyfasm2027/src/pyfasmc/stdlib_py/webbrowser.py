"""Pure-FASM compiled `webbrowser` stdlib module (`ShellExecuteA` on Win64)."""

from __future__ import annotations

from _pyfasmc_native import browser_open


def open(url: str, new: int = 0, autoraise: bool = True) -> bool:
    _n: int = new
    _a: bool = autoraise
    if len(url) == 0:
        return False
    return browser_open(url)


def open_new(url: str) -> bool:
    return open(url, 1, True)


def open_new_tab(url: str) -> bool:
    return open(url, 2, True)
