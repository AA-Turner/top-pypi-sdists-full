"""Errors raised by the v1 FAISS store."""

from __future__ import annotations

from pathlib import Path

from rasa.api.knowledge.v1.faiss.constants import (
    LEGACY_RETRAIN_ERROR_MESSAGE,
    MISSING_INDEX_ERROR_MESSAGE,
)
from rasa.shared.exceptions import RasaException


class LegacyFaissModelError(RasaException):
    """Raised when a legacy LangChain-pickled FAISS model is detected."""

    def __init__(self, message: str = LEGACY_RETRAIN_ERROR_MESSAGE) -> None:
        super().__init__(message)


class MissingFaissIndexError(RasaException):
    """Raised when an Enterprise Search FAISS index is expected but missing."""

    def __init__(self, path: str | Path) -> None:
        super().__init__(MISSING_INDEX_ERROR_MESSAGE.format(path=path))
