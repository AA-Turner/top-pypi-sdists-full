"""The declared class count, as a method body shared by classes that expose it."""

from typing import Any


def declared_classes(self: Any) -> Any:
    """Return the class count the caller declared (``self.classes``)."""
    return self.classes
