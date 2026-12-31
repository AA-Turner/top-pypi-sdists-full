"""what a compressed file or archive holds, for the content scan: member names and bytes, read up to wherever it breaks."""

from __future__ import annotations
import bz2
import lzma
import io
import os
import re
import tarfile
import time
import zlib
from typing import Any, BinaryIO, Iterator, NamedTuple

from probe.generated.units import BYTES_PER_MIB

#: Compressed bytes fed to a decompressor per step, and the most it may return
#: per step: a small piece can expand ~1000x, so output is asked for in bounded pieces.
_PIECE = 64 * 1024
_MAX_OUT = 4 * BYTES_PER_MIB
_DECOMPRESS_ERRORS: tuple[type[Exception], ...] = (zlib.error, OSError, EOFError, lzma.LZMAError, ValueError)
try:
    from compression.zstd import ZstdError  # Python 3.14: no kind of any of those
except ImportError:
    pass
else:
    _DECOMPRESS_ERRORS += (ZstdError,)

_TAR_BLOCK = 512
#: A GNU long-name or pax header block tarfile reads whole into memory; a bigger one
#: stops the read (a 0.78 MB `.tar.gz` can declare a 768 MiB name, T51 review).
_MAX_TAR_HEADER_BYTES = BYTES_PER_MIB
#: What such blocks may keep in memory for one member, and the global ones for the archive: a chain of them, each
#: under the cap, held 544 MB. Only a name and what places the bytes are kept, so a real archive keeps a few KB.
_MAX_TAR_KEPT_BYTES = 2 * BYTES_PER_MIB
_TAR_LONG_HEADERS = (
    tarfile.GNUTYPE_LONGNAME, tarfile.GNUTYPE_LONGLINK, tarfile.XHDTYPE, tarfile.XGLTYPE, tarfile.SOLARIS_XHDTYPE
)


class ArchiveCutShort(Exception):
    """The archive ended or broke before its end; every byte before the break was yielded."""


class ArchiveOverLimit(Exception):
    """The archive unpacked past its byte cap or ran past its time budget."""


class ArchiveMember(NamedTuple):
    name: str
    #: None: its bytes are plain in the archive's own, or cannot be read (`ArchiveCutShort` follows).
    stream: Any
    #: A compressed file that is no archive (`train.log.gz`): this is all of it, so its lines are the file's own.
    is_whole_file: bool = False


class ArchiveLimits:
    """One archive's caps: EVERY decompressed byte counts (also those tarfile reads
    or skips itself), and the clock is read at each step, not only while scanning.
    Past either, the streams end (``is_over``): what already came out is scanned."""

    def __init__(self, max_bytes: int, deadline: float) -> None:
        self.max_bytes, self.deadline = max_bytes, deadline
        self.expanded = 0
        self.is_over = False

    def count_bytes(self, size: int) -> None:
        self.expanded += size
        if self.expanded > self.max_bytes or time.monotonic() >= self.deadline:
            self.is_over = True

    def is_past(self) -> bool:
        return self.is_over or time.monotonic() >= self.deadline

    def check_limits(self) -> None:
        if self.is_past():
            self.is_over = True
            raise ArchiveOverLimit


def _get_archive_kind(head: bytes) -> str | None:
    """The archive format of a file, from its first bytes (512 for a plain tar):
    a compressed file's CONTENT is not in its raw bytes, so the raw scan cannot
    see it. A zip's stored members and a plain tar's members are plain in the
    raw bytes (``_read_archive_members``' ``should_read_plain``)."""
    if head[:2] == b"\x1f\x8b":
        return "gzip"
    if head[:3] == b"BZh":
        return "bz2"
    if head[:6] == b"\xfd7zXZ\x00":
        return "xz"
    if head[:4] in (b"PK\x03\x04", b"PK\x05\x06"):
        return "zip"
    if head[257:262] == b"ustar":
        return "tar"
    return None


