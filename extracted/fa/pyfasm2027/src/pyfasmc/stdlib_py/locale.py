"""Pure-FASM compiled `locale` stdlib module (UTF-8 defaults)."""

from __future__ import annotations

LC_CTYPE: int = 2
LC_NUMERIC: int = 4
LC_TIME: int = 5
LC_ALL: int = 0


def getpreferredencoding(do_setlocale: bool = True) -> str:
    return "utf-8"


def getlocale(category: int = 2) -> tuple[str, str]:
    return ("en_US", "UTF-8")


def setlocale(category: int, locale_name: str = "") -> str:
    if locale_name == "":
        return "en_US.UTF-8"
    return locale_name
