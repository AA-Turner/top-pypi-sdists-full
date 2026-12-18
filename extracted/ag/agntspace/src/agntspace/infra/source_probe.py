"""Read-only local file identity for the external source catalog.

An ID identifies an item on this filesystem. Replacing it, moving it to a
different volume or syncing it to another computer can assign a new ID.
No byte-based or path-based fallback can prove continuity in those cases.
"""

from __future__ import annotations

import ctypes as c
import hashlib
import os
import stat
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import cache
from io import BytesIO
from pathlib import Path
from typing import Literal

Availability = Literal["local", "online_only", "unverified"]


@dataclass(frozen=True)
class FileProbe:
    item_id: str
    version: str
    size: int
    mtime_ns: int
    sha256: str | None
    availability: Availability
    origin: str
    device: int
    inode: int
    # Compare only within a single evidence request. A rename can change this
    # field and must preserve the identity and revision used across inventories.
    change_ns: int | None = field(default=None, compare=False, repr=False)


@dataclass(frozen=True)
class _Capture:
    expected: FileProbe
    data: BytesIO

    def check(self, observed: FileProbe) -> None:
        if (
            observed != self.expected
            or observed.availability != "local"
            or observed.change_ns != self.expected.change_ns
        ):
            raise OSError("source changed before capture")


def file_version(size: int, mtime_ns: int, digest: str | None) -> str:
    """Reconstruct a snapshot's version from independently checked metadata."""
    return hashlib.sha256(f"{size}:{mtime_ns}:{digest or '-'}".encode("ascii")).hexdigest()


@dataclass(frozen=True)
class _Metadata:
    device: int
    inode: int
    size: int
    mtime_ns: int
    change_ns: int
    availability: Availability

    def result(self, origin: str, digest: str | None) -> FileProbe:
        if self.size < 0:
            raise OSError("invalid source size")
        # A rename may alter the filesystem change time. Only compare that
        # during the read, never use it in the revision stored across scans.
        revision = file_version(self.size, self.mtime_ns, digest)
        # Preserve a full 128-bit file ID for identity. The low 64 bits
        # are available separately to join older volume/item indexes.
        item_id = f"{self.device:x}:{self.inode:x}"
        return FileProbe(
            item_id,
            revision,
            self.size,
            self.mtime_ns,
            digest,
            self.availability,
            origin,
            self.device,
            self.inode & ((1 << 64) - 1),
            self.change_ns,
        )


def _digest(fd: int, size: int, capture: _Capture | None = None) -> str:
    """Same byte digest as kb.library_index.hash_file, on the validated handle."""
    digest = hashlib.sha256()
    remaining = size
    while remaining:
        block = os.read(fd, min(remaining, 1 << 20))
        if not block:
            raise OSError("source truncated during hash")
        digest.update(block)
        if capture is not None:
            capture.data.write(block)
        remaining -= len(block)
    if os.read(fd, 1):
        raise OSError("source grew during hash")
    return digest.hexdigest()


def _unchanged(before: _Metadata, after: _Metadata) -> None:
    if before != after:
        raise OSError("source changed during probe")


def _posix_info(s: os.stat_result) -> _Metadata:
    if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or not s.st_ino:
        raise OSError("expected a single regular file with a stable ID")
    return _Metadata(
        s.st_dev,
        s.st_ino,
        s.st_size,
        s.st_mtime_ns,
        s.st_ctime_ns,
        "online_only" if _dataless(s) else "local",
    )


def _dataless(s: os.stat_result) -> bool:
    # Darwin SF_DATALESS is not exposed by all supported Python versions.
    return bool(getattr(s, "st_flags", 0) & getattr(stat, "SF_DATALESS", 0x40000000))


@contextmanager
def _posix_dir(path: Path):
    # Pin every descent to the parent we just opened, including on a rename.
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_PATH", os.O_RDONLY)
    fd = os.open(path.anchor, flags)
    try:
        for part in path.parts[1:]:
            if _dataless(os.stat(part, dir_fd=fd, follow_symlinks=False)):
                raise OSError("directory is not resident")
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def _posix_probe(path: Path, hash_local: bool, capture: _Capture | None) -> FileProbe:
    with _posix_dir(path.parent) as parent:
        before = _posix_info(os.stat(path.name, dir_fd=parent, follow_symlinks=False))
        if capture is not None:
            capture.check(before.result("posix_inode", None))
        digest = None
        if hash_local and before.availability == "local":
            fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            try:
                _unchanged(before, _posix_info(os.fstat(fd)))
                digest = _digest(fd, before.size, capture)
                _unchanged(before, _posix_info(os.fstat(fd)))
            finally:
                os.close(fd)
            with _posix_dir(path.parent) as current:
                _unchanged(
                    before, _posix_info(os.stat(path.name, dir_fd=current, follow_symlinks=False))
                )
        return before.result("posix_inode", digest)


