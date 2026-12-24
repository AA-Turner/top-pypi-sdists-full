"""Files somebody named: `include=`, and what the launch command names or the process imported that the snapshot does
not hold."""

from __future__ import annotations

import glob
import os
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from ......foundation.safe_warn import safe_warn
from ......generated.code_state import CHANGED_AFTER_START
from ...code import SKIP_GENERATED_DIRS, SnapshotError, is_inside_tree
from ..changed_file import ADDED, IGNORED_BY_GIT, MAX_FILE_BYTES, OUTSIDE_FOLDER, ChangedFile, describe_file_on_disk
from ..file_rules import NOT_SAVED_WORDS, FileRules
from ..repository import GitUnreadable, RepositoryReader
from .file_kinds import is_code_file, is_code_or_config
from .index_writer import join_nul
from .late import LateFiles
from .launch_tree import LaunchTree
from .made_files import MadeFolders, is_generated_file

BEHIND_LINK = "behind a link to another folder"
_MAX_COMMAND_WORDS = 500
#: git compares every path of the repository with each one it is asked about: past this many, all are listed once.
_MAX_ASKED_PATHS = 50


class ReadRepository(Protocol):
    """One repository of the snapshot, as these functions need it."""

    reader: RepositoryReader
    #: From the outer repository's root (`""`: the outer one).
    path: str
    tree: LaunchTree
    rules: FileRules


@dataclass(frozen=True)
class _NamedFile:
    owner: ReadRepository
    #: From the owner's root.
    path: str
    #: The command names it, and it may have been there at the start.
    is_gone: bool


def list_included(cwd: str, include: Sequence[str], root: str) -> tuple[list[str], list[ChangedFile]]:
    """The files ``include`` names, git-ignored ones too, from the repository's ``root``, and those left out: behind a
    link that leaves ``cwd``. Raises on a pattern that matches nothing or leaves ``cwd``."""
    found: dict[str, None] = {}
    left_out: dict[str, ChangedFile] = {}
    inside, real_root = os.path.join(os.path.realpath(cwd), ""), os.path.realpath(root)
    for pattern in include or ():
        matches = glob.glob(os.path.join(cwd, pattern), recursive=True)
        if not matches:
            raise SnapshotError(f"--include {pattern!r} matched no files under {cwd}")
        for full in (file for match in sorted(matches) for file in _list_files(match)):
            path = os.path.relpath(full, cwd).replace(os.sep, "/")
            if not is_inside_tree(path):
                raise SnapshotError(f"--include {pattern!r} leaves {cwd}: {path}")
            real = _resolve_folder(full)
            if real.startswith(inside):
                found[_get_path_from(real_root, real)] = None  # git follows no link: the file is where it really is
            else:
                shown = _get_path_from(real_root, os.path.join(inside, path))
                left_out[shown] = describe_file_on_disk(root, shown, ADDED, BEHIND_LINK)
                safe_warn.warn(f"probe: --include left out {path}: it sits in a folder linked from outside {cwd}")
    return list(found), list(left_out.values())


def list_unsaved_in_use(
    repositories: Sequence[ReadRepository], cwd: str, argv: Sequence[str], loaded_files: Sequence[str] = (),
    late: LateFiles | None = None,
) -> list[ChangedFile]:  # fmt: skip
    """Files this run uses inside the repository that the snapshot does not hold: those the launch command names
    (`--config local.yaml`, `--config=local.yaml`; D69) and those the process has imported. Ignored by git, kept out by a
    rule, new outside the launch folder, or behind a link. Named, and the code is whole without it: one over 1 MB that is
    no code (data), and an imported one a tool generated. One an installer or a
    library put there is not the run's code, unless the command names a library's code. ``late``: the run began a while ago,
    and one the command names may be gone since. Advice only: git trouble here costs the list alone."""
    outer = os.path.realpath(repositories[0].reader.paths.root)
    owned: list[_NamedFile] = []
    left_out: dict[str, ChangedFile] = {}
    real_cwd, made = os.path.realpath(cwd), repositories[0].tree.made
    gone = dict.fromkeys(_list_gone(argv, real_cwd, late) if late is not None else ())
    commanded = _list_files_in(argv, real_cwd) | gone
    for full in dict.fromkeys([*commanded, *_list_inside(loaded_files, outer, repositories[0].reader.paths.root)]):
        shown = _get_path_from(outer, full)
        if not is_inside_tree(shown) or _is_library_file(made, shown, is_commanded=full in commanded):
            continue
        real = _resolve_folder(full)
        owner = _find_owner(repositories, real)
        if owner is None:
            left_out[shown] = describe_file_on_disk(outer, shown, ADDED, BEHIND_LINK)
        else:
            owned.append(_NamedFile(owner, _get_path_from(os.path.realpath(owner.reader.paths.root), real), full in gone))
    for repository in {id(named.owner): named.owner for named in owned}.values():
        paths = {named.path: named.is_gone for named in owned if named.owner is repository}
        for file in _list_unsaved(repository, paths):
            placed = file.place_in_folder(repository.path) if repository.path else file
            left_out[placed.path] = placed
    asked = {_get_path_from(outer, path) for full in commanded for path in (full, _resolve_folder(full))}
    return [file.make_optional(_is_whole_without(outer, file, is_asked=file.path in asked)) for file in left_out.values()]


def list_used_paths(root: str, argv: Sequence[str], loaded_files: Sequence[str]) -> dict[str, bool]:
    """Paths from ``root`` that the command's words name (True) or the process imported (False). Nothing is looked for on
    disk: the run may be over, and its folder on another machine."""
    real_root = os.path.realpath(root)
    used: dict[str, bool] = {}
    for files, is_commanded in ((_list_named(argv, root), True), (loaded_files, False)):
        for full in files:
            for start, found in ((root, full), (real_root, full), (real_root, _resolve_folder(full))):
                path = _get_path_from(start, found)
                if is_inside_tree(path):
                    used.setdefault(path, is_commanded)
    return used


