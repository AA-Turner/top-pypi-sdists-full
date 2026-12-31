"""LaunchTree: the files as they were at launch, as one git tree in our own object folder (agent feedback D81).

Git's stat check names what differs from the index, so an unchanged file is never read, however large the repository."""

from __future__ import annotations

import os
import stat
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from probe.generated.units import BYTES_PER_MIB

from ......generated.code_state import LFS_FILE, MAX_FILE_BYTES, NOT_COMPARED, OVER_1_MIB
from ..changed_file import (
    ADDED,
    MAX_NAMED_ALIKE,
    MODIFIED,
    NEVER_ADDED,
    NOT_READABLE,
    ChangedFile,
    LargeFileBudget,
    describe_file_on_disk,
    is_binary_file,
)
from ..file_rules import NOT_SAVED_WORDS, SECRET, UNFIT_NAMES, FileRules
from ..repository import RepositoryReader
from .file_kinds import is_code_file, is_code_or_config
from .index_writer import LinkedFolders, add_files, add_large_file, join_nul, remove_files, set_entries, settle_conflicts
from .late import LateChanges, LateFiles
from .large_files import KnownContent, SameFiles, add_moved_files, find_moved_files, find_same_files
from .lfs_file import is_lfs_pointer, read_lfs_content
from .made_files import MadeFolders
from .submodule_files import count_tracked_code, read_head_commit
from .working_files import (
    InnerRepositories,
    StoredFile,
    TrackedFiles,
    list_changed_files,
    list_new_files,
    list_submodules,
    read_index,
    show_hidden_changes,
)

#: New files past either limit are not saved at all: that is a data folder git was never told to ignore.
MAX_NEW_FILES = 20_000
MAX_NEW_BYTES = 200 * BYTES_PER_MIB
#: Fewer new code files than this say nothing about where the code is kept: they travel in the diff.
MIN_NEVER_ADDED = 10
_GITLINK_MODE = "160000"


@dataclass
class LaunchTree:
    """``left_out`` files keep their committed version in the tree."""

    oid: str
    #: The folders of this repository that a tool made: nothing in them is the person's code.
    made: MadeFolders
    #: Where new files are taken from: a folder from the root (`""`: all of it); None, from nowhere.
    new_file_folder: str | None = None
    #: Files in the tree that git does not track: judged by the stricter name rules.
    new_paths: set[str] = field(default_factory=set)
    left_out: dict[str, ChangedFile] = field(default_factory=dict)
    #: Changed and moved text files over 1 MB that are in the tree, as they are listed when their patch is not saved.
    large: dict[str, ChangedFile] = field(default_factory=dict)
    inner: InnerRepositories = field(default_factory=InnerRepositories)
    #: Files the caller named that sit in an inner repository, by it, from its root: that one's to read.
    inner_include: dict[str, list[str]] = field(default_factory=dict)
    #: Files git does not track that may have changed since the start (`LateChanges`): not all are in ``left_out``.
    late_paths: set[str] = field(default_factory=set)
    #: Why the new files are not saved at all, or None.
    too_many: str | None = None
    #: Why this folder's code counts as not in git, or None: then none of its new files is saved.
    not_in_git: str | None = None

    def is_outside(self, path: str) -> bool:
        """Whether a new file here is outside the launch folder (D73)."""
        folder = self.new_file_folder
        return folder is None or (folder != "" and not path.startswith(f"{folder}/"))

    def leave_out(self, root: str, path: str, status: str, reason: str, *, is_optional: bool = False) -> None:
        self.left_out[path] = describe_file_on_disk(root, path, status, reason, is_optional=is_optional)


