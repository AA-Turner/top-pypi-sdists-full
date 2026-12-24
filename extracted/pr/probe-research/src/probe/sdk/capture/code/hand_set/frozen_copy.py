"""FrozenCopySnapshot: a run's code when its folder is a copy of a repository on this machine (agent feedback D66 a).

The copy's files against the repository's last pushed commit, so the diff is what ran even once the repository moved
on. A file the copy lacks was left out of it, never deleted: it keeps the commit's version and is listed."""

from __future__ import annotations

import os
import re
import time
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from typing import Any

from .....generated.code_state import TRACKED
from ..code import SnapshotError
from ..diff.changed_file import MODIFIED, ChangedFile
from ..diff.captured_repository import CapturedRepository
from ..diff.diff import CaptureOptions, CodeSnapshot, CodeState
from ..diff.file_rules import FileRules
from ..diff.launch_tree import LateFiles, LaunchTree, MadeFolders, build_launch_tree, list_included
from ..diff.pushed_base import PushedBase
from ..diff.repository import GitUnreadable, RepositoryReader, open_repository
from ..diff.repository_diff import mark_folder

NOT_IN_COPY = "not in the copy"
#: Files left out of the copy that the record names; past it one line says how many more.
_MAX_LISTED_MISSING = 200
_CHECK_SECONDS = 10.0
_ENTRY = re.compile(rb"(\d{6}) ([0-9a-f]+) \d\t(.+)", re.S)
_GITLINK_MODE = "160000"


@dataclass
class _CopiedFiles:
    """What was read from the copy, by path from the repository's root."""

    #: path -> (mode, object id)
    entries: dict[str, tuple[str, str]] = field(default_factory=dict)
    new_paths: set[str] = field(default_factory=set)
    left_out: dict[str, ChangedFile] = field(default_factory=dict)
    large: dict[str, ChangedFile] = field(default_factory=dict)
    too_many: str | None = None
    not_in_git: str | None = None


@dataclass(frozen=True)
class _CopyRead:
    """The copy's own files of one repository: a `ReadRepository`, its ``path`` from the copy's root."""

    reader: RepositoryReader
    path: str
    tree: LaunchTree
    rules: FileRules


