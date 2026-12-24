"""New files over 1 MB that are a tracked one under another name: moved with `mv`, or renamed and edited."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from ...changed_file import LargeFileBudget, is_binary_file, is_near_size
from ...repository import RepositoryReader
from ..index_writer import set_entries
from .large_files import KnownContent, has_content
from ..working_files import StoredFile, list_gone_files


@dataclass
class MovedFiles:
    #: Byte for byte a file that is gone from its old name, by the new one.
    same: dict[str, StoredFile] = field(default_factory=dict)
    #: Text that may be one that is gone, edited: `DiffBuilder` asks git once it is in the tree.
    alike: set[str] = field(default_factory=set)


def find_moved_files(reader: RepositoryReader, paths: list[str], budget: LargeFileBudget) -> MovedFiles:
    """Which of these new files git had under a name that is gone. A copy of a file that is still there is a new file."""
    moved = MovedFiles()
    gone = list_gone_files(reader) if paths else []
    sizes = reader.read_sizes(stored.oid for stored in gone)
    for path in paths:
        full = os.path.join(reader.paths.root, path)
        size = os.path.getsize(full) if os.path.isfile(full) else 0
        for stored in gone:
            if sizes.get(stored.oid) == size and has_content(full, KnownContent(stored.oid, size), budget):
                moved.same[path] = stored
                break
        else:
            if any(is_near_size(size, old) for old in sizes.values()) and not is_binary_file(full):
                moved.alike.add(path)
    return moved


def add_moved_files(reader: RepositoryReader, moved: MovedFiles) -> None:
    """Under the new name, by the bytes git has already."""
    set_entries(reader, {path: (_get_mode(reader, path, stored), stored.oid) for path, stored in moved.same.items()})


def _get_mode(reader: RepositoryReader, path: str, stored: StoredFile) -> str:
    if reader.read_text("config", "--type=bool", "core.filemode") == "false":
        return stored.mode
    return "100755" if os.stat(os.path.join(reader.paths.root, path)).st_mode & 0o100 else "100644"
