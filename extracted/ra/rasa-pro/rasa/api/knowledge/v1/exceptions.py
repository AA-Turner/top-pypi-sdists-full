"""Public exceptions for Mantle knowledge stores."""

from __future__ import annotations

from rasa.shared.exceptions import RasaException


class KnowledgeStoreError(RasaException):
    """Base error for Mantle knowledge store operations."""

    def __init__(self, message: str | None = None) -> None:
        self.message = message or "An error occurred while searching for documents."
        super().__init__(self.message)

    def __str__(self) -> str:
        return self.message