# FileAttributeTagInfo is queried under PHCM_EXPOSE_PLACEHOLDERS. Some
# applications otherwise see ordinary files even for an online-only item.
_REPARSE = 0x400
_CLOUD = 0x9000001A
_OFFLINE = 0x441000  # OFFLINE, RECALL_ON_OPEN or RECALL_ON_DATA_ACCESS
_NO_RECALL = 0x00100000 | 0x00200000  # OPEN_NO_RECALL | OPEN_REPARSE_POINT
_INVALID = c.c_void_p(-1).value


def _availability(attributes: int, tag: int, *, directory: bool = False) -> Availability:
    cloud = bool(attributes & _REPARSE)
    if cloud and tag & 0xFFFF0FFF != _CLOUD:  # CLOUD and CLOUD_1 through CLOUD_F
        raise OSError("unsupported reparse point")
    if not cloud and tag:
        raise OSError("inconsistent reparse information")
    if attributes & _OFFLINE and not (directory and cloud and attributes & _OFFLINE == 0x400000):
        return "online_only"
    if cloud:
        state = _windows().placeholder_state(attributes, tag)
        if state == 0xFFFFFFFF or not state & 1:
            return "unverified"
        if state & 0x30:  # CF_PLACEHOLDER_STATE_PARTIAL / PARTIALLY_ON_DISK
            return "online_only"
    return "local"


class _Basic(c.Structure):
    _fields_ = [
        ("created", c.c_int64),
        ("accessed", c.c_int64),
        ("modified", c.c_int64),
        ("changed", c.c_int64),
        ("attrs", c.c_uint32),
    ]


class _Standard(c.Structure):
    _fields_ = [
        ("allocation", c.c_int64),
        ("size", c.c_int64),
        ("links", c.c_uint32),
        ("deleting", c.c_uint8),
        ("directory", c.c_uint8),
    ]


class _Tag(c.Structure):
    _fields_ = [("attrs", c.c_uint32), ("tag", c.c_uint32)]


class _Identity(c.Structure):
    _fields_ = [("volume", c.c_uint64), ("file_id", c.c_ubyte * 16)]


@cache
def _windows():
    """Bind the Windows API lazily so other platforms do not require a DLL."""
    from ctypes import wintypes as w

    api = c.WinDLL("kernel32", use_last_error=True)
    api.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
    api.CreateFileW.restype = w.HANDLE
    api.GetFileInformationByHandleEx.argtypes = [w.HANDLE, c.c_int, w.LPVOID, w.DWORD]
    api.GetFileInformationByHandleEx.restype = w.BOOL
    api.GetFinalPathNameByHandleW.argtypes = [w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD]
    api.GetFinalPathNameByHandleW.restype = w.DWORD
    api.GetDriveTypeW.argtypes = [w.LPCWSTR]
    api.GetDriveTypeW.restype = w.UINT
    api.CloseHandle.argtypes = [w.HANDLE]
    api.CloseHandle.restype = w.BOOL
    try:
        api.placeholder_mode = c.WinDLL("ntdll").RtlSetThreadPlaceholderCompatibilityMode
        api.placeholder_mode.argtypes = [c.c_byte]
        api.placeholder_mode.restype = c.c_byte
        api.placeholder_state = c.WinDLL("cldapi").CfGetPlaceholderStateFromAttributeTag
        api.placeholder_state.argtypes = [w.DWORD, w.DWORD]
        api.placeholder_state.restype = w.DWORD
    except AttributeError as exc:
        raise OSError("placeholder inspection unavailable") from exc
    return api


def _query(handle: int, kind: int, data):
    if not _windows().GetFileInformationByHandleEx(handle, kind, c.byref(data), c.sizeof(data)):
        raise c.WinError(c.get_last_error())
    return data


def _check_path(handle: int, path: Path) -> None:
    # The final component was opened without following links. Verify parents
    # did not route the handle through a junction or another redirected path.
    buffer = c.create_unicode_buffer(max(512, len(str(path)) * 2 + 8))
    count = _windows().GetFinalPathNameByHandleW(handle, buffer, len(buffer), 0)
    if not 0 < count < len(buffer) or os.path.normcase(buffer.value) != os.path.normcase(
        "\\\\?\\" + str(path)
    ):
        raise OSError("redirected or unverifiable source path")