def build_launch_tree(
    reader: RepositoryReader, rules: FileRules, *, new_file_folder: str | None, include: Iterable[str] = (),
    checkouts: list[str] | None = None, budget: LargeFileBudget, late: LateFiles | None = None,
) -> LaunchTree:  # fmt: skip
    """Read the working files into our index; `write_launch_tree` makes the tree. New files are taken from
    ``new_file_folder`` only (None: from nowhere) and from ``include`` (files the caller named, git-ignored or not): a
    repository at a home folder holds much else (D73). A file that cannot be read is left out and named, alone.
    ``checkouts``: where a copy's submodules are checked out, for it has no `.git` of theirs. ``late``: the run began a
    while ago, and a file changed since is left out."""
    listing, root = read_index(reader), reader.paths.root
    tracked = TrackedFiles(listing)
    tree = LaunchTree("", MadeFolders(root, lambda: tracked.folders), new_file_folder, inner=list_submodules(reader, listing))
    rules.find_made_folder = tree.made.find_top
    show_hidden_changes(reader, listing)
    stored = list_changed_files(reader)
    changed = list(dict.fromkeys([*stored, *tree.inner.replaced]))
    check = _check_late(reader, tree, late, is_copy=checkouts is not None) if late is not None else None
    changed = changed if check is None else check.drop_changed(changed, tracked)
    new, clones = list_new_files(reader, new_file_folder)
    clones = clones if check is None else check.drop_clones(clones)
    tree.inner.clones = [path for path in clones if rules.find_stop(f"{path}/x", is_tracked=False) is None]
    include = _hand_to_inner(tree, include)
    rules.included = frozenset(include)
    known = {*new, *reader.list_paths("ls-files", "-z", "--cached")} if include else set()
    candidates = [*new, *(path for path in include if path not in known)]
    new = [path for path in candidates if _is_name_taken(tree, rules, root, path)]
    if check is not None:
        new = check.drop_new(new)
        check.report_lost(tracked.paths, rules, new_file_folder)
        tree.late_paths = check.new_paths
    new = _drop_never_added(tree, tracked, root, new, rules.included, checkouts)
    links = LinkedFolders(root)
    behind_link = [path for path in changed if links.has_above(path)]
    changed = [path for path in changed if not links.has_above(path)]
    filters = _read_filters(reader, [*changed, *new])
    same = _find_same(reader, {path: stored.get(path) for path in changed}, filters, budget)
    set_entries(reader, {path: (file.new_mode, file.oid) for path in same.same if (file := stored[path]).new_mode != file.mode})
    to_read = [path for path in changed if path not in same.same
               and _should_read(reader, tree, path, MODIFIED, filters.get(path), is_compared=path not in same.not_compared)]  # fmt: skip
    moved = find_moved_files(reader, [path for path in new if path not in filters and _is_large(root, path)], budget)
    to_add = [path for path in new if path not in moved.same
              and _should_read(reader, tree, path, ADDED, filters.get(path), is_moved=path in moved.alike)]  # fmt: skip
    _drop_past_limit(reader, tree, budget)
    to_read, to_add = ([path for path in paths if path not in tree.large and path not in tree.left_out] for paths in (to_read, to_add))
    size = sum(_get_size(root, path) for path in to_add)
    if len(to_add) > MAX_NEW_FILES or size > MAX_NEW_BYTES:
        tree.too_many = f"{len(to_add):,} new files ({size // BYTES_PER_MIB:,} MB) are not in git"
        to_add = []
    remove_files(reader, behind_link)
    for paths, status in ((to_read, MODIFIED), (to_add, ADDED)):
        for path in add_files(reader, paths):
            tree.leave_out(root, path, status, "git could not read it")
    add_moved_files(reader, moved)
    _add_large_files(reader, tree, budget)
    if check is not None:
        for path in check.settle(new):
            tree.large.pop(path, None)
    if tree.left_out:
        settle_conflicts(reader)
    large_new = [path for path, file in tree.large.items() if file.status == ADDED]
    tree.new_paths = {path for path in (*to_add, *moved.same, *large_new) if path not in tree.left_out}
    return tree


