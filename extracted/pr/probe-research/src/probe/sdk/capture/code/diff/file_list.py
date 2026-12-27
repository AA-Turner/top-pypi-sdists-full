"""The files of a folder git does not track: names, sizes and git hashes, never contents (agent feedback D67)."""

from __future__ import annotations

import hashlib
import os
from collections.abc import Callable, Iterator
from typing import Any

from .....generated.code_state import MAX_FILE_BYTES
from ..code import SKIP_DIRS, SKIP_SECRET_DIRS, is_tagged_cache_dir
from .file_rules import GENERATED, SECRET, FileRules
from .launch_tree import is_environment

#: A folder with more is somebody's whole workspace: the list stops there and says so.
MAX_LISTED_FILES = 20_000
#: An environment by its mark alone: people also give their code these names.
_MARKED_ENVIRONMENTS = frozenset({"env", "venv", "virtualenv"})
#: Never code, and one in every folder: left out without a word.
_BOOKKEEPING = frozenset({".git", ".hg", ".svn", "__pycache__"})


def list_folder_files(
    root: str, rules: FileRules, *, should_stop: Callable[[], bool] = lambda: False
) -> tuple[list[dict[str, Any]], bool]:
    """`(files, is it all of them)`. A file over 1 MB, or one that cannot be read, has no `git_sha`: the hash git
    would give its bytes, which a commit found later can be compared with."""
    files: list[dict[str, Any]] = []
    for path, size in _walk_files(root, rules):
        if should_stop() or len(files) >= MAX_LISTED_FILES:
            return files, False
        git_sha = _hash_as_git(os.path.join(root, path)) if size <= MAX_FILE_BYTES else None
        files.append({"path": path, "size_bytes": size, **({"git_sha": git_sha} if git_sha else {})})
    return files, True


def _walk_files(root: str, rules: FileRules) -> Iterator[tuple[str, int]]:
    for folder, folder_names, names in os.walk(root):
        relative = os.path.relpath(folder, root).replace(os.sep, "/")
        prefix = "" if relative == "." else f"{relative}/"
        folder_names[:] = [
            name for name in sorted(folder_names)  # before the check: it lists what it skips
            if name not in _BOOKKEEPING and not _is_skipped(rules, root, prefix + name)
            and rules.find_stop(f"{prefix}{name}/x", is_tracked=False) is None
        ]  # fmt: skip
        for name in sorted(names):
            full = os.path.join(folder, name)
            if rules.find_stop(prefix + name, is_tracked=False) is not None:
                continue
            try:
                info = os.lstat(full)
            except OSError:
                continue
            if os.path.isfile(full) or os.path.islink(full):
                yield prefix + name, info.st_size


def _is_skipped(rules: FileRules, root: str, path: str) -> bool:
    """Whether nobody looks into this folder; ``rules`` then names it, so that a comparison can count it."""
    name, full = path.rpartition("/")[2], os.path.join(root, path)
    if name in SKIP_SECRET_DIRS:
        rules.skip_folder(path, SECRET)
    elif name in SKIP_DIRS - _MARKED_ENVIRONMENTS or is_environment(full) or is_tagged_cache_dir(full):
        rules.skip_folder(path, GENERATED)
    else:
        return False
    return True


def _hash_as_git(full: str) -> str | None:
    """`git hash-object`, with no git: this folder may be on a machine that has none."""
    try:
        if os.path.islink(full):
            data = os.fsencode(os.readlink(full))
        else:
            with open(full, "rb") as fh:
                data = fh.read(MAX_FILE_BYTES + 1)
    except OSError:
        return None
    digest = hashlib.sha1(b"blob %d\0" % len(data), usedforsecurity=False)
    digest.update(data)
    return digest.hexdigest()
