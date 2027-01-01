"""Contains all the data models used in inputs/outputs"""

from .not_found import NotFound
from .note import Note
from .unauthorized import Unauthorized

__all__ = (
    "Note",
    "NotFound",
    "Unauthorized",
)