_DECOMPRESSORS = {
    "gzip": lambda: zlib.decompressobj(wbits=47),  # 32 + 15: a gzip or zlib header
    "deflate": lambda: zlib.decompressobj(wbits=-15),  # a zip member: raw deflate
    "bz2": bz2.BZ2Decompressor,
    "xz": lzma.LZMADecompressor,
    "zip-bz2": bz2.BZ2Decompressor,
}
_ZLIB_KINDS = ("gzip", "deflate")
#: A zip member is one stream: its end is the member's end, never a next stream.
_ONE_STREAM_KINDS = ("deflate", "zip-bz2", "zip-lzma", "zip-zstd")
_PAX_RECORD = re.compile(rb"([0-9]{1,20}) ")
#: The pax fields that name a member or place its bytes; all others are dropped as they are read.
_PAX_KEPT = frozenset((
    b"path", b"size", b"hdrcharset", b"GNU.sparse.name", b"GNU.sparse.size", b"GNU.sparse.realsize",
    b"GNU.sparse.major", b"GNU.sparse.minor", b"GNU.sparse.map",
))  # fmt: skip
_PAX_NAMES = (b"path", b"GNU.sparse.name")
#: These come once for each piece of a sparse file, so a repeat is no replacement.
_PAX_REPEATED = (b"GNU.sparse.offset", b"GNU.sparse.numbytes")
#: The longest line of digits in a sparse map: Python reads no longer number.
_MAX_NUMBER_BYTES = 4300


class _Unpacked:
    """One compressed stream, decompressed piece by piece. Where the input ends
    early or breaks (truncated, corrupt) reading ends too, with ``is_cut`` set:
    what came out before the break is still returned, never dropped with it."""

    def __init__(self, raw: BinaryIO, kind: str, limits: ArchiveLimits, decompressor: Any = None) -> None:
        self._raw, self._kind, self._limits = raw, kind, limits
        self._decompressor = decompressor or _DECOMPRESSORS[kind]()
        self._pending = b""
        self._out = bytearray()
        self._is_done = False
        self.is_cut = False

    def read(self, size: int | None = -1) -> bytes:
        want = (1 << 62) if size is None or size < 0 else size
        while len(self._out) < want and not self._is_done and not self._limits.is_over:
            try:
                self._step(min(want - len(self._out), _MAX_OUT))
            except _DECOMPRESS_ERRORS:
                self.is_cut = self._is_done = True
        piece = bytes(self._out[:want])
        del self._out[:want]
        if not piece and want:
            self._limits.check_limits()  # an older tarfile seek loops on empty reads (2^62-byte member)
        return piece

    def _step(self, want: int) -> None:
        decompressor = self._decompressor
        if decompressor.eof:
            # zlib leaves the leftover in BOTH `unused_data` and `unconsumed_tail` here.
            self._pending = b""
            self._start_next_stream(decompressor.unused_data)
            return
        if self._kind in _ZLIB_KINDS:
            data = self._pending or self._raw.read(_PIECE)
            if not data:
                self.is_cut = self._is_done = True
                return
            before = decompressor.copy() if self._kind == "gzip" else None
            try:
                self._take(decompressor.decompress(data, want))
            except zlib.error:
                if before is None:
                    raise
                self._take(_unpack_to_break(before, data))
                self.is_cut = self._is_done = True
                return
            self._pending = decompressor.unconsumed_tail
            return
        data = b""
        if decompressor.needs_input:
            data, self._pending = self._pending or self._raw.read(_PIECE), b""
            if not data:
                self.is_cut = self._is_done = True
                return
        self._take(decompressor.decompress(data, max_length=want))

    def _take(self, out: bytes) -> None:
        self._out += out
        self._limits.count_bytes(len(out))

    def _start_next_stream(self, rest: bytes) -> None:
        """After one stream ends: the next one of a multi-stream `.gz`/`.bz2`/`.xz`,
        or the clean end (trailing zero padding is ignored, as `gzip.open` does)."""
        while not rest.strip(b"\x00"):
            rest = self._raw.read(_PIECE)
            if not rest or self._kind in _ONE_STREAM_KINDS:
                self._is_done = True
                return
        if self._kind in _ONE_STREAM_KINDS:
            self._is_done = True
            return
        self._decompressor = _DECOMPRESSORS[self._kind]()
        self._pending = rest