def write_launch_tree(reader: RepositoryReader, tree: LaunchTree, late: LateFiles | None = None) -> None:
    """Write the tree, each submodule at the commit its folder is at; one git wrote to after the run began (``late``)
    stays at the commit this repository names."""
    folders = {path: os.path.join(reader.paths.root, path) for path in tree.inner.submodules}
    heads = {path: read_head_commit(folder, late) for path, folder in folders.items()}
    lines = [f"{_GITLINK_MODE} {head}\t{path}\0" for path, head in heads.items() if head]
    if lines:
        reader.run("update-index", "-z", "--index-info", stdin=os.fsencode("".join(lines)))
    tree.oid = reader.run("write-tree", "--missing-ok").decode().strip()


def _check_late(reader: RepositoryReader, tree: LaunchTree, late: LateFiles, *, is_copy: bool) -> LateChanges:
    is_index_known = not is_copy and late.is_index_known(reader.first_index)
    check = LateChanges(reader, late, tree.left_out, inner=tree.inner, made=tree.made, is_index_known=is_index_known)
    check.find_changed_settings()
    return check


def _hand_to_inner(tree: LaunchTree, include: Iterable[str]) -> list[str]:
    """The files named here; one inside an inner repository goes to ``tree.inner_include``."""
    own = []
    for path in include:
        owner = tree.inner.find_owner(path)
        if owner is None:
            own.append(path)
        else:
            tree.inner_include.setdefault(owner, []).append(path.removeprefix(f"{owner}/"))
    return own


def _drop_never_added(
    tree: LaunchTree, tracked: TrackedFiles, root: str, new: list[str], included: frozenset[str], checkouts: list[str] | None
) -> list[str]:
    """``new`` as it is when git has most of the folder's code, its submodules' too. When more code files are new than
    tracked, the code is not in git and Probe is no place to keep it: only files the caller named stay, the rest is named
    and counted."""
    dropped = [path for path in new if path not in included]
    count, folder = sum(1 for path in dropped if is_code_file(path)), tree.new_file_folder or ""
    if count < MIN_NEVER_ADDED or count <= tracked.count_code(folder):
        return new
    if checkouts is None:
        checkouts = [os.path.join(root, path) for path in tree.inner.submodules if not folder or path.startswith(f"{folder}/")]
    inner_counts = [count_tracked_code(checkout) for checkout in checkouts]
    if None in inner_counts or count <= tracked.count_code(folder) + sum(filter(None, inner_counts)):
        return new  # an unknown count proves nothing
    tree.not_in_git = f"{count:,} code files were never added to git"
    for path in sorted(dropped, key=lambda path: not is_code_file(path))[:MAX_NAMED_ALIKE]:
        tree.leave_out(root, path, ADDED, NEVER_ADDED)
    return [path for path in new if path in included]


def _is_name_taken(tree: LaunchTree, rules: FileRules, root: str, path: str) -> bool:
    """Whether a new file's name lets it in. One that may be a key, or that no record can hold, is named; what a rule of
    the person's or a cache keeps out is theirs to know."""
    stop = rules.find_stop(path, is_tracked=False)
    if stop == SECRET or stop in UNFIT_NAMES:
        # "Commit it" is no advice for a `.env`: it is named, and leaves the state alone. `secrets.py` is code.
        tree.leave_out(root, path, ADDED, NOT_SAVED_WORDS[stop], is_optional=stop == SECRET and not is_code_or_config(path))
    return stop is None


def _read_filters(reader: RepositoryReader, paths: list[str]) -> dict[str, str]:
    """The git filter each path goes through (`lfs`, `git-crypt`), for those with one."""
    if not paths:
        return {}
    fields = reader.list_paths("check-attr", "-z", "--stdin", "filter", stdin=join_nul(paths))
    return {path: value for path, value in zip(fields[::3], fields[2::3], strict=True)
            if value not in ("unspecified", "unset", "set")}  # fmt: skip


def _is_large(root: str, path: str) -> bool:
    full = os.path.join(root, path)
    try:
        info = os.lstat(full)  # once a file: a shared disk may take a millisecond to answer
    except OSError:
        return False
    return stat.S_ISREG(info.st_mode) and info.st_size > MAX_FILE_BYTES and os.access(full, os.R_OK)