@contextmanager
def _metadata_handle(path: Path, *, directory: bool = False):
    api = _windows()
    if api.GetDriveTypeW(path.anchor) not in (2, 3):  # removable, fixed
        raise OSError("expected local storage")
    previous = api.placeholder_mode(2)  # PHCM_EXPOSE_PLACEHOLDERS
    if previous < 0:
        raise OSError("cannot inspect cloud attributes")
    try:
        # Metadata only. BACKUP_SEMANTICS is needed for directory handles.
        flags = _NO_RECALL | (0x02000000 if directory else 0)
        handle = api.CreateFileW("\\\\?\\" + str(path), 0x80, 7, None, 3, flags, None)
        if handle == _INVALID:
            raise c.WinError(c.get_last_error())
        try:
            _check_path(handle, path)
            yield handle
        finally:
            api.CloseHandle(handle)
    finally:
        api.placeholder_mode(previous)


def _win_info(handle: int) -> _Metadata:
    tag = _query(handle, 9, _Tag())
    basic = _query(handle, 0, _Basic())
    file = _query(handle, 1, _Standard())
    identity = _query(handle, 18, _Identity())
    if file.directory or file.deleting or file.links != 1 or not any(identity.file_id):
        raise OSError("expected a single regular file with a stable ID")
    if basic.attrs & _OFFLINE != tag.attrs & _OFFLINE:
        raise OSError("inconsistent offline status")
    return _Metadata(
        identity.volume,
        int.from_bytes(bytes(identity.file_id), "little"),
        file.size,
        (basic.modified - 116444736000000000) * 100,
        basic.changed * 100,
        _availability(tag.attrs, tag.tag),
    )


def _win_hash(path: Path, before: _Metadata, capture: _Capture | None) -> str:
    import msvcrt

    # ReOpenFile rejects OPEN_NO_RECALL on some systems. Require both flags
    # on CreateFileW and re-check identity, path and residency on the data
    # handle before reading. Share read only, excluding writers and removal.
    raw = _windows().CreateFileW("\\\\?\\" + str(path), 0x80000000, 1, None, 3, _NO_RECALL, None)
    if raw == _INVALID:
        raise c.WinError(c.get_last_error())
    try:
        fd = msvcrt.open_osfhandle(raw, os.O_BINARY | os.O_RDONLY)
    except BaseException:
        _windows().CloseHandle(raw)
        raise
    try:
        _check_path(raw, path)
        _unchanged(before, _win_info(raw))
        digest = _digest(fd, before.size, capture)
        _unchanged(before, _win_info(raw))
        _check_path(raw, path)
        return digest
    finally:
        os.close(fd)


def _checked(path: Path) -> Path:
    if not path.is_absolute() or ".." in path.parts or path.anchor.startswith(("\\\\", "//")):
        raise OSError("expected an absolute local path")
    if any(":" in name or "\x00" in name for name in path.parts[1:]):
        raise OSError("invalid source component")
    if os.name == "nt":
        for name in path.parts[1:]:
            reserved = (
                os.path.isreserved(name)
                if hasattr(os.path, "isreserved")
                else Path(name).is_reserved()
            )
            if reserved or name.endswith((".", " ")):
                raise OSError("invalid Windows name")
    return path


def _probe(path: Path, hash_local: bool, capture: _Capture | None) -> FileProbe:
    path = _checked(path)
    if os.name == "nt":
        with _metadata_handle(path) as handle:
            before = _win_info(handle)
            if capture is not None:
                capture.check(before.result("windows_file_id", None))
            digest = (
                _win_hash(path, before, capture)
                if hash_local and before.availability == "local"
                else None
            )
            return before.result("windows_file_id", digest)
    return _posix_probe(path, hash_local, capture)


def probe(path: Path, *, hash_local: bool = True) -> FileProbe:
    """Observe a file under an authorized root. Never hydrate an unavailable item."""
    return _probe(path, hash_local, None)


def read_verified_bytes(path: Path, expected: FileProbe, sha256: str, *, limit: int) -> bytes:
    """Read one authorized local item on the same validated handle used for hashing.

    Require a preceding metadata-only observation. Refuse changes before opening
    a data handle, then check the handle, residency and identity around the read.
    No caller sees any bytes until the complete digest matches the pinned one.
    """
    if (
        expected.availability != "local"
        or expected.sha256 is not None
        or not 0 <= expected.size <= limit
        or not isinstance(sha256, str)
        or len(sha256) != 64
    ):
        raise OSError("unsupported byte read")
    with BytesIO() as data:
        result = _probe(path, True, _Capture(expected, data))
        if result.sha256 != sha256 or data.tell() != expected.size:
            raise OSError("source digest mismatch")
        return data.getvalue()


def safe_directory(path: Path) -> bool:
    """Whether an authorized directory can be enumerated without recall."""
    try:
        path = _checked(path)
        if os.name == "nt":
            with _metadata_handle(path, directory=True) as handle:
                tag = _query(handle, 9, _Tag())
                return (
                    bool(tag.attrs & 0x10)
                    and _availability(tag.attrs, tag.tag, directory=True) == "local"
                )
        with _posix_dir(path):
            return True
    except OSError:
        return False