def _unpack_to_break(decompressor: Any, data: bytes) -> bytes:
    """What ``data`` holds before the byte that breaks it (a wrong checksum at a `.tar.gz`'s end breaks its last): zlib
    raises for the whole piece and drops that. No more than the failed call was to return."""
    out = bytearray()
    try:
        for at in range(len(data)):
            out += decompressor.decompress(data[at : at + 1])
    except zlib.error:
        pass
    return bytes(out)


class _MemberBytes:
    """At most ``size`` bytes of ``source``; a short read (the archive broke) ends it."""

    def __init__(self, source: Any, size: int) -> None:
        self._source, self._left = source, size

    def read(self, size: int) -> bytes:
        size = min(size, self._left)
        if size <= 0:
            return b""
        piece = self._source.read(size)
        self._left = self._left - len(piece) if len(piece) == size else 0
        return piece


class _TimedRaw:
    """A plain tar's raw file: an empty read checks the limits, as `_Unpacked` does."""

    def __init__(self, raw: BinaryIO, limits: ArchiveLimits) -> None:
        self._raw, self._limits = raw, limits

    def read(self, size: int = -1) -> bytes:
        piece = self._raw.read(size)
        if not piece and size:
            self._limits.check_limits()
        return piece


class _HeaderBudget:
    """What one tar's long names and pax headers keep in memory, and the archive's limits."""

    def __init__(self, limits: ArchiveLimits) -> None:
        self.limits = limits
        self._for_member = self._for_archive = 0
        #: A header before this one named the member: tarfile lets the first win, so a later name is not kept.
        self.is_named = False

    def start_member(self) -> None:
        self._for_member = 0
        self.is_named = False

    def count_kept(self, size: int, *, is_global: bool = False) -> None:
        if is_global:
            self._for_archive += size
        else:
            self._for_member += size
        if self._for_archive + self._for_member > _MAX_TAR_KEPT_BYTES:
            raise ArchiveOverLimit


class _KeptHeader:
    """Hands tarfile ``kept`` in place of the header block it is about to read, once, then its own stream again. Newer
    patch versions read the block in several pieces, all from this object: the last one is empty."""

    def __init__(self, tar: Any, kept: bytes) -> None:
        self._tar, self._stream, self._kept = tar, tar.fileobj, io.BytesIO(kept)
        tar.fileobj = self

    def read(self, size: int) -> bytes:
        self._tar.fileobj = self._stream
        return self._kept.read(size)