def _find_same(
    reader: RepositoryReader, changed: Mapping[str, StoredFile | None], filters: Mapping[str, str], budget: LargeFileBudget
) -> SameFiles:
    """Which of the large files whose stat differs from the index hold what it has all the same. Small ones git reads."""
    root = reader.paths.root
    regular = {path: file for path, file in changed.items() if file is not None and file.is_regular and file.new_mode.startswith("100")}
    lfs = [path for path in regular if filters.get(path) == "lfs" and not is_lfs_pointer(os.path.join(root, path), _get_size(root, path))]
    known = {path: content for path in lfs if (content := read_lfs_content(reader, path)) is not None}
    large = {path: file.oid for path, file in regular.items() if path not in known and _is_large(root, path)}
    sizes = reader.read_sizes(large.values())
    known |= {path: KnownContent(oid, sizes[oid]) for path, oid in large.items() if oid in sizes}
    return find_same_files(root, known.items(), budget)


def _should_read(
    reader: RepositoryReader, tree: LaunchTree, path: str, status: str, filter_name: str | None, *, is_compared: bool = True,
    is_moved: bool = False,
) -> bool:  # fmt: skip
    """Whether git may read this file into the tree; one left out is listed on ``tree``. ``is_compared``: it differs from what
    git has, and is not only of the same size. ``is_moved``: it may be a tracked file under a new name."""
    full = os.path.join(reader.paths.root, path)
    try:
        info = os.lstat(full)
    except (FileNotFoundError, NotADirectoryError):
        return status == MODIFIED  # deleted: git takes it out of the tree
    except OSError:
        tree.leave_out(reader.paths.root, path, status, NOT_READABLE)
        return False
    if stat.S_ISLNK(info.st_mode):
        return True
    if stat.S_ISDIR(info.st_mode):
        return status == MODIFIED  # a folder took the file's place
    reason = None
    if not stat.S_ISREG(info.st_mode):
        reason = NOT_READABLE
    elif filter_name == "lfs" and not is_lfs_pointer(full, info.st_size):
        reason = LFS_FILE if is_compared else NOT_COMPARED
    elif not os.access(full, os.R_OK):
        reason = NOT_READABLE
    elif filter_name is not None and filter_name != "lfs" and reader.is_fenced:
        # Unfiltered, its bytes may be the very thing the filter keeps out of git (git-crypt).
        reason = f"needs the git filter {filter_name}"
    elif info.st_size > MAX_FILE_BYTES:
        reason = OVER_1_MIB if is_compared else NOT_COMPARED
        if (status == MODIFIED or is_moved) and not is_binary_file(full):
            tree.large[path] = describe_file_on_disk(reader.paths.root, path, status, reason)
            return True
    if reason is not None:
        tree.leave_out(reader.paths.root, path, status, reason)
    return reason is None


def _drop_past_limit(reader: RepositoryReader, tree: LaunchTree, budget: LargeFileBudget) -> None:
    """An edit goes before a new file, which only may be a tracked one under another name."""
    marked = reader.list_marked_binary(tree.large)
    sizes = {path: file.size_bytes or 0 for path, file in tree.large.items() if path not in marked}
    past = tree.large.keys() - budget.choose(sizes, {path for path, file in tree.large.items() if file.status == ADDED})
    tree.left_out |= {path: tree.large.pop(path) for path in past}


def _add_large_files(reader: RepositoryReader, tree: LaunchTree, budget: LargeFileBudget) -> None:
    """After all else: one that takes too long is named, as one past the limit is."""
    for n_done, path in enumerate(list(tree.large)):
        with budget.take_time(len(tree.large) - n_done) as seconds:
            is_added = add_large_file(reader, path, timeout=seconds)
        if not is_added:
            tree.left_out[path] = tree.large[path]
    tree.large = {path: file for path, file in tree.large.items() if path not in tree.left_out}


def _get_size(root: str, path: str) -> int:
    try:
        return os.lstat(os.path.join(root, path)).st_size
    except OSError:  # gone since git listed it
        return 0