class _CopiedRepository(CapturedRepository):
    """One repository, its files read from the copy. Each base gets its own tree: what the copy lacks is that base's."""

    def __init__(
        self, reader: RepositoryReader, path: str, ignore: Any, parent: _CopiedRepository | None, *,
        copy_folder: str, path_in_copy: str, folder: str, start: str | None,
    ) -> None:  # fmt: skip
        super().__init__(reader, path, ignore, parent)
        self.copy_folder = copy_folder
        self.folder = folder
        if start is not None:
            self.head = reader.read_text("rev-parse", "--verify", "-q", f"{start}^{{commit}}") or None
        self.branch = None  # the repository's own, not the copy's
        self.copied = _CopiedFiles()
        self.missing: list[str] = []
        #: The submodules the copy holds files of, and repositories in it that this one does not track.
        self.submodules: list[str] = []
        self.inner_clones: list[str] = []
        self._is_start_named = start is not None
        #: The files the caller named inside each submodule the copy holds, from that one's root.
        self._inner_include: dict[str, list[str]] = {}
        self._copy = reader.open_at(copy_folder)
        self._read = _CopyRead(self._copy, path_in_copy, LaunchTree("", MadeFolders(copy_folder, set), ""), self._build_copy_rules())

    def _build_copy_rules(self) -> FileRules:
        return FileRules(
            self.copy_folder, ignore=self._ignore, allow_list=self._allow_list, is_keeping=self._holds.why is not None
        )

    @property
    def files_read(self) -> _CopyRead:
        return self._read

    def read_changes(self, *, new_file_folder: str | None = "", include: Iterable[str] = ()) -> None:
        """The diff from the base to the copy's files, every new one too: all of the copy is the launch folder."""
        if self.base.commit is not None and not self.tree.oid:
            self._read_files(list(include), self.base.commit)
        self._use_base(self.base)

    def start_over(self, deadline: float, late: LateFiles) -> CapturedRepository:
        again = super().start_over(deadline, late)
        self._copy.deadline = deadline
        if not self.tree.oid:
            again.copied, again._inner_include = _CopiedFiles(), {}
            again._read = replace(self._read, rules=self._build_copy_rules())
        return again

    def _read_files(self, include: list[str], base: str) -> None:
        """Read the copy's files as git would; what is new in them goes to this repository's objects."""
        copy, tree = self._copy, f"{base}:{self.folder}" if self.folder else base
        copy.run("-c", "core.sparseCheckout=false", "read-tree", tree)
        absent = [path for path in copy.list_paths("ls-files", "-z") if not os.path.lexists(os.path.join(copy.paths.root, path))]
        if absent:  # git then keeps the commit's version, and still follows a `.gitignore` the copy left out
            copy.run("update-index", "-z", "--skip-worktree", "--stdin", stdin=_join_nul(absent))
        copy.run("update-index", "-q", "--refresh", ok=(0, 1))
        submodules = [path for path in _list_submodules(copy) if _has_files(os.path.join(copy.paths.root, path))]
        own = self._hand_to_submodules(submodules, include)
        checkouts = [os.path.join(self.reader.paths.root, self.place_path(path)) for path in submodules]
        checkouts = [checkout for checkout in checkouts if os.path.lexists(os.path.join(checkout, ".git"))]
        read = build_launch_tree(copy, self._read.rules, new_file_folder="", include=own, checkouts=checkouts,
                                 budget=self.budget, late=self.late)  # fmt: skip
        self._read = replace(self._read, tree=read)
        absent_paths = {*absent, *read.left_out}
        for entry in copy.run("ls-files", "-z", "--stage").split(b"\0"):
            match = _ENTRY.fullmatch(entry)
            if match is None:
                continue
            mode, oid, path = match.group(1).decode(), match.group(2).decode(), os.fsdecode(match.group(3))
            if mode != _GITLINK_MODE and path not in absent_paths:
                self.copied.entries[self.place_path(path)] = (mode, oid)
        self.copied.new_paths = {self.place_path(path) for path in read.new_paths}
        self.copied.left_out, self.copied.large = (
            {self.place_path(path): replace(file, path=self.place_path(path)) for path, file in files.items()}
            for files in (read.left_out, read.large))  # fmt: skip
        self.copied.too_many, self.copied.not_in_git = read.too_many, read.not_in_git
        self.submodules = [self.place_path(path) for path in submodules]
        self.inner_clones = [self.place_path(path) for path in read.inner.clones]

    def _hand_to_submodules(self, submodules: list[str], include: list[str]) -> list[str]:
        """The files named here; one inside a submodule goes to ``_inner_include``."""
        own = []
        for path in include:
            owner = next((inner for inner in submodules if path.startswith(f"{inner}/")), None)
            if owner is None:
                own.append(path)
            else:
                self._inner_include.setdefault(self.place_path(owner), []).append(path.removeprefix(f"{owner}/"))
        return own

    def _use_base(self, base: PushedBase) -> None:
        is_tree_missing = not self.tree.oid or self.base is None or self.base.commit != base.commit
        if self.unread is None and base.commit is not None and is_tree_missing:
            self.tree = self._build_tree(base.commit)
        super()._use_base(base)

    def place_path(self, path: str) -> str:
        return f"{self.folder}/{path}" if self.folder else path

    def _build_tree(self, base: str) -> LaunchTree:
        """The commit with the copy's files over it. A file with the commit's contents keeps the commit's mode: a copy
        often loses the executable bit."""
        reader, copied = self.reader, self.copied
        theirs = {}
        for entry in reader.run("ls-tree", "-r", "-z", "--full-tree", base).split(b"\0"):
            fields, _, path = entry.partition(b"\t")
            if path:
                mode, _, oid = fields.decode().split()
                theirs[os.fsdecode(path)] = (mode, oid)
        prefix = f"{self.folder}/" if self.folder else ""
        self.missing = [path for path, (mode, _) in theirs.items()
                        if path.startswith(prefix) and mode != _GITLINK_MODE
                        and path not in copied.entries and path not in copied.left_out]  # fmt: skip
        lines = [f"{mode} {oid}\t{path}\0" for path, (mode, oid) in copied.entries.items()
                 if theirs.get(path, ("", ""))[1] != oid]  # fmt: skip
        reader.run("-c", "core.sparseCheckout=false", "read-tree", base)
        if lines:
            reader.run("update-index", "-z", "--replace", "--index-info", stdin=os.fsencode("".join(lines)))
        oid = reader.run("write-tree", "--missing-ok").decode().strip()
        new_paths = copied.new_paths - theirs.keys()
        return LaunchTree(oid, self.tree.made, new_paths=new_paths, left_out=copied.left_out, large=copied.large,
                          inner_include=self._inner_include, too_many=copied.too_many, not_in_git=copied.not_in_git)  # fmt: skip

    def list_changed_files(self) -> list[ChangedFile]:
        listed = [ChangedFile(path, MODIFIED, not_saved=NOT_IN_COPY, is_optional=True) for path in self.missing[:_MAX_LISTED_MISSING]]
        return [*super().list_changed_files(), *(file.place_in_folder(self.path) if self.path else file for file in listed)]

    def list_held(self) -> list[dict[str, Any]]:
        held = self._read.rules.report()[0]
        for folder in filter(None, (self.folder, self.path)):
            held = mark_folder(held, folder)
        return [*super().list_held(), *held]

    def list_names(self) -> list[str]:
        return list(self.copied.entries)

    def build_record(self) -> dict[str, Any]:
        """Without the commit the repository is at today, which the copy may never have seen."""
        return {**super().build_record(), **({} if self._is_start_named else {"head": None})}

    def close(self) -> None:
        self._copy.close()
        super().close()


