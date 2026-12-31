"""Compare the files a run ran with against a commit's, by name and git hash (agent feedback D67)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from .....generated.code_state import DIFFERS, NOT_CHECKED, NOT_PUSHED, OVER_1_MIB, SET_BY_HAND, TRACKED
from ..diff.changed_file import ADDED, MODIFIED, ChangedFile
from ..diff.diff import CodeState
from ..diff.file_rules import GENERATED
from .remote_commit import Answer, CommitFile, NoAnswer, RemoteCommit
from .used_files import UsedFiles

OTHER_CONTENTS = "ran with other contents"
NOT_IN_COMMIT = "not in the commit"
#: The file names one reason holds; the record's `changed_files` has them all.
_MAX_NAMES_CHARS = 120


@dataclass(frozen=True)
class FileCheck:
    """What the comparison found; ``differing`` files are not the commit's."""

    state: CodeState
    differing: list[ChangedFile] = field(default_factory=list)


@dataclass
class _Comparison:
    same: list[str] = field(default_factory=list)
    other: list[str] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    #: In the commit, over 1 MB, so listed with no hash.
    unhashed: list[str] = field(default_factory=list)
    in_submodules: list[str] = field(default_factory=list)


def check_files(
    files: Sequence[dict[str, Any]] | None, is_whole: bool, commit: RemoteCommit, *, is_named_for_run: bool,
    held: Sequence[dict[str, Any]] = (), used: UsedFiles | None = None,
) -> FileCheck:  # fmt: skip
    """``files``: a snapshot's list (`path`, `size_bytes`, `git_sha`), ``held`` what Probe's rules kept off it. A
    file of the commit that did not run is no difference: a copy often leaves some out. One that ``used`` finds is, when
    git ignores it or a rule holds it: the commit is not all the run's code. Only a commit somebody named for
    this very run is taken at their word, when its repository cannot be read from here (D67)."""
    answer = commit.fetch()
    if answer is Answer.MISSING:
        return FileCheck(CodeState(NOT_PUSHED, commit.reason, True))
    if answer is Answer.NO_ACCESS and is_named_for_run:
        return FileCheck(CodeState(SET_BY_HAND, commit.reason, False))
    if answer is not Answer.FOUND:
        return _build_unchecked(commit.reason or "")
    if len(commit.details.commit) == 64:
        return _build_unchecked("a SHA-256 repository is compared only on a machine that has it: use --git FOLDER")
    if not files:
        return _build_unchecked("no file of the run is on record, name its folder with --cwd")
    try:
        return _check_listed(files, is_whole, commit, held, used or UsedFiles("", (), ()))
    except (NoAnswer, OSError) as exc:
        return _build_unchecked(str(exc) if isinstance(exc, NoAnswer) else type(exc).__name__)


def _check_listed(
    files: Sequence[dict[str, Any]], is_whole: bool, commit: RemoteCommit, held: Sequence[dict[str, Any]], used: UsedFiles
) -> FileCheck:
    sizes = {str(file.get("path")): file.get("size_bytes") for file in files}
    found = _compare(files, commit.list_files())
    ignored = commit.find_ignored(found.unknown)
    unknown = [path for path in found.unknown if path not in ignored]
    lfs = commit.read_lfs_sizes([*found.other, *found.unhashed])
    by_size = [path for path in lfs if lfs[path] == sizes[path]]
    other = [path for path in found.other if path not in by_size]
    other += [path for path in found.unhashed if path in lfs and path not in by_size]
    n_unhashed = sum(1 for path in found.unhashed if path not in lfs)
    differing = [*(ChangedFile(path, MODIFIED, size_bytes=sizes[path], not_saved=OTHER_CONTENTS) for path in other),
                 *(ChangedFile(path, ADDED, size_bytes=sizes[path], not_saved=NOT_IN_COMMIT) for path in unknown),
                 *used.list_ignored(sorted(ignored), sizes), *used.list_held(held)]  # fmt: skip
    differing.sort(key=lambda file: file.path)
    if differing:
        is_other_folder = len(unknown) == len(differing) and not (found.same or found.unhashed or lfs)
        reason = "none of its files is in this commit there: check the folder (--path)" if is_other_folder else _describe_files(differing)
        return FileCheck(CodeState(DIFFERS, reason, True), differing)
    if not is_whole:
        return _build_unchecked("the run's file list is cut short, and the files on it match")
    if found.in_submodules:
        n_inner = _count(len(found.in_submodules))
        return _build_unchecked(f"{n_inner} of a submodule not compared, the others match: use --git FOLDER where the repository is")
    left_out = _describe_left_out(len(by_size), n_unhashed, len(ignored), held)
    if not found.same:
        return _build_unchecked("; ".join(["no file could be compared by its contents", *left_out]))
    return FileCheck(CodeState(TRACKED, "; ".join(left_out) or None, True))


def _describe_left_out(n_by_size: int, n_unhashed: int, n_ignored: int, held: Sequence[dict[str, Any]]) -> list[str]:
    """What a match does not vouch for: `not compared: 1 over 1 MiB, 2 ignored by git, 1 folder a tool made`."""
    n_made = sum(1 for entry in held if entry.get("reason") == GENERATED)
    counts = ((n_unhashed, OVER_1_MIB), (n_ignored, "ignored by git"), (len(held) - n_made, "held back"),
              (n_made, f"folder{'' if n_made == 1 else 's'} a tool made"))  # fmt: skip
    named = ", ".join(f"{count:,} {why}" for count, why in counts if count)
    by_size = [f"{n_by_size:,} Git LFS file{'' if n_by_size == 1 else 's'} compared by size only"] if n_by_size else []
    return [*by_size, *([f"not compared: {named}"] if named else [])]


def _compare(files: Sequence[dict[str, Any]], in_commit: dict[str, CommitFile]) -> _Comparison:
    submodules = tuple(f"{path}/" for path, file in in_commit.items() if file.is_submodule)
    out = _Comparison()
    for file in files:
        path, git_sha = str(file.get("path")), file.get("git_sha")
        entry = in_commit.get(path)
        if entry is None:
            (out.in_submodules if submodules and path.startswith(submodules) else out.unknown).append(path)
        elif not git_sha:
            out.unhashed.append(path)
        else:
            (out.same if git_sha == entry.oid else out.other).append(path)
    return out


def _build_unchecked(reason: str) -> FileCheck:
    return FileCheck(CodeState(NOT_CHECKED, reason, False))


def _describe_files(files: Sequence[ChangedFile]) -> str:
    """`3 files: train.py, conf/a.yaml (not in the commit), local.yaml (ignored by git)`."""
    names: list[str] = []
    for file in files:
        name = f"{file.path} ({file.not_saved})" if file.status == ADDED else file.path
        if names and len(", ".join([*names, name])) > _MAX_NAMES_CHARS:
            break
        names.append(name)
    n_more = len(files) - len(names)
    return f"{_count(len(files))}: {', '.join(names)}{f', and {n_more} more' if n_more else ''}"


def _count(count: int) -> str:
    return f"{count:,} file{'' if count == 1 else 's'}"
