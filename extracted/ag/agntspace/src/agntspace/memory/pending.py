"""File identity for current and legacy pending memory updates."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agntspace.vault.reader import VaultReader

_PREFIXES = ("memory-updates_", "memory_")


class PendingMemoryConflict(ValueError):
    """Two files claim the same review identity; never silently approve either."""


def pending_memory_date(filename: str) -> str | None:
    if not filename.endswith(".md"):
        return None
    for prefix in _PREFIXES:
        if filename.startswith(prefix):
            return filename[len(prefix):-3] or None
    return None


def resolve_pending_memory_path(reader: VaultReader, date: str) -> str | None:
    # The date is a filename component, never an arbitrary vault path.
    if not date or any(char in date for char in ("/", "\\", "\0")):
        return None
    matches = [
        path for prefix in _PREFIXES
        if reader.exists(path := f"memory/pending/{prefix}{date}.md")
    ]
    if len(matches) > 1:
        raise PendingMemoryConflict(f"Multiple memory update files for {date}; resolve the duplicate filenames before reviewing")
    return matches[0] if matches else None
