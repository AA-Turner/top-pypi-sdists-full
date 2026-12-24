"""What git says of the working files: which changed, which are new, and which repositories sit inside."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import cached_property

from ..repository import TIMEOUT, GitUnreadable, RepositoryReader
from .file_kinds import is_code_file
from .index_writer import join_nul

#: The files HEAD has that are not on disk, or not in the index.
_GONE = ("diff-index", "--raw", "-z", "--no-renames", "--diff-filter=D", "--ignore-submodules=all", "HEAD")
_CHANGED = ("diff-files", "--raw", "-z", "--no-renames", "--ignore-submodules=all")
#: Lines of `ls-files -v --stage`: `H 100644 <oid> 0<TAB>path`, a lowercase flag for assume-unchanged, `S` skip-worktree.
_HIDDEN = re.compile(rb"(?:^|(?<=\0))([a-zS]) [0-7]{6} [0-9a-f]+ \d\t([^\0]+)")
_SUBMODULE = re.compile(rb"(?:^|(?<=\0))[A-Za-z] 160000 [0-9a-f]+ \d\t([^\0]+)")
_NO_OID = re.compile(r"^0+$")
#: An index time no file is as new as.
_FAR_FUTURE = 2**32 - 2


@dataclass(frozen=True)
class StoredFile:
    """A file as the index or HEAD has it, and its mode on disk now (`000000`: gone)."""

    mode: str
    oid: str
    new_mode: str

    @property
    def is_regular(self) -> bool:
        return self.mode.startswith("100")


@dataclass
class InnerRepositories:
    """Repositories inside this one, each with a commit and diff of its own (D69)."""

    #: Checked-out submodules. One never checked out gave the code that ran no file.
    submodules: list[str] = field(default_factory=list)
    #: Clones this repository does not track.
    clones: list[str] = field(default_factory=list)
    #: Submodule folders holding files but no `.git`: nothing says which commit they are.
    without_git: list[str] = field(default_factory=list)
    #: Submodules whose folder is now a file, or a link to no folder with files: this repository's own change.
    replaced: list[str] = field(default_factory=list)
    #: Submodules with nothing on disk.
    absent: list[str] = field(default_factory=list)

    def find_owner(self, path: str) -> str | None:
        """The inner repository ``path`` is in, or None."""
        return next((inner for inner in (*self.submodules, *self.clones) if path.startswith(f"{inner}/")), None)


def read_index(reader: RepositoryReader) -> bytes:
    """Every tracked file with its flag and mode, in one listing for the two readers below."""
    return reader.run("ls-files", "-z", "-v", "--stage")


def show_hidden_changes(reader: RepositoryReader, listing: bytes) -> None:
    """Clear, in our copy of the index, the two flags that tell git to look away from a file. `skip-worktree` stays on a
    file that is not on disk: a sparse checkout never wrote it."""
    assumed, skipped = [], []
    for match in _HIDDEN.finditer(listing):
        tag, path = match.group(1), os.fsdecode(match.group(2))
        if tag.islower():
            assumed.append(path)
        if tag in b"Ss" and os.path.lexists(os.path.join(reader.paths.root, path)):
            skipped.append(path)
    for flag, paths in (("--no-assume-unchanged", assumed), ("--no-skip-worktree", skipped)):
        if paths:
            reader.run("update-index", flag, "-z", "--stdin", stdin=join_nul(paths))


def list_changed_files(reader: RepositoryReader) -> dict[str, StoredFile | None]:
    """Tracked files whose stat differs from the index, deleted and conflicted ones included. None: a conflict, or what
    the index has was not asked."""
    recent: list[str] = []
    try:
        fields = reader.list_paths(*_CHANGED)
    except GitUnreadable as exc:
        if str(exc) == TIMEOUT:
            raise
        # git reads a file edited in the index's own second, and one that shrinks meanwhile kills it: take every such
        # file as changed, and move the index's time so git reads none.
        written_at = int(os.stat(reader.index).st_mtime)
        recent = [path for path in reader.list_paths("ls-files", "-z", "--cached") if _is_newer(reader, path, written_at)]
        os.utime(reader.index, (_FAR_FUTURE, _FAR_FUTURE))
        fields = reader.list_paths(*_CHANGED)
    found: dict[str, StoredFile | None] = {}
    for path, stored in _read_raw(fields):
        found[path] = None if path in found or _NO_OID.match(stored.oid) else stored  # a conflict is listed twice
    return {**dict.fromkeys(recent), **found}


def list_gone_files(reader: RepositoryReader) -> list[StoredFile]:
    """The files the last commit has and the working folder no longer does: what a moved file may have been."""
    if not reader.read_text("rev-parse", "--verify", "-q", "HEAD"):
        return []
    return [stored for _, stored in _read_raw(reader.list_paths(*_GONE)) if stored.is_regular]


def _read_raw(fields: list[str]) -> Iterator[tuple[str, StoredFile]]:
    """`:<mode> <mode on disk> <oid> <oid on disk> <status>`, then the path."""
    for entry, path in zip(fields[::2], fields[1::2], strict=True):
        mode, new_mode, oid, *_ = entry.removeprefix(":").split(" ")
        yield path, StoredFile(mode, oid, new_mode)


def list_new_files(reader: RepositoryReader, folder: str | None) -> tuple[list[str], list[str]]:
    """Files under ``folder`` git does not track or ignore, and the clones among them; none when it is None."""
    if folder is None:
        return [], []
    where = ["--", folder] if folder else []
    found = reader.list_paths("ls-files", "-z", "--others", "--exclude-standard", *where)
    return [path for path in found if not path.endswith("/")], [path.rstrip("/") for path in found if path.endswith("/")]


def list_submodules(reader: RepositoryReader, listing: bytes) -> InnerRepositories:
    inner = InnerRepositories()
    for path in dict.fromkeys(os.fsdecode(match.group(1)) for match in _SUBMODULE.finditer(listing)):
        full = os.path.join(reader.paths.root, path)
        if os.path.lexists(os.path.join(full, ".git")):
            inner.submodules.append(path)
        elif _has_entries(full):
            inner.without_git.append(path)
        elif os.path.lexists(full) and (os.path.islink(full) or not os.path.isdir(full)):
            inner.replaced.append(path)
        else:
            inner.absent.append(path)
    return inner


class TrackedFiles:
    """What git tracks, from one listing of the index; nothing is read out of it before somebody asks."""

    def __init__(self, listing: bytes) -> None:
        self._listing = listing

    @cached_property
    def paths(self) -> set[str]:
        return {os.fsdecode(entry.partition(b"\t")[2]) for entry in self._listing.split(b"\0") if entry}

    @cached_property
    def folders(self) -> set[str]:
        """The folders that hold a tracked file at any depth. A `.gitkeep` or `.gitignore` only keeps a folder there."""
        found: set[str] = set()
        for path in self.paths:
            folder, _, name = path.rpartition("/")
            while folder and folder not in found and not name.startswith("."):
                found.add(folder)
                folder = folder.rpartition("/")[0]
        return found

    def count_code(self, folder: str) -> int:
        """Code files under ``folder`` (`""`: anywhere)."""
        prefix = f"{folder}/" if folder else ""
        return sum(1 for path in self.paths if path.startswith(prefix) and is_code_file(path))


def _is_newer(reader: RepositoryReader, path: str, written_at: int) -> bool:
    try:
        return os.lstat(os.path.join(reader.paths.root, path)).st_mtime >= written_at
    except OSError:
        return False


def _has_entries(folder: str) -> bool:
    try:
        with os.scandir(folder) as entries:
            return any(True for _ in entries)
    except OSError:
        return False