class FrozenCopySnapshot(CodeSnapshot):
    """``git``: the repository, or the folder of it, this one is a copy of. ``commit``: what it was copied from, when
    known; else the repository's newest pushed commit."""

    is_set_by_hand = True

    def __init__(self, folder: str, options: CaptureOptions, git: str, commit: str | None) -> None:
        super().__init__(folder, options)
        self._git, self._commit = git, commit
        self._no_repository = f"not checked out in {git}"

    def _decide_state(self) -> CodeState:
        """Says how many files of the commit the copy lacks: the code is still tracked."""
        state = super()._decide_state()
        n_missing = sum(len(repository.missing) for repository in self.repositories)
        if state.state != TRACKED or not n_missing:
            return state
        missing = f"{n_missing:,} of the commit's files are not in the copy"
        return replace(state, reason="; ".join(filter(None, [missing, state.reason])))

    def _open_first(self, deadline: float) -> CapturedRepository:
        source = open_repository(self._git, deadline=deadline, is_fenced=self._options.is_fenced)
        if source is None:
            raise SnapshotError(f"{self._git} is not in a git repository")
        try:
            return _CopiedRepository(source, "", self._options.ignore, None, copy_folder=self.root, path_in_copy="",
                                     folder=source.paths.folder, start=self._commit)  # fmt: skip
        except BaseException:
            source.close()
            raise

    def _read_first(self, first: _CopiedRepository) -> bool:
        if self._commit is not None and first.head is None:
            raise SnapshotError(f"{self._git} does not have the commit {self._commit}")
        include, left_out = list_included(self.root, self._options.include, self.root)
        self._extra_files = [file.place_in_folder(first.folder) if first.folder else file for file in left_out]
        first.find_base()
        first.read_changes(include=include)
        if first.head is not None and not first.submodules and first.copied.entries.keys() <= first.tree.new_paths:
            raise SnapshotError(f"no file of {self.root} is in {self._git}: name the copy with --cwd, and the folder it was "
                                "copied from with --git")  # fmt: skip
        return True

    def _list_inner(self, repository: _CopiedRepository) -> list[tuple[CapturedRepository, str, bool]]:
        """Each submodule is read from its checkout in the repository; a clone in the copy is in none."""
        for clone in repository.inner_clones:
            self._unreadable["/".join(filter(None, (repository.path, clone)))] = "a git repository of its own inside the copy"
        return [(repository, path, repository.reader.is_fenced) for path in repository.submodules]

    def _build_inner(self, outer: _CopiedRepository, reader: RepositoryReader, path: str, place: str) -> CapturedRepository:
        """At the commit the outer one names, whatever is checked out."""
        listed = outer.reader.read_text("rev-parse", "--verify", "-q", f"{outer.base.commit if outer.base else None}:{path}")
        if not listed or reader.read_text("cat-file", "-t", listed) != "commit":
            raise GitUnreadable("its checkout does not have the commit the repository names")
        inside = path.removeprefix(f"{outer.folder}/") if outer.folder else path
        return _CopiedRepository(
            reader, place, self._options.ignore, outer, copy_folder=os.path.join(outer.copy_folder, inside),
            path_in_copy="/".join(filter(None, (outer.files_read.path, inside))), folder="", start=listed,
        )  # fmt: skip


def check_repository(git: str) -> None:
    """`SnapshotError` unless ``git`` is a folder of a git repository. Reads no config, so it is safe to call anywhere."""
    if not os.path.isdir(git):
        raise SnapshotError(f"{git} is not a directory")
    repository = open_repository(git, deadline=time.monotonic() + _CHECK_SECONDS, is_fenced=True)
    if repository is None:
        raise SnapshotError(f"{git} is not in a git repository")
    repository.close()


def capture_frozen_copy(cwd: str | None, options: CaptureOptions, git: str, commit: str | None) -> FrozenCopySnapshot:
    """No network. The caller closes it."""
    folder, git = os.path.abspath(cwd or os.getcwd()), os.path.abspath(git)
    for path in (folder, git):
        if not os.path.isdir(path):
            raise SnapshotError(f"{path} is not a directory")
    snapshot = FrozenCopySnapshot(folder, options, git, commit)
    snapshot.capture()
    return snapshot


def _has_files(folder: str) -> bool:
    try:
        return os.path.isdir(folder) and any(os.scandir(folder))
    except OSError:
        return False


def _list_submodules(copy: RepositoryReader) -> list[str]:
    entries = (_ENTRY.fullmatch(entry) for entry in copy.run("ls-files", "-z", "--stage").split(b"\0"))
    return [os.fsdecode(match.group(3)) for match in entries if match is not None and match.group(1).decode() == _GITLINK_MODE]


def _join_nul(paths: list[str]) -> bytes:
    return b"".join(os.fsencode(path) + b"\0" for path in paths)
