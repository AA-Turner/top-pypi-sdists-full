"""The line endings ``write_file`` and ``edit`` write.

Both tools read ``\\n``, ``\\r\\n`` and ``\\r`` as line breaks. ``write_file``
writes a file with the dominant line ending of the file it replaces, and
``edit`` only rewrites the passages it replaces (:func:`replace_passages`).
A new file, or one without a line break, gets :func:`new_file_newline`. The
module uses only the Python standard library, like the rest of the bundle.
"""

import os
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from .text_encodings import shown, with_escaped_bytes

MAX_NEWLINE_SNIFF_BYTES = 1_024 * 1_024
_SNIFF_CHUNK_BYTES = 4_096
# Bounds on choosing a new file's line ending, so a write stays cheap in a
# large repository.
_GIT_ATTRIBUTE_TIMEOUT_SECONDS = 5
_GIT_EOL_NEWLINES = {"crlf": "\r\n", "lf": "\n"}
_MAX_NEIGHBOR_ENTRIES = 2_000
_MAX_NEIGHBOR_FILES = 8
_MAX_NEIGHBOR_PARENTS = 3
_LINE_ENDING = re.compile(r"\r\n|\n|\r")


def dominant_newline(text: str) -> str | None:
    """The line ending ``text`` uses most, or None when it has none.

    A tie goes to ``\\r\\n`` first, then ``\\n``.
    """
    crlf = text.count("\r\n")
    counts = {
        "\r\n": crlf,
        "\n": text.count("\n") - crlf,
        "\r": text.count("\r") - crlf,
    }
    dominant = max(counts, key=counts.__getitem__)
    return dominant if counts[dominant] > 0 else None


def file_newline(path: Path, *, limit: int = MAX_NEWLINE_SNIFF_BYTES) -> str | None:
    """The dominant line ending of the start of the file at ``path``, if any."""
    try:
        with path.open("rb") as handle:
            return sniff_newline(handle.read, limit=limit)
    except OSError:
        return None


def sniff_newline(
    read: Callable[[int], bytes], *, limit: int = MAX_NEWLINE_SNIFF_BYTES
) -> str | None:
    """The dominant line ending of the start of the file that ``read`` reads.

    Reads the whole file, or its first ``limit`` bytes, so line endings past
    the first ones still count.
    """
    prefix = read(limit)
    truncated = len(prefix) == limit
    if truncated:
        # Up to one more code unit, so a CRLF the boundary splits is read whole
        # in any encoding.
        prefix += read(4)
    text = prefix.decode(_encoding_from_bom(prefix), errors="ignore")
    if truncated:
        # A CR the extended read still ends on may be half of a CRLF.
        text = text.removesuffix("\r")
    return dominant_newline(text)


