"""Put working files into our copy of the index. One odd path costs only itself: git takes a list whole or not at all."""

from __future__ import annotations

import contextlib
import os
from collections.abc import Collection, Iterable, Mapping, Sequence

from ..repository import TIMEOUT, GitUnreadable, RepositoryReader

#: Past this many files git cannot read, the trouble is not the files (a full disk): the capture fails with git's reason.
_MAX_UNREADABLE = 50


class LinkedFolders:
    """Which paths sit behind a folder that is a link: git holds the link, never a file behind it."""

    def __init__(self, root: str) -> None:
        self._root = root
        self._seen: dict[str, bool] = {"": False}

    def has_above(self, path: str) -> bool:
        folder = path.rpartition("/")[0]
        if folder not in self._seen:
            self._seen[folder] = self.has_above(folder) or os.path.islink(os.path.join(self._root, folder))
        return self._seen[folder]


def add_large_file(reader: RepositoryReader, path: str, *, timeout: float) -> bool:
    """Whether git read this one file into the index in time; one it did not keeps the version it had."""
    return _try_adding(reader, [path], timeout=timeout, is_timeout_fatal=False) is None


def add_files(reader: RepositoryReader, paths: Sequence[str]) -> list[str]:
    """Read these files into the index (one gone from disk leaves it). Returns those git could not read: a file that
    shrinks while git reads it kills git."""
    unreadable: list[str] = []
    _add(reader, paths, unreadable)
    return unreadable


def remove_files(reader: RepositoryReader, paths: Sequence[str]) -> None:
    """Take these out of the index, whatever is on disk."""
    if paths:
        reader.run("update-index", "--force-remove", "-z", "--stdin", stdin=join_nul(paths))


def set_entries(reader: RepositoryReader, entries: Mapping[str, tuple[str, str]]) -> None:
    """Point these paths at a mode and an object git has already; no file is read."""
    if entries:
        lines = "".join(f"{mode} {oid}\t{path}\0" for path, (mode, oid) in entries.items())
        reader.run("update-index", "--add", "--replace", "-z", "--index-info", stdin=os.fsencode(lines))


def restore_entries(reader: RepositoryReader, paths: Collection[str]) -> None:
    """Point these paths at what the index had at the launch, this side's version of one in conflict."""
    if not paths:
        return
    wanted, found = set(paths), {}
    for line in reader.list_paths("ls-files", "-z", "--stage", index=reader.first_index):
        fields, _, path = line.partition("\t")
        mode, oid, stage = fields.split(" ")
        if path in wanted and stage in ("0", "2"):
            found[path] = (mode, oid)
    remove_files(reader, list(wanted))  # each stage of a conflict too
    set_entries(reader, found)


def settle_conflicts(reader: RepositoryReader) -> None:
    """A file still in conflict (one left out during a merge) goes back to this side's committed version: git writes no
    tree of an index with a conflict in it."""
    ours: dict[str, str] = {}
    for line in reader.list_paths("ls-files", "-u", "-z"):
        fields, _, path = line.partition("\t")
        mode, oid, stage = fields.split(" ")
        ours.setdefault(path, f"0 {'0' * len(oid)}\t{path}\0")
        if stage == "2":
            ours[path] += f"{mode} {oid}\t{path}\0"
    if ours:
        reader.run("update-index", "-z", "--index-info", stdin=os.fsencode("".join(ours.values())))


def join_nul(paths: Iterable[str]) -> bytes:
    return b"".join(os.fsencode(path) + b"\0" for path in paths)


def _add(reader: RepositoryReader, paths: Sequence[str], unreadable: list[str]) -> None:
    if not paths:
        return
    failed = _try_adding(reader, paths)
    if failed is None:
        return
    if len(paths) > 1:
        middle = len(paths) // 2
        _add(reader, paths[:middle], unreadable)
        _add(reader, paths[middle:], unreadable)
    elif _try_adding(reader, paths) is not None:  # once more: it may have changed only then
        unreadable.append(paths[0])
        if len(unreadable) > _MAX_UNREADABLE:
            raise failed


def _try_adding(
    reader: RepositoryReader, paths: Sequence[str], *, timeout: float = float("inf"), is_timeout_fatal: bool = True
) -> GitUnreadable | None:
    try:
        reader.run("update-index", "--add", "--remove", "--replace", "-z", "--stdin", stdin=join_nul(paths), timeout=timeout)
    except GitUnreadable as exc:
        if str(exc) == TIMEOUT and is_timeout_fatal:
            raise
        with contextlib.suppress(OSError):  # a killed git leaves its lock on our index
            os.unlink(f"{reader.index}.lock")
        return exc
    return None