def is_code_needed(root: str, path: str, size_bytes: int | None, *, is_commanded: bool) -> bool:
    """Whether a run that uses this file cannot be rebuilt without it: `list_unsaved_in_use`'s rules, for one file."""
    if _is_library_file(MadeFolders(root, set), path, is_commanded=is_commanded):
        return False
    return not _is_whole_without(root, ChangedFile(path, ADDED, size_bytes=size_bytes), is_asked=is_commanded)


def _is_library_file(made: MadeFolders, path: str, *, is_commanded: bool) -> bool:
    """Whether an installer or a library put it there; code of a model that the command names is the run's."""
    return made.is_installed(path) or (made.is_downloaded(path) and not (is_commanded and is_code_file(path)))


def _is_whole_without(root: str, file: ChangedFile, *, is_asked: bool) -> bool:
    """Whether the run's code is whole without this file: data, or code a tool writes again (never one the command names)."""
    if not is_code_file(file.path):
        return (file.size_bytes or 0) > MAX_FILE_BYTES
    return not is_asked and is_generated_file(os.path.join(root, file.path))


def _list_inside(files: Sequence[str], real_root: str, root: str) -> list[str]:
    """Those of ``files`` in the repository, from its real root: a process may know the folder by a link's name."""
    found = []
    for file in files:
        start = next((start for start in (root, real_root) if file.startswith(os.path.join(start, ""))), None)
        full = _resolve_folder(file) if start is None else os.path.join(real_root, os.path.relpath(file, start))
        if full.startswith(os.path.join(real_root, "")):
            found.append(full)
    return found


def _list_unsaved(repository: ReadRepository, paths: dict[str, bool]) -> list[ChangedFile]:
    """Those of ``paths`` (which are gone since the start?) git does not track and the snapshot neither holds nor lists as
    missing already."""
    reader, tree = repository.reader, repository.tree
    try:
        where = ["--", *paths] if len(paths) <= _MAX_ASKED_PATHS else []
        held = set(reader.list_paths("ls-files", "-z", "--cached", *where))
        untracked = [path for path in paths if path not in held and path not in tree.new_paths
                     and not (path in tree.left_out and tree.left_out[path].is_missing)]  # fmt: skip
        if not untracked:
            return []
        ignored = reader.run("check-ignore", "-z", "--stdin", stdin=join_nul(untracked), ok=(0, 1), is_literal=False)
    except GitUnreadable:
        return []
    ignored_paths = {os.fsdecode(path) for path in ignored.split(b"\0") if path}
    root, listed = reader.paths.root, []
    for path in untracked:
        if path in tree.late_paths or paths[path]:
            listed.append(describe_file_on_disk(root, path, ADDED, CHANGED_AFTER_START))
        elif path in tree.left_out:  # named like a key, which alone is no reason to warn
            listed.append(tree.left_out[path])
        elif path in ignored_paths or tree.is_outside(path):
            listed.append(describe_file_on_disk(root, path, ADDED, IGNORED_BY_GIT if path in ignored_paths else OUTSIDE_FOLDER))
        elif (stop := repository.rules.find_stop(path, is_tracked=False)) is not None:
            listed.append(describe_file_on_disk(root, path, ADDED, NOT_SAVED_WORDS[stop]))
    return listed


def _list_files_in(argv: Sequence[str], cwd: str) -> dict[str, None]:
    """The files the command's words name, once each."""
    return dict.fromkeys(full for full in _list_named(argv, cwd) if os.path.isfile(full))


def _list_gone(argv: Sequence[str], cwd: str, late: LateFiles) -> list[str]:
    """What the command's words name that is not there now and may have been at the start. Where nobody knows, a word is taken
    for a path only when it reads as code or a config, or is in another folder that is there: most words are none."""
    gone = []
    for full in _list_named(argv, cwd):
        if os.path.lexists(full) or late.was_absent(full):
            continue
        folder, name = os.path.split(full)
        note = late.notes.get(folder)
        is_known = note is not None and name in (note.names or ())
        if is_known or is_code_or_config(name) or (folder != cwd and os.path.isdir(folder)):
            gone.append(full)
    return gone


def _list_named(argv: Sequence[str], cwd: str) -> list[str]:
    """Each word, and what follows its `=`, as a path; most are none."""
    values = (value for word in argv[:_MAX_COMMAND_WORDS] for value in (word, word.partition("=")[2]))
    return [os.path.normpath(os.path.join(cwd, value)) for value in values if value and "\0" not in value]


def _find_owner(repositories: Sequence[ReadRepository], full: str) -> ReadRepository | None:
    """The innermost repository that holds this real path, or None."""
    holding = [found for found in repositories if full.startswith(os.path.join(os.path.realpath(found.reader.paths.root), ""))]
    return max(holding, key=lambda found: len(found.path), default=None)


def _list_files(match: str) -> list[str]:
    """The file ``match`` names, or every file of the folder it names (never a cache, `.git` or an environment)."""
    if os.path.islink(match) or not os.path.isdir(match):
        return [match]
    found = []
    for folder, folders, names in os.walk(match):
        folders[:] = [name for name in folders if name not in SKIP_GENERATED_DIRS]
        found += [os.path.join(folder, name) for name in names]
    return sorted(found)


def _resolve_folder(full: str) -> str:
    """The path with every link on the way followed, the file itself not."""
    return os.path.join(os.path.realpath(os.path.dirname(full)), os.path.basename(full))


def _get_path_from(root: str, full: str) -> str:
    return os.path.relpath(full, root).replace(os.sep, "/")