def to_lf(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def from_lf(text: str, newline: str) -> str:
    return text if newline == "\n" else text.replace("\n", newline)


def edit_strings_to_lf(old: str, new: str) -> tuple[str, str]:
    """:func:`to_lf` for an edit's old and new text.

    A trailing lone CR is the first half of a CRLF copied from a ``read_file``
    line. On ``old`` it becomes LF, so the text still only matches at the end
    of a line, and ``new`` then ends with LF too, so the replacement keeps that
    line break. On ``new`` alone it is dropped, unless ``old`` ends a line.
    """
    old_ends_with_cr = old.endswith("\r")
    old = to_lf(old)
    if not old.endswith("\n"):
        new = new.removesuffix("\r")
    new = to_lf(new)
    if old_ends_with_cr and not new.endswith("\n"):
        new += "\n"
    return old, new


def replace_passages(
    original: str, old: str, new: str, count: int, default_newline: str
) -> tuple[str, list[tuple[str, str]]]:
    """Replace the first ``count`` matches of ``old`` in ``original``, leaving
    every other byte as it was.

    ``old`` and ``new`` use ``\\n`` line breaks, and match ``original`` with its
    line endings read as ``\\n``. Each replacement takes the dominant line
    ending of the passage it replaces, else the line ending of the line that
    passage ends on, else ``default_newline``. Returns the new text and each
    (replaced passage, replacement) pair, both as written.
    """
    text = to_lf(shown(original))
    positions = _OriginalPositions(original)
    pieces: list[str] = []
    passages: list[tuple[str, int]] = []
    cursor = 0
    search = 0
    for _ in range(count):
        start = text.find(old, search)
        if start < 0:
            break
        search = start + len(old)
        passage_start = positions.at(start)
        passage_end = positions.at(search)
        passage = original[passage_start:passage_end]
        line_end = _LINE_ENDING.search(original, passage_end)
        newline = (
            dominant_newline(passage)
            or (line_end.group() if line_end is not None else None)
            or default_newline
        )
        pieces += [
            original[cursor:passage_start],
            with_escaped_bytes(passage, from_lf(new, newline)),
        ]
        passages.append((passage, len(pieces) - 1))
        cursor = passage_end
    pieces.append(original[cursor:])
    _keep_line_breaks_apart(pieces)
    return "".join(pieces), [(passage, pieces[index]) for passage, index in passages]


def _keep_line_breaks_apart(pieces: list[str]) -> None:
    """Make a CR that ends a piece a CRLF when the next piece starts with LF.

    A lone CR next to an LF would otherwise read as one CRLF line break
    instead of two line breaks.
    """
    previous: int | None = None
    for index, piece in enumerate(pieces):
        if not piece:
            continue
        if previous is not None and pieces[previous].endswith("\r") and piece.startswith("\n"):
            pieces[previous] += "\n"
        previous = index


class _OriginalPositions:
    """Maps positions in ``to_lf(original)`` back to ``original``, for
    positions that never decrease.

    Only a CRLF changes length when read as LF, so a position moves by the
    CRLFs before it.
    """

    def __init__(self, original: str) -> None:
        self._original = original
        self._next_crlf = original.find("\r\n")
        self._crlfs_before = 0

    def at(self, position: int) -> int:
        # A CRLF whose LF form sits before ``position`` shifts it by one.
        while self._next_crlf >= 0 and self._next_crlf - self._crlfs_before < position:
            self._crlfs_before += 1
            self._next_crlf = self._original.find("\r\n", self._next_crlf + 2)
        return position + self._crlfs_before


def new_file_newline(path: Path, *, sandbox: bool, workspace: Path) -> str:
    """The line ending of a new file at ``path``.

    The ``eol`` attribute git gives the path comes first, then the dominant
    line ending of nearby files with the same extension, then the default:
    ``\\n`` in a sandbox, whose platform says nothing about the user's
    project, and the platform's line ending elsewhere.
    """
    repository = _git_repository(path.parent)
    newline = _git_eol(path, repository) if repository is not None else None
    if newline is None:
        # Nearby files never come from above the workspace.
        root = (
            repository
            if repository is not None and repository.is_relative_to(workspace)
            else workspace
        )
        newline = _neighbor_newline(path, root)
    if newline is not None:
        return newline
    return "\n" if sandbox else os.linesep


def _git_repository(directory: Path) -> Path | None:
    """The work tree root containing ``directory``, without running git."""
    for candidate in (directory, *directory.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def _git_eol(path: Path, repository: Path) -> str | None:
    """The line ending git's ``eol`` attribute gives ``path``, if any."""
    if not _has_git_attributes(path, repository):
        return None
    git = shutil.which("git")
    if git is None:
        return None
    try:
        relative = path.relative_to(repository).as_posix()
        completed = subprocess.run(  # noqa: S603
            [
                git,
                # No fsmonitor hook from the repository's own config, which
                # could run a command, and no optional locks.
                "-c",
                "core.fsmonitor=",
                "--no-optional-locks",
                "-C",
                str(repository),
                "check-attr",
                "eol",
                "--",
                relative,
            ],
            capture_output=True,
            stdin=subprocess.DEVNULL,
            text=True,
            timeout=_GIT_ATTRIBUTE_TIMEOUT_SECONDS,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    if completed.returncode != 0:
        return None
    return _GIT_EOL_NEWLINES.get(completed.stdout.rsplit(": ", 1)[-1].strip())


def _has_git_attributes(path: Path, repository: Path) -> bool:
    for directory in (path.parent, *path.parent.parents):
        if (directory / ".gitattributes").is_file():
            return True
        if directory == repository:
            break
    git_directory = repository / ".git"
    # A linked worktree or a submodule has a `.git` file pointing at a Git
    # directory elsewhere, whose `info/attributes` only git resolves.
    return not git_directory.is_dir() or (git_directory / "info" / "attributes").is_file()


def _neighbor_newline(path: Path, root: Path) -> str | None:
    """The dominant line ending of files with ``path``'s extension nearby.

    Looks in ``path``'s folder, then in each parent up to ``root`` or
    :data:`_MAX_NEIGHBOR_PARENTS` folders up, and stops at the first folder with
    such a file. Reads the start of at most :data:`_MAX_NEIGHBOR_FILES` files
    per folder.
    """
    suffix = path.suffix.lower()
    if not suffix:
        return None
    directories = _directories_up_to(path.parent, root)[: _MAX_NEIGHBOR_PARENTS + 1]
    for directory in directories:
        newlines = _neighbor_newlines(directory, path.name, suffix)
        if newlines:
            # Tied counts go to the first key, so CRLF wins a tie, then LF.
            counts = {newline: newlines.count(newline) for newline in ("\r\n", "\n", "\r")}
            return max(counts, key=counts.__getitem__)
    return None


def _directories_up_to(directory: Path, root: Path) -> list[Path]:
    directories: list[Path] = []
    for candidate in (directory, *directory.parents):
        if not candidate.is_relative_to(root):
            break
        directories.append(candidate)
        if candidate == root:
            break
    return directories


def _neighbor_newlines(directory: Path, name: str, suffix: str) -> list[str]:
    """The dominant line ending of each file with ``suffix`` in ``directory``."""
    newlines: list[str] = []
    read = 0
    try:
        with os.scandir(directory) as entries:
            for index, entry in enumerate(entries):
                if index >= _MAX_NEIGHBOR_ENTRIES or read >= _MAX_NEIGHBOR_FILES:
                    break
                if entry.name == name or not entry.name.lower().endswith(suffix):
                    continue
                if not entry.is_file(follow_symlinks=False):
                    continue
                read += 1
                newline = file_newline(Path(entry.path), limit=_SNIFF_CHUNK_BYTES)
                if newline is not None:
                    newlines.append(newline)
    except OSError:
        return []
    return newlines


def _encoding_from_bom(raw: bytes) -> str:
    """The encoding a BOM names, or UTF-8, which every BOM-less candidate
    shares line endings with."""
    if raw.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        return "utf-32"
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16"
    return "utf-8"
