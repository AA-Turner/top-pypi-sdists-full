"""ChangedFile: one file that differs from the commit a snapshot names, and why the diff does not hold it."""

from __future__ import annotations

import os
import time
from collections.abc import Collection, Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any

from probe.generated.units import BYTES_PER_MIB

from .....generated.code_state import describe_files_left_out, is_data_reference
from ....held_files import mask_path

ADDED, MODIFIED, DELETED, RENAMED = "added", "modified", "deleted", "renamed"

#: How much of such larger text files one snapshot compares, submodules included, the smallest first: 10 MB cost a run's start 0.3 s, and 2 s
#: when every line moved (DESIGN.md).
MAX_LARGE_TEXT_BYTES = 10 * BYTES_PER_MIB
#: What those files may cost the run's start in all: git's line diff can take minutes on one that repeats its lines (class
#: labels, 0/1 predictions).
LARGE_TEXT_SECONDS = 1.5
#: What asking whether large files still hold what git has may cost it, in all: about 1 GB read.
COMPARE_SECONDS = 1.5
_TEXT_CHECK_BYTES = 8000
IGNORED_BY_GIT = "ignored by git"
NOT_READABLE = "not readable"
OUTSIDE_FOLDER = "outside the launch folder"
NEVER_ADDED = "never added to git"
#: Files of one kind (new and outside the launch folder, or never added to git) a snapshot names; it counts the rest.
MAX_NAMED_ALIKE = 1_000


@dataclass(frozen=True)
class ChangedFile:
    """``not_saved`` None: the diff holds the change. Paths start at the repository's root."""

    path: str
    status: str
    old_path: str | None = None
    size_bytes: int | None = None
    modified_at: str | None = None
    not_saved: str | None = None
    #: Not saved, and the run's code is whole without it: it is named, and leaves the state alone.
    is_optional: bool = False
    #: A deletion the patch does not hold: this entry is all a restore learns it from.
    is_deleted_by_name: bool = False
    #: ``path`` is a whole repository inside this one, and nothing of it was saved.
    is_repository: bool = False

    @property
    def is_missing(self) -> bool:
        """Whether the run's code cannot be rebuilt without what was left out here."""
        return self.not_saved is not None and not self.is_optional and not self.is_data_reference

    @property
    def is_data_reference(self) -> bool:
        """Whether this is large data the record has by path and size only (`code_state.is_data_reference`)."""
        return is_data_reference({"path": self.path, "not_saved": self.not_saved, "size_bytes": self.size_bytes,
                                  "is_repository": self.is_repository})  # fmt: skip

    def make_optional(self, is_optional: bool) -> ChangedFile:
        return replace(self, is_optional=is_optional)

    def mask_paths(self) -> ChangedFile:
        """The same file, any key in its paths hidden, unless the diff holds it: then a person let its name through."""
        if self.not_saved is None and not self.is_deleted_by_name:
            return self
        old_path = mask_path(self.old_path) if self.old_path is not None else None
        return replace(self, path=mask_path(self.path), old_path=old_path)

    def place_in_folder(self, folder: str) -> ChangedFile:
        """The same file, its paths from the outer repository's root; `.` (the whole repository) is the folder itself."""
        old_path = f"{folder}/{self.old_path}" if self.old_path is not None else None
        return replace(self, path=folder if self.path == "." else f"{folder}/{self.path}", old_path=old_path)

    @classmethod
    def from_record(cls, entry: dict[str, Any]) -> ChangedFile:
        return cls(str(entry.get("path")), str(entry.get("status") or MODIFIED), size_bytes=entry.get("size_bytes"),
                   not_saved=entry.get("not_saved"), is_optional=bool(entry.get("is_optional")),
                   is_repository=bool(entry.get("is_repository")))  # fmt: skip

    def to_record(self) -> dict[str, Any]:
        """The record's `changed_files` entry."""
        fields = {
            "path": self.path, "status": self.status, "old_path": self.old_path, "size_bytes": self.size_bytes,
            "modified_at": self.modified_at, "not_saved": self.not_saved, "is_optional": self.is_optional or self.is_data_reference or None,
            "is_repository": self.is_repository or None,
        }  # fmt: skip
        return {key: value for key, value in fields.items() if value is not None}


