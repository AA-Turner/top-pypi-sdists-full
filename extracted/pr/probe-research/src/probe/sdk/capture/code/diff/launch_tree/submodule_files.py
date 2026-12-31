"""A submodule's commit and tracked files, read as plain files. git can be slow or hang there, and the outer repository's
code is saved before git is asked anything about what sits inside it."""

from __future__ import annotations

import os
import re
import stat
import struct
from collections.abc import Iterator

from probe.generated.units import BYTES_PER_MIB

from ..repository import GitUnreadable, RepositoryPaths, find_paths
from .file_kinds import is_code_file
from .late import LateFiles

_COMMIT = re.compile(rb"[0-9a-f]{40}(?:[0-9a-f]{24})?")
_SHA256_CONFIG = re.compile(rb"objectformat\s*=\s*sha256", re.IGNORECASE)
#: A ref may name another ref; git follows no more than this many.
_MAX_REF_HOPS = 5
_GITLINK = 0o160000
#: In an index entry: times, device and inode, then the mode; the file's object id follows its size.
_MODE_AT, _OID_AT = 24, 40
_HAS_MORE_FLAGS = 0x4000
#: Extensions that say the file does not list every tracked file: a split index, a sparse one (gitformat-index).
_PARTIAL_INDEX = frozenset({b"link", b"sdir"})
#: An index of over a million files. Anything larger is no file git wrote for this.
_MAX_READ_BYTES = 256 * BYTES_PER_MIB


class _NotReadable(OSError):
    """Not a regular file (opening a fifo waits for ever), or past the limit."""


def read_head_commit(folder: str, late: LateFiles | None = None) -> str | None:
    """The commit checked out at ``folder``. None when it has none, keeps its refs in a form only git reads, or git wrote
    to it after the run began (``late``)."""
    try:
        paths = find_paths(folder)
        if paths is None or (late is not None and not late.is_commit_known(paths)):
            return None
        return _read_ref(paths, b"HEAD")
    except (GitUnreadable, OSError):
        return None


def count_tracked_code(folder: str) -> int | None:
    """Code files the repository at ``folder`` tracks, its checked-out submodules' too. None when only git could say: an
    index that is split, sparse or not readable here."""
    count, waiting, seen = 0, [folder], set()
    while waiting:
        root = waiting.pop()
        try:
            paths = find_paths(root)
            if paths is None or paths.git_dir in seen:
                continue
            seen.add(paths.git_dir)
            if not os.path.lexists(paths.index):
                continue  # nothing was ever added
            for mode, name in _list_index(_read(paths.index), 32 if _is_sha256(paths) else 20):
                path = os.fsdecode(name)
                if mode == _GITLINK:
                    waiting += [os.path.join(root, path)] if os.path.lexists(os.path.join(root, path, ".git")) else []
                else:
                    count += is_code_file(path)
        except (GitUnreadable, OSError, ValueError, IndexError, struct.error):
            return None
    return count


def _read_ref(paths: RepositoryPaths, name: bytes) -> str | None:
    for _ in range(_MAX_REF_HOPS):
        value = _read_loose_ref(paths, name) or _read_packed_ref(paths, name)
        if value is None:
            return None
        if _COMMIT.fullmatch(value):
            return value.decode()
        if not value.startswith(b"ref: refs/") or b".." in value:
            return None
        name = value.removeprefix(b"ref: ")
    return None


def _read_loose_ref(paths: RepositoryPaths, name: bytes) -> bytes | None:
    for folder in dict.fromkeys((paths.git_dir, paths.common_dir)):  # a worktree has its own HEAD and shares the branches
        try:
            return _read(os.path.join(folder, os.fsdecode(name))).strip()
        except (FileNotFoundError, NotADirectoryError, _NotReadable):
            continue
    return None


def _read_packed_ref(paths: RepositoryPaths, name: bytes) -> bytes | None:
    try:
        lines = _read(os.path.join(paths.common_dir, "packed-refs")).splitlines()
    except FileNotFoundError:
        return None
    return next((line.split(b" ", 1)[0] for line in lines if line.endswith(b" " + name)), None)


def _list_index(data: bytes, oid_size: int) -> Iterator[tuple[int, bytes]]:
    """`(mode, path)` of each entry of a git index file (gitformat-index, versions 2 to 4). `ValueError` when it does not
    hold them all."""
    signature, version, count = struct.unpack(">4sII", data[:12])
    if signature != b"DIRC" or version not in (2, 3, 4):
        raise ValueError("not a git index")
    at, path = 12, b""
    for _ in range(count):
        flags_at = at + _OID_AT + oid_size
        has_more_flags = int.from_bytes(data[flags_at : flags_at + 2], "big") & _HAS_MORE_FLAGS
        name_at, n_shared = flags_at + (4 if has_more_flags else 2), 0
        if version == 4:  # a path is what it adds to the one before it
            n_cut, name_at = _read_varint(data, name_at)
            n_shared = len(path) - n_cut
        end = data.index(b"\0", name_at)
        path = path[:n_shared] + data[name_at:end]
        yield int.from_bytes(data[at + _MODE_AT : at + _MODE_AT + 4], "big"), path
        at = end + 1 if version == 4 else at + ((end - at + 8) & ~7)
    while at < len(data) - oid_size:  # the extensions, then the file's own hash
        name, size = struct.unpack(">4sI", data[at : at + 8])
        if name in _PARTIAL_INDEX:
            raise ValueError("the index is split or sparse")
        at += 8 + size


def _read_varint(data: bytes, at: int) -> tuple[int, int]:
    """git's own number format, and where it ends."""
    value = data[at] & 127
    while data[at] & 128:
        at += 1
        value = ((value + 1) << 7) + (data[at] & 127)
    return value, at + 1


def _is_sha256(paths: RepositoryPaths) -> bool:
    return _SHA256_CONFIG.search(_read(os.path.join(paths.common_dir, "config"))) is not None


def _read(full: str) -> bytes:
    info = os.stat(full)
    if not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_READ_BYTES:
        raise _NotReadable(full)
    with open(full, "rb") as fh:
        return fh.read()
