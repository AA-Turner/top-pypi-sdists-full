"""UsedFiles: what a run's command names and its process imported, looked for among the files no comparison vouches for."""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from ..diff.changed_file import ADDED, IGNORED_BY_GIT, ChangedFile
from ..diff.file_rules import NOT_SAVED_WORDS
from ..diff.launch_tree import is_code_needed, list_used_paths
from ..diff.launch_tree.file_kinds import is_code_or_config

_HELD = "held back"


class UsedFiles:
    """``root``: the folder the run started in. It may be gone, or on another machine: then the names alone decide."""

    def __init__(self, root: str, argv: Sequence[str], loaded_files: Sequence[str]) -> None:
        self._root = root
        self._paths = list_used_paths(root, argv, loaded_files) if root else {}

    def list_ignored(self, ignored: Iterable[str], sizes: Mapping[str, int | None]) -> list[ChangedFile]:
        """Those of ``ignored`` the run cannot be rebuilt without."""
        return self._list_needed({path: IGNORED_BY_GIT for path in ignored if path in self._paths}, sizes)

    def list_held(self, held: Iterable[Mapping[str, Any]]) -> list[ChangedFile]:
        """The same of what Probe's rules kept off the file list: a file, or a whole folder."""
        reasons = {str(entry.get("path")): str(entry.get("reason")) for entry in held}
        found = {}
        for path in self._paths:
            above = next((place for place in (path, *_list_folders_above(path)) if place in reasons), None)
            if above is not None and self._is_file(path):
                found[path] = NOT_SAVED_WORDS.get(reasons[above], _HELD)
        return self._list_needed(found, {})

    def _list_needed(self, reasons: Mapping[str, str], sizes: Mapping[str, int | None]) -> list[ChangedFile]:
        return [
            ChangedFile(path, ADDED, size_bytes=sizes.get(path), not_saved=reason) for path, reason in reasons.items()
            if is_code_needed(self._root, path, sizes.get(path), is_commanded=self._paths[path])
        ]  # fmt: skip

    def _is_file(self, path: str) -> bool:
        """A word can also name a folder the run writes to."""
        return os.path.isfile(os.path.join(self._root, path)) if os.path.isdir(self._root) else is_code_or_config(path)


def _list_folders_above(path: str) -> list[str]:
    parts = path.split("/")
    return ["/".join(parts[:depth]) for depth in range(len(parts) - 1, 0, -1)]
