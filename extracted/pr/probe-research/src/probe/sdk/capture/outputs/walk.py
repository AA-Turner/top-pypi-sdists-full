"""List the run's folder: which files in it count as output, asked of the folder (`_walk`) or of a list of names made
without these rules (`FolderRules.filter_files`: the log helper's, `../logs/last_files.py`)."""

from __future__ import annotations

import os
import time
from typing import Any

from ...run.launch import ephemeral
from .. import code as _snapshot
from .. import owndirs as _owndirs

MAX_FINAL_ENTRIES = 200_000
#: A credential folder (`secrets/`) is walked, and each file in it held by its place: skipping it said nothing (FO-3).
SKIP_DIRS = (_snapshot.SKIP_DIRS - _snapshot.SKIP_SECRET_DIRS) | {".cache", ".probe"}
#: The most folders `FolderRules.describe` names.
_IGNORED_NAMED_MAX = 1_000


class FolderRules:
    """``ignore`` is the run's ``.probeignore`` rules: an excluded directory is not entered and an excluded file is not
    listed. ``is_home``: its hidden files are the person's own. Pseudo-filesystems are never entered."""

    def __init__(self, root: str, excluded: set[str], *, is_home: bool = False, ignore: Any = None) -> None:
        self.root = root
        #: Where the folder is by now. The rules themselves go by the path the run knew.
        self.found_at = root
        #: How many files and folders ``ignore`` left out.
        self.ignored_count = 0
        self._ignored_folders: list[str] = []
        self._excluded, self._is_home, self._ignore = excluded, is_home, ignore
        self._pseudo = ephemeral.pseudo_mountpoints()
        # The SDK's own folders below the root, wherever they are (`owndirs`):
        # `excluded` names this run's queue and state, not a $TMPDIR fallback's.
        self._own = _owndirs.current().within(os.path.realpath(root))
        self._queues = _owndirs.OutboxQueues(root)  # another run's outbox, by its layout (D6)

    def has_folder(self, path: str, rel: str, name: str) -> bool:
        if self._is_never_output(rel, name):
            return False
        if name in SKIP_DIRS or path in self._excluded or path in self._pseudo:
            return False
        if _snapshot.is_tagged_cache_dir(os.path.join(self.found_at, rel)):
            return False
        if self._is_ignored(path, is_dir=True):
            if len(self._ignored_folders) < _IGNORED_NAMED_MAX:
                self._ignored_folders.append(path)
            return False
        return True

    def has_file(self, path: str, rel: str, name: str) -> bool:
        return not self._is_never_output(rel, name) and not self._is_ignored(path)

    def filter_files(self, files: dict[str, tuple[int, int]]) -> dict[str, tuple[int, int]]:
        """Those of ``files`` that a walk would have listed."""
        folders: dict[str, bool] = {"": True}

        def is_entered(folder: str) -> bool:
            known = folders.get(folder)
            if known is None:
                above, _, name = folder.rpartition("/")
                known = folders[folder] = is_entered(above) and self.has_folder(self._get_path(folder), folder, name)
            return known

        return {
            rel: facts for rel, facts in files.items()
            if is_entered(rel.rpartition("/")[0]) and self.has_file(self._get_path(rel), rel, rel.rpartition("/")[2])
        }  # fmt: skip

    def describe(self) -> dict[str, Any]:
        """For the log helper, which cannot ask: what it need not list, and how many files it may list, as some of them
        are to be left out."""
        below = self.root.rstrip(os.sep) + os.sep
        paths = {path for path in (*self._excluded, *self._pseudo) if path.startswith(below)}
        return {
            "skip_names": sorted(SKIP_DIRS), "skip_paths": sorted(paths | set(self._ignored_folders)),
            "is_home": self._is_home, "max_files": MAX_FINAL_ENTRIES + self.ignored_count,
        }  # fmt: skip

    def _get_path(self, rel: str) -> str:
        return os.path.join(self.root, *rel.split("/"))

    def _is_never_output(self, rel: str, name: str) -> bool:
        if self._is_home and "/" not in rel and name.startswith("."):
            return True
        return (self._own is not None and self._own.top(rel) is not None) or self._queues.find_top(rel) is not None

    def _is_ignored(self, path: str, *, is_dir: bool = False) -> bool:
        if self._ignore is None or not self._ignore.ignored(path, is_dir=is_dir, capture_root=self.root):
            return False
        self.ignored_count += 1
        return True


def _walk(rules: FolderRules, limit: int, *, deadline: float | None = None) -> tuple[dict[str, tuple[int, int]], bool]:
    """``({relative posix path: (size, mtime_ns)}, cut_short)`` for the regular
    files under the root of ``rules``, stopping at ``limit`` files or ``deadline``. Symlinks
    are not followed or listed: a link's target can live anywhere, and the run
    did not write it. What the rules leave out does not count toward ``limit``."""
    found: dict[str, tuple[int, int]] = {}
    cut = len(rules.root.rstrip(os.sep)) + 1
    stack = [rules.root]
    while stack:
        try:
            listing = os.scandir(stack.pop())
        except OSError:
            continue
        with listing:
            for entry in listing:
                rel = entry.path[cut:].replace(os.sep, "/")
                try:
                    if entry.is_dir(follow_symlinks=False):
                        if rules.has_folder(entry.path, rel, entry.name):
                            stack.append(entry.path)
                        continue
                    if not entry.is_file(follow_symlinks=False) or not rules.has_file(entry.path, rel, entry.name):
                        continue
                    info = entry.stat(follow_symlinks=False)
                except OSError:
                    continue
                if len(found) >= limit:
                    return found, True
                found[rel] = (info.st_size, info.st_mtime_ns)
        if deadline is not None and time.monotonic() > deadline:
            return found, True
    return found, False