def is_binary(head: bytes) -> bool:
    """Git's own rule: a zero byte in the first 8,000."""
    return b"\0" in head[:_TEXT_CHECK_BYTES]


def is_binary_file(path: str) -> bool:
    try:
        with open(path, "rb") as handle:
            return is_binary(handle.read(_TEXT_CHECK_BYTES))
    except OSError:
        return True


def is_near_size(size: int, other: int) -> bool:
    """Whether one may be the other, edited: below half its size git calls no file a renamed one."""
    return 2 * min(size, other) >= max(size, other)


@dataclass
class _Clock:
    seconds_left: float

    @contextmanager
    def take(self, n_waiting: int = 1) -> Iterator[float]:
        started = time.monotonic()
        try:
            yield self.seconds_left / n_waiting
        finally:
            self.seconds_left = max(0.0, self.seconds_left - (time.monotonic() - started))


class LargeFileBudget:
    """`MAX_LARGE_TEXT_BYTES`, `LARGE_TEXT_SECONDS` and `COMPARE_SECONDS` for the whole run: a repository inside another takes
    from what the outer one left."""

    def __init__(self, place: str = "", outer: LargeFileBudget | None = None) -> None:
        self._place = place
        #: Repository -> what it compares: in all, and of that what may give way to another's edits (``choose``'s ``last``).
        self._taken: dict[str, tuple[int, int]] = outer._taken if outer is not None else {}
        self._clock = outer._clock if outer is not None else _Clock(LARGE_TEXT_SECONDS)
        self._compare_clock = outer._compare_clock if outer is not None else _Clock(COMPARE_SECONDS)

    def choose(self, sizes: dict[str, int], *last: Collection[str]) -> list[str]:
        """Which of this repository's files to compare, in place of those chosen before: the smallest first, and each of
        ``last`` after all others, in turn, and after every repository's others."""
        others = [taken for place, taken in self._taken.items() if place != self._place]
        chosen, own, own_last = [], 0, 0
        for path, size in sorted(sizes.items(), key=lambda item: (*(item[0] in paths for paths in last), item[1], item[0])):
            is_last = any(path in paths for paths in last)
            if own + size + sum(taken - (0 if is_last else late) for taken, late in others) <= MAX_LARGE_TEXT_BYTES:
                chosen.append(path)
                own += size
                own_last += size if is_last else 0
        self._taken[self._place] = (own, own_last)
        return chosen

    def take_time(self, n_waiting: int) -> AbstractContextManager[float]:
        """The seconds the next of ``n_waiting`` files may take: an even share of what is left, so one never costs all."""
        return self._clock.take(n_waiting)

    def take_compare_time(self) -> AbstractContextManager[float]:
        """The seconds the next file may take to be compared with what git has: all that is left."""
        return self._compare_clock.take()

    def restart_time(self) -> None:
        """Off the run's thread: what is read or built again there is not the start's to pay."""
        self._clock.seconds_left, self._compare_clock.seconds_left = LARGE_TEXT_SECONDS, COMPARE_SECONDS


def describe_file_on_disk(
    root: str, path: str, status: str, not_saved: str, *, is_optional: bool = False
) -> ChangedFile:
    """A file the diff leaves out, listed as it is on disk now."""
    try:
        info = os.lstat(os.path.join(root, path))
    except OSError:
        return ChangedFile(path, status, not_saved=not_saved, is_optional=is_optional)
    modified_at = datetime.fromtimestamp(info.st_mtime, timezone.utc).isoformat(timespec="seconds")
    return ChangedFile(
        path, status, size_bytes=info.st_size, modified_at=modified_at, not_saved=not_saved, is_optional=is_optional
    )


def describe_missing(files: list[ChangedFile]) -> str:
    """The state's reason: the first files left out, each with why, and how many more."""
    return describe_files_left_out([file.to_record() for file in files])
