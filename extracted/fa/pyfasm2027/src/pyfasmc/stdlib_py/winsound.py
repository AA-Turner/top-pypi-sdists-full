"""Pure-FASM compiled `winsound` compatibility stdlib module."""

from __future__ import annotations

SND_SYNC: int = 0x0000
SND_ASYNC: int = 0x0001
SND_NODEFAULT: int = 0x0002
SND_MEMORY: int = 0x0004
SND_LOOP: int = 0x0008
SND_NOSTOP: int = 0x0010
SND_PURGE: int = 0x0040
SND_FILENAME: int = 0x00020000

MB_OK: int = 0x0000
MB_ICONHAND: int = 0x0010
MB_ICONQUESTION: int = 0x0020
MB_ICONEXCLAMATION: int = 0x0030
MB_ICONASTERISK: int = 0x0040


def PlaySound(sound: str | None, flags: int) -> None:
    _s: str | None = sound
    _f: int = flags


def Beep(frequency: int, duration: int) -> None:
    _freq: int = frequency
    _dur: int = duration


def MessageBeep(kind: int = 0) -> None:
    _k: int = kind


__all__ = [
    "MB_ICONASTERISK",
    "MB_ICONEXCLAMATION",
    "MB_ICONHAND",
    "MB_ICONQUESTION",
    "MB_OK",
    "SND_ASYNC",
    "SND_FILENAME",
    "SND_LOOP",
    "SND_MEMORY",
    "SND_NODEFAULT",
    "SND_NOSTOP",
    "SND_PURGE",
    "SND_SYNC",
    "Beep",
    "MessageBeep",
    "PlaySound",
]