class _BoundedTarInfo(tarfile.TarInfo):
    """A tar header that keeps little of a long-name or pax block, refuses one over `_MAX_TAR_HEADER_BYTES`, and
    steps over a sparse file's map: kept, a crafted one takes hundreds of MB. Such a member is read as it is stored,
    holes left out.

    The `_proc_*` hooks, `_block` and `_sparse_structs` are tarfile's own private names. The four hooks replaced here
    are the same from 3.10.0 to 3.14.7, each returning the member to go on with, or None. `_block` of a size below 0 is
    a negative number in older patch versions and `InvalidHeaderError` in newer ones; what tarfile makes of a pax record
    that is malformed differs too, so `_keep_pax_records` hands it all of that."""

    budget: _HeaderBudget  # set for each archive (`_open_tar`)

    def _proc_member(self, tar: Any) -> Any:
        # All of it in this one hook: each header of a chain is a call inside the last one's, and Python stops at 1000.
        if self.type in _TAR_LONG_HEADERS:
            if self.size > _MAX_TAR_HEADER_BYTES:
                raise ArchiveOverLimit
            self.budget.limits.check_limits()  # a chain of them is one entry to the caller
            _KeptHeader(tar, self._read_kept(tar))
        return super()._proc_member(tar)

    def _read_kept(self, tar: Any) -> bytes:
        block, budget = tar.fileobj.read(self._block(self.size)), self.budget
        if self.type == tarfile.GNUTYPE_LONGLINK:  # a link's target is not used
            return b""
        is_global = self.type == tarfile.XGLTYPE
        if self.type == tarfile.GNUTYPE_LONGNAME:
            kept = b"" if budget.is_named else block.split(b"\0", 1)[0]
            budget.is_named = True
        else:
            kept, has_name = _keep_pax_records(block, should_keep_name=is_global or not budget.is_named)
            budget.is_named |= has_name and not is_global
        budget.count_kept(len(kept), is_global=is_global)
        return kept

    def _proc_sparse(self, tarfile: Any) -> Any:  # GNU's own format: its map goes on in blocks after the header
        _, has_more, _ = self._sparse_structs
        del self._sparse_structs
        while has_more:
            has_more = bool(tarfile.fileobj.read(_TAR_BLOCK)[504])
        self.offset_data = tarfile.fileobj.tell()
        tarfile.offset = self.offset_data + self._block(self.size)
        return self  # its size stays the stored one

    def _proc_gnusparse_01(self, next: Any, pax_headers: Any) -> None:
        """Sparse format 0.1: the map is one pax field, `0,512,1024,512`. Its numbers are read, as tarfile does (one
        that is none breaks the archive), and not kept."""
        numbers = pax_headers["GNU.sparse.map"]
        start = 0
        while (comma := numbers.find(",", start)) >= 0:
            int(numbers[start:comma])
            start = comma + 1
        int(numbers[start:])
        next.sparse = []

    def _proc_gnusparse_10(self, next: Any, pax_headers: Any, tarfile: Any) -> None:
        """Sparse format 1.0: the map is lines of digits before the data, `count` then two for each piece."""
        pending, lines_left = b"", 1
        is_count_read = False
        while lines_left > 0:
            block = tarfile.fileobj.read(_TAR_BLOCK)
            if not block or len(pending) > _MAX_NUMBER_BYTES:
                raise ArchiveCutShort
            *numbers, pending = (pending + block).split(b"\n")
            for number in numbers:
                if lines_left <= 0:
                    break
                value = int(number)
                lines_left -= 1
                if not is_count_read:
                    is_count_read, lines_left = True, 2 * value
        next.offset_data = tarfile.fileobj.tell()
        next.sparse = []


def _keep_pax_records(block: bytes, *, should_keep_name: bool) -> tuple[bytes, bool]:
    """The records of a pax header a member's name or place depends on, and whether one is a name. From a malformed
    one on, all of them: that is for tarfile to refuse."""
    kept: dict[bytes, bytes] = {}
    pieces: list[bytes] = []
    at, has_name = 0, False
    while at < len(block) and block[at]:
        match = _PAX_RECORD.match(block, at)
        length = int(match[1]) if match else 0
        record = block[at : at + length]
        keyword, equals, _ = record[match.end() - at :].partition(b"=") if match else (b"", b"", b"")
        if length < 5 or len(record) < length or not keyword or not equals or record[-1:] != b"\n":
            return b"".join((*kept.values(), *pieces, block[at:])), has_name
        has_name |= keyword in _PAX_NAMES
        if keyword in _PAX_REPEATED:
            pieces.append(record)
        elif keyword in _PAX_KEPT and (should_keep_name or keyword not in _PAX_NAMES):
            if keyword != b"hdrcharset" or keyword not in kept:  # of these, the first one counts
                kept[keyword] = record
        at += length
    return b"".join((*kept.values(), *pieces)), has_name


