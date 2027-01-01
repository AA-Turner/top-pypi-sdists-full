"""Disposable registration handle shared by Model Proxy hooks."""

from __future__ import annotations

from typing import Callable, Optional


class Disposable:
    """Idempotently release one hook registration."""

    def __init__(self, dispose: Callable[[], None]) -> None:
        if not callable(dispose):
            raise TypeError("dispose must be callable")
        self._dispose: Optional[Callable[[], None]] = dispose

    @property
    def disposed(self) -> bool:
        return self._dispose is None

    def dispose(self) -> None:
        callback = self._dispose
        if callback is None:
            return
        self._dispose = None
        callback()
