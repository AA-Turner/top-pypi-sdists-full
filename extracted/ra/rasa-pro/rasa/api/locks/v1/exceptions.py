"""Public exceptions for Mantle lock stores."""

from __future__ import annotations

from rasa.shared.exceptions import RasaException


class LockError(RasaException):
    """Exception raised when a lock cannot be acquired."""


__all__ = ["LockError"]
