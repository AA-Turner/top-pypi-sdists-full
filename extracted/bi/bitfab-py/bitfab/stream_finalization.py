from __future__ import annotations

from typing import Any


class StreamFinalizationError(Exception):
    def __init__(self, message: str, output: Any) -> None:
        super().__init__(message)
        self.output = output
