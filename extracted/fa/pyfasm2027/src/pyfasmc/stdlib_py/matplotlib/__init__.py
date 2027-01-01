"""Pure-FASM compiled `matplotlib` 2D plotting package (zero C/Qt/Tk dependencies)."""

from __future__ import annotations

from . import figure  # noqa: F401


def use(backend: str = "") -> None:
    _b: str = backend
    return
