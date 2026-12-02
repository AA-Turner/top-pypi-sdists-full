"""A code diff ready to store: validation, binary stripping and size cap.

Shared by a trial's diff (``ctx.evaluate(..., diff=...)``, stored on the trial) and a run's
uncommitted changes (``evaluation.run(..., git="diff")``, stored in ``run_info["git"]``): the same
patch format, cap and truncation keys, so AI Studio reads both the same way. Only the text is
checked here: ``GIT binary patch`` payloads are dropped and the size is capped at a file boundary.
"""

from __future__ import annotations

import re
import warnings
from dataclasses import dataclass, field

# Largest patch stored, in UTF-8 bytes. Over it, whole files are dropped from the end.
MAX_DIFF_BYTES = 256_000

# Keys that hold the patch, in ``trial.metadata`` and in ``run_info["git"]``.
DIFF_METADATA_KEY = "diff"
DIFF_TRUNCATED_METADATA_KEY = "diff_truncated"
DIFF_OMITTED_FILES_METADATA_KEY = "diff_omitted_files"

_FILE_HEADER = "diff --git "
_BINARY_PATCH_MARKER = "GIT binary patch"
_DIFF_HEADER_PATHS = re.compile(r"^diff --git (?P<old>\S.*) (?P<new>\S.*)$")


@dataclass(frozen=True)
class PreparedDiff:
    """A patch ready to store: ``patch`` is what is kept, ``omitted_files`` what the cap dropped."""

    patch: str
    truncated: bool = False
    omitted_files: tuple[str, ...] = field(default_factory=tuple)

    def metadata(self, prefix: str = "") -> dict[str, str | bool | list[str]]:
        """The keys for this patch (the truncation keys only when it was cut), each with ``prefix``."""
        if not self.truncated:
            return {f"{prefix}{DIFF_METADATA_KEY}": self.patch}
        return {
            f"{prefix}{DIFF_METADATA_KEY}": self.patch,
            f"{prefix}{DIFF_TRUNCATED_METADATA_KEY}": True,
            f"{prefix}{DIFF_OMITTED_FILES_METADATA_KEY}": list(self.omitted_files),
        }


def prepare_diff(
    diff: object, *, subject: str, max_bytes: int = MAX_DIFF_BYTES, stacklevel: int = 1
) -> PreparedDiff | None:
    """Check, clean and cap a patch. ``None`` and a blank patch (no change) give ``None``.

    Raises ``TypeError`` when ``diff`` is not a string and ``ValueError`` when it holds a NUL byte.
    Never raises for size: over ``max_bytes`` it keeps whole files in patch order until the cap and
    warns once, naming ``subject`` (e.g. "The diff of trial '4'"). ``stacklevel`` places the
    warning: 1 is the line that calls this function, 2 its caller, and so on.
    """
    if diff is None:
        return None
    if not isinstance(diff, str):
        msg = f"diff must be a str (a unified patch), got {type(diff).__name__}"
        raise TypeError(msg)
    if "\x00" in diff:
        msg = "diff must not contain NUL bytes; binary content belongs in 'Binary files ... differ' lines"
        raise ValueError(msg)
    if not diff.strip():
        return None
    # Lone surrogates (a patch decoded with errors="surrogateescape") cannot be sent as JSON.
    text = diff.encode("utf-8", errors="replace").decode("utf-8")
    files = [_strip_binary_patch(chunk) for chunk in _split_files(text)]
    if _utf8_size("".join(files)) <= max_bytes:
        return PreparedDiff(patch="".join(files))

    kept = _files_within(files, max_bytes)
    omitted = tuple(_file_path(chunk) for chunk in files[len(kept) :])
    warnings.warn(
        f"{subject} is over {max_bytes} bytes: {len(omitted)} file(s) were left out "
        f"({', '.join(omitted)}). Only the first {len(kept)} file(s) are kept.",
        stacklevel=stacklevel + 1,
    )
    return PreparedDiff(patch="".join(kept), truncated=True, omitted_files=omitted)


def _files_within(files: list[str], max_bytes: int) -> list[str]:
    """The leading files whose patches fit in ``max_bytes`` together, in patch order."""
    kept: list[str] = []
    size = 0
    for chunk in files:
        size += _utf8_size(chunk)
        if size > max_bytes:
            return kept
        kept.append(chunk)
    return kept


def _utf8_size(text: str) -> int:
    return len(text.encode("utf-8"))


def _split_files(patch: str) -> list[str]:
    """One chunk per ``diff --git`` section, in patch order. Text before the first header (or a
    patch without any) is one chunk of its own."""
    chunks: list[str] = []
    current: list[str] = []
    for line in patch.splitlines(keepends=True):
        if line.startswith(_FILE_HEADER) and current:
            chunks.append("".join(current))
            current = []
        current.append(line)
    if current:
        chunks.append("".join(current))
    return chunks


def _strip_binary_patch(chunk: str) -> str:
    """Replace a ``GIT binary patch`` payload with git's own ``Binary files ... differ`` line."""
    lines = chunk.splitlines(keepends=True)
    marker = next((i for i, line in enumerate(lines) if line.rstrip("\r\n") == _BINARY_PATCH_MARKER), None)
    if marker is None:
        return chunk
    path = _file_path(chunk)
    header = "".join(lines[:marker])
    old = "/dev/null" if "\nnew file mode " in f"\n{header}" else f"a/{path}"
    new = "/dev/null" if "\ndeleted file mode " in f"\n{header}" else f"b/{path}"
    return f"{header}Binary files {old} and {new} differ\n"


def _file_path(chunk: str) -> str:
    """The path a file section is about, as git wrote it (``a/``/``b/`` prefixes removed)."""
    lines = chunk.splitlines()
    first = lines[0] if lines else ""
    if first.startswith(_FILE_HEADER):
        rest = first[len(_FILE_HEADER) :]
        # "a/<path> b/<path>": both halves name the same path when renames are off.
        half = (len(rest) - 1) // 2
        if len(rest) % 2 == 1 and rest[half] == " " and rest[2:half] == rest[half + 3 :]:
            return rest[2:half]
    for line in lines:
        for prefix in ("+++ b/", "--- a/", "rename to ", "rename from "):
            if line.startswith(prefix):
                return line[len(prefix) :]
    match = _DIFF_HEADER_PATHS.match(first)
    if match:
        return match.group("new").removeprefix("b/")
    return first or "(unknown file)"