def _open_tar(stream: Any, limits: ArchiveLimits) -> tarfile.TarFile:
    tarinfo = type("_ArchiveTarInfo", (_BoundedTarInfo,), {"budget": _HeaderBudget(limits)})
    return tarfile.open(fileobj=stream, mode="r|", tarinfo=tarinfo)


def _read_tar_entries(tar: tarfile.TarFile, limits: ArchiveLimits) -> Iterator[tarfile.TarInfo]:
    """A stream-mode tar's entries, one at a time: `tar.members` is cleared each
    step (stream mode keeps every entry, 2M empty members held 728 MB) and the
    limits are checked between entries."""
    while True:
        limits.check_limits()
        tar.tarinfo.budget.start_member()
        info = tar.next()
        tar.members.clear()
        if info is None:
            return
        yield info


def _open_tar_member(tar: tarfile.TarFile, info: tarfile.TarInfo) -> _MemberBytes:
    """A member's stored bytes through the tar's own stream, not `extractfile`: that one raises on a short read and
    drops the bytes it already had. A sparse file's ``size`` is its size unpacked, so its place in the tar says."""
    return _MemberBytes(tar.fileobj, tar.offset - info.offset_data if info.issparse() else info.size)


def _read_archive_members(
    path: str | BinaryIO, kind: str, limits: ArchiveLimits, *, should_read_plain: bool = False
) -> Iterator[ArchiveMember]:
    """Every member of a tar, zip or compressed tar, or the one stream of a
    plain `.gz`/`.bz2`/`.xz`. A ``stream`` of ``None`` means its bytes are plain in the file's raw bytes (a stored zip member, a
    plain tar's member) and ``should_read_plain`` is off. One level deep. Raises
    ``ArchiveCutShort`` after the last byte it could read when the archive
    breaks early, ``ArchiveOverLimit`` past ``limits``. ``path`` may be an open
    binary file (the output sweep)."""
    if isinstance(path, str):
        with open(path, "rb") as raw:
            yield from _read_archive_members(raw, kind, limits, should_read_plain=should_read_plain)
        return
    reader = _MEMBER_READERS.get(kind)
    if reader is not None:
        yield from reader(path, limits, should_read_plain)
        return
    name = os.path.basename(getattr(path, "name", "") or "").rsplit(".", 1)[0]
    yield from _read_compressed(path, kind, name, limits)


def _read_compressed(raw: BinaryIO, kind: str, name: str, limits: ArchiveLimits) -> Iterator[ArchiveMember]:
    unpacked = _Unpacked(raw, kind, limits)
    try:
        tar = _open_tar(unpacked, limits)
    except tarfile.ReadError:
        tar = None
    if tar is not None and tar.firstmember is None:
        tar.close()  # opens as an empty tar when the content starts with a zero block: read it plain
        tar = None
    if tar is None:
        raw.seek(0)
        unpacked = _Unpacked(raw, kind, limits)
        yield ArchiveMember(name, unpacked, is_whole_file=True)
    else:
        with tar:
            for info in _read_tar_entries(tar, limits):
                if info.isfile():
                    yield ArchiveMember(info.name, _open_tar_member(tar, info))
    if unpacked.is_cut:
        raise ArchiveCutShort


def _read_tar_members(raw: BinaryIO, limits: ArchiveLimits, should_read_plain: bool) -> Iterator[ArchiveMember]:
    """A plain tar's members, each as it is read. When only their names are, a break ends them without a
    finding: its bytes, member contents included, are already in the raw scan."""
    try:
        with _open_tar(_TimedRaw(raw, limits), limits) as tar:
            for info in _read_tar_entries(tar, limits):
                if info.isfile():
                    yield ArchiveMember(info.name, _open_tar_member(tar, info) if should_read_plain else None)
    except tarfile.TarError:
        if should_read_plain:
            raise ArchiveCutShort from None


from .unpack_zip import read_zip_members  # noqa: E402 -- it reads members with the classes above

_MEMBER_READERS = {"zip": read_zip_members, "tar": _read_tar_members}
