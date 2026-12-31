"""Build the patch from a commit to a tree, split into one section per file, and pack it as the stored diff."""

from __future__ import annotations

import hashlib
import re
import time
import zlib
from dataclasses import dataclass

from probe.generated.units import BYTES_PER_MIB

from .repository import GitUnreadable, RepositoryReader

_SECTION = re.compile(rb"^(?=diff --git )", re.M)
#: `@@ -1,4 +1,5 @@ def train(`: git repeats a line from above the change there, one the reader of a patch does not need
#: and the secret scan would have to judge out of place.
_HUNK_HEADING = re.compile(rb"^(@@ -[0-9,]+ \+[0-9,]+ @@)[^\n]*$", re.M)
#: Compress fast past this size: the run waits for it.
_FAST_ABOVE_BYTES = 16 * BYTES_PER_MIB
#: The largest patch, unpacked, that is stored, and that a restore unpacks: 50 MB of gzip can hold many gigabytes.
MAX_PATCH_BYTES = 512 * BYTES_PER_MIB
_GITLINK_MODE = "160000"
#: Of every file: a small one that was renamed and edited is sent whole, as cheap and with no guess in it.
_SAME_BYTES = "-M100%"
#: Of large text files alone, whose edit is what the diff has room for. Git's own default.
ALIKE = "-M50%"
_NO_OID = re.compile(r"^0+$")


@dataclass(frozen=True)
class FileChange:
    """One entry of `git diff --raw`: ``old_path`` only for a rename."""

    status: str
    path: str
    old_path: str | None
    old_mode: str
    new_mode: str
    old_oid: str
    new_oid: str

    @property
    def paths(self) -> tuple[str, ...]:
        return (self.path,) if self.old_path is None else (self.old_path, self.path)

    @property
    def file_oids(self) -> list[str]:
        """The file's bytes before and after, those there are. A submodule's side is a commit id, no file; the other side
        of a submodule that became a file, or a file that became one, is a file like any other."""
        sides = ((self.old_mode, self.old_oid), (self.new_mode, self.new_oid))
        return [oid for mode, oid in sides if mode != _GITLINK_MODE and not _NO_OID.match(oid)]

    @property
    def new_file_oid(self) -> str | None:
        """The file's bytes now; None when it is gone (deleted, or a submodule took its place)."""
        return None if self.new_mode == _GITLINK_MODE or _NO_OID.match(self.new_oid) else self.new_oid

    @property
    def old_file_oid(self) -> str | None:
        """The file's bytes before; None when no file was there."""
        return None if self.old_mode == _GITLINK_MODE or _NO_OID.match(self.old_oid) else self.old_oid

    @property
    def is_new_file(self) -> bool:
        """No file was there before: nothing, or a submodule."""
        return self.old_mode == _GITLINK_MODE or self.status == "A"


@dataclass(frozen=True)
class PatchSection:
    """One file's part of the patch, exactly as it is stored."""

    change: FileChange
    data: bytes

    @property
    def is_binary(self) -> bool:
        return b"\nGIT binary patch\n" in self.data


def list_changes(
    reader: RepositoryReader, base: str, tree: str, *, paths: tuple[str, ...] = (), timeout: float = float("inf"),
    renames: str = _SAME_BYTES,
) -> list[FileChange]:  # fmt: skip
    """What differs. ``renames``: how alike a file that is gone and a new one are when git calls it one file, renamed."""
    fields = reader.list_paths("diff-tree", "-r", "--raw", "-z", "--no-abbrev", renames, base, tree, "--", *paths, timeout=timeout)
    changes, at = [], 0
    while at < len(fields):
        old_mode, new_mode, old_oid, new_oid, status = fields[at].removeprefix(":").split(" ")
        count = 2 if status[0] in "RC" else 1
        *old, path = fields[at + 1 : at + 1 + count]
        changes.append(FileChange(status[0], path, old[0] if old else None, old_mode, new_mode, old_oid, new_oid))
        at += 1 + count
    return changes


def build_sections(reader: RepositoryReader, base: str, tree: str, *, folder: str = "") -> list[PatchSection]:
    """The patch from ``base`` to ``tree``, one section per change, its paths under ``folder``. A change of type (a file that became a link) is
    two `diff --git` parts, kept together."""
    return _write_sections(reader, base, tree, list_changes(reader, base, tree), folder=folder)


def build_section(reader: RepositoryReader, base: str, tree: str, change: FileChange, *, timeout: float) -> PatchSection:
    """One change's section, in a git call of its own. Its path also names every file of a folder it took the place of:
    theirs are dropped."""
    deadline = time.monotonic() + timeout
    renames = ALIKE if change.old_path is not None else _SAME_BYTES
    changes = list_changes(reader, base, tree, paths=change.paths, timeout=timeout, renames=renames)
    sections = _write_sections(reader, base, tree, changes, paths=change.paths, timeout=deadline - time.monotonic(), renames=renames)
    for section in sections:
        if section.change == change:
            return section
    raise GitUnreadable(f"git does not list {change.path} by itself")


def _write_sections(
    reader: RepositoryReader, base: str, tree: str, changes: list[FileChange], *, folder: str = "", paths: tuple[str, ...] = (),
    timeout: float = float("inf"), renames: str = _SAME_BYTES,
) -> list[PatchSection]:  # fmt: skip
    at_folder = f"{folder}/" if folder else ""
    patch = reader.run(
        "diff-tree", "-r", "-p", "--binary", "--full-index", renames, "-U3", "--no-ext-diff", "--no-textconv",
        "--no-color", "--submodule=short", f"--src-prefix=a/{at_folder}", f"--dst-prefix=b/{at_folder}", base, tree, "--", *paths,
        timeout=timeout,
    )  # fmt: skip
    parts = [part for part in _SECTION.split(_HUNK_HEADING.sub(rb"\1", patch)) if part]
    sections, at = [], 0
    for change in changes:
        count = 2 if change.status == "T" else 1
        sections.append(PatchSection(change, b"".join(parts[at : at + count])))
        at += count
    if at != len(parts):
        raise GitUnreadable(f"git listed {len(changes)} changed files and wrote {len(parts)} parts")
    return sections


@dataclass(frozen=True)
class PackedDiff:
    """The stored file: gzip with no time in it, so the same change is the same bytes (and hash) every time."""

    data: bytes
    sha256: str
    size_bytes: int


def pack_diff(sections: list[PatchSection]) -> PackedDiff:
    size = sum(len(section.data) for section in sections)
    packer = zlib.compressobj(1 if size > _FAST_ABOVE_BYTES else 6, zlib.DEFLATED, 31)
    data = b"".join([*(packer.compress(section.data) for section in sections), packer.flush()])
    return PackedDiff(data, hashlib.sha256(data).hexdigest(), len(data))
