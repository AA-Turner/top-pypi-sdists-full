"""What a zip holds: its members from its own directory, a piece of it at a time, so no zip costs the job much memory."""

from __future__ import annotations

import heapq
import io
import lzma
import struct
import zipfile
import zlib
from array import array
from typing import Any, BinaryIO, Iterator, NamedTuple

from probe.generated.units import BYTES_PER_KIB, BYTES_PER_MIB

from .unpack import ArchiveCutShort, ArchiveLimits, ArchiveMember, _MemberBytes, _Unpacked

_LOCAL = struct.Struct("<4sHHHHHIIIHH")
_LOCAL_HEAD = b"PK\x03\x04"
_SIZE_IN_ZIP64 = 0xFFFFFFFF
_MAX_CHAR_BYTES = 4  # UTF-8's longest
#: Where a header may follow a member's bytes: at once, or after its CRC and sizes (4 or 8 bytes each, with or without a
#: mark of 4 before them).
_NEXT_HEADER_AT = (0, 12, 16, 20, 24)
_STORED, _DEFLATED, _BZIP2, _LZMA, _ZSTD = 0, 8, 12, 14, 93
_IS_ENCRYPTED, _SIZES_AFTER_DATA, _IS_PATCH, _IS_STRONGLY_ENCRYPTED, _UTF8_NAME = 0x01, 0x08, 0x20, 0x40, 0x800

_ENTRY_BYTES = 46
#: Where a directory entry says how long its name, extra field and comment are.
_ENTRY_LENGTHS, _ENTRY_LENGTHS_AT = struct.Struct("<HHH"), 28
#: The directory bytes given to `zipfile` at once: it makes one object per member, before a clock is read (1.3M
#: members in one go: 7 s, 450 MB).
_PIECE_BYTES = 256 * BYTES_PER_KIB
#: The directory bytes read whatever the time left (about 100,000 names, under a second): a small zip's names are
#: always checked, a huge one's stop at the clock.
_UNTIMED_BYTES = 8 * BYTES_PER_MIB
_END = struct.Struct("<4s4H2LH")
#: Entries sorted in memory at once, for a directory that is not in the file's order.
_SORTED_AT_ONCE = 16_384


def read_zip_members(raw: BinaryIO, limits: ArchiveLimits, should_read_plain: bool) -> Iterator[ArchiveMember]:
    try:
        yield from _read_listed_members(raw, limits, should_read_plain)
    except zipfile.BadZipFile:  # no directory (cut short), or one that breaks or hides members: what it listed was read
        raw.seek(0)
        yield from _walk_local_headers(raw, limits, should_read_plain)


def _read_listed_members(raw: BinaryIO, limits: ArchiveLimits, should_read_plain: bool) -> Iterator[ArchiveMember]:
    """Every member the directory lists, by the place, size and method it gives. One that cannot be read (encrypted,
    an unknown method, bytes that are not what it promises) still has its name checked, and the archive ends as cut
    short once the others are read. A directory the members' own headers contradict raises `BadZipFile`: another tool
    may unpack what it hides. Past the clock a stored member's name is still checked, not its header; the
    read then ends as over its limit."""
    start, size, shift, is_empty = _find_directory(raw)
    places = _Places()
    is_broken = has_hidden = False
    is_first_listed = is_empty
    for info in _read_directory(raw, start, size, limits):
        at = info.header_offset + shift
        is_encrypted = bool(info.flag_bits & (_IS_ENCRYPTED | _IS_PATCH | _IS_STRONGLY_ENCRYPTED))
        is_named_folder = info.filename.endswith("/")  # `is_dir()` breaks on an empty name before Python 3.11
        is_folder = is_named_folder and not info.file_size
        header = None if limits.is_past() else _find_member(raw, info, at)
        is_first_listed |= at == 0
        has_hidden |= header is None or header.is_hiding or (is_named_folder and not is_folder)
        places.add(at, at if header is None else raw.tell() + info.compress_size)
        if is_folder or (info.compress_type == _STORED and not is_encrypted and not should_read_plain):
            if not is_folder:
                yield ArchiveMember(info.filename, None)
            continue
        limits.check_limits()
        stream = None if is_encrypted or header is None else _open_member(raw, info, limits)
        yield ArchiveMember(info.filename, stream)
        is_broken |= stream is None or stream.is_cut or not header.is_named_alike
    if has_hidden or not is_first_listed:  # the file starts with a member, or it would be no zip to us
        raise zipfile.BadZipFile("the directory hides something")
    unlisted_at = _find_unlisted_member(raw, places, start, limits)
    if unlisted_at is not None:
        raw.seek(unlisted_at)
        yield from _walk_local_headers(raw, limits, should_read_plain)
    # `zipfile` refuses members that overlap too: a bomb's way to use the same bytes again.
    if is_broken or places.has_overlap(start):
        raise ArchiveCutShort


def _find_directory(raw: BinaryIO) -> tuple[int, int, int, bool]:
    """``(start, size, shift, is_empty)``; ``shift``: how far the zip sits from the start of the file (data before
    it); ``is_empty``: the file is an end record and nothing else.

    `zipfile._EndRecData`, the stdlib's own reader (comments, zip64), is private and differs between patch versions.
    It returns None, or a list whose `_ECD_*` places are the same in all of them, or raises OSError or `BadZipFile`
    (newer ones for more broken zip64 records). In a zip64 file (its signature is then `stringEndArchive64`) the
    location is the zip64 record's since the fix for CVE-2025-8291, and the plain end record's before it (3.12.3): the
    directory ends at the first of the two."""
    try:
        end = zipfile._EndRecData(raw)
    except OSError:
        end = None
    if not end:
        raise zipfile.BadZipFile("no directory")
    size, offset, ends_at = end[zipfile._ECD_SIZE], end[zipfile._ECD_OFFSET], end[zipfile._ECD_LOCATION]
    if end[zipfile._ECD_SIGNATURE] == zipfile.stringEndArchive64:
        raw.seek(ends_at)
        if raw.read(4) == zipfile.stringEndArchive:
            ends_at -= zipfile.sizeEndCentDir64 + zipfile.sizeEndCentDir64Locator
    if ends_at < size:
        raise zipfile.BadZipFile("a directory bigger than the file")
    return ends_at - size, size, ends_at - size - offset, ends_at == 0


def _read_directory(raw: BinaryIO, start: int, size: int, limits: ArchiveLimits) -> Iterator[zipfile.ZipInfo]:
    """The directory's entries as `zipfile` reads them (zip64, name encodings): it is given one piece at a time, as
    the directory of a zip with nothing else in it."""
    at, left = start, size
    while left > 0:
        if size - left > _UNTIMED_BYTES:
            limits.check_limits()
        raw.seek(at)
        piece = bytearray()
        while left > 0 and len(piece) < _PIECE_BYTES:
            head = raw.read(min(_ENTRY_BYTES, left))
            if len(head) < _ENTRY_BYTES:
                raise zipfile.BadZipFile("a directory cut short")
            length = sum(_ENTRY_LENGTHS.unpack_from(head, _ENTRY_LENGTHS_AT))
            piece += head + raw.read(min(length, left - _ENTRY_BYTES)).ljust(length, b"\0")
            left -= _ENTRY_BYTES + length
        at = raw.tell()
        # A last, blank entry: `zipfile` looks for a zip64 mark right before the end record.
        piece += b"PK\x01\x02".ljust(_ENTRY_BYTES, b"\0")
        end = _END.pack(b"PK\x05\x06", 0, 0, 0, 0, len(piece), 0, 0)
        with zipfile.ZipFile(io.BytesIO(bytes(piece) + end)) as part:
            entries = part.infolist()
        yield from entries[:-1]
    if left < 0:
        raise zipfile.BadZipFile("its last entry runs past the directory")


class _LocalHeader(NamedTuple):
    """What a member's own header says beside its directory entry."""

    #: False: `zipfile` refuses the member; it is still read.
    is_named_alike: bool
    #: Another method or size (0: some tools leave it out): a tool that reads this header unpacks something the directory does not list.
    is_hiding: bool


def _find_member(raw: BinaryIO, info: zipfile.ZipInfo, at: int) -> _LocalHeader | None:
    """Moves to the member's bytes. None: no member is there."""
    if at < 0:
        return None
    raw.seek(at)
    head = raw.read(_LOCAL.size)
    if len(head) < _LOCAL.size or head[:4] != _LOCAL_HEAD:
        return None
    _, _, flags, method, _, _, _, packed_size, _, name_len, extra_len = _LOCAL.unpack(head)
    # Longer than the listed one can be in any encoding: it is not read, or many entries on one header take minutes.
    can_match = name_len <= _MAX_CHAR_BYTES * len(info.orig_filename)
    name = raw.read(name_len) if can_match else b""
    raw.seek(at + _LOCAL.size + name_len + extra_len)
    has_size = not flags & _SIZES_AFTER_DATA and packed_size != _SIZE_IN_ZIP64
    is_hiding = method != info.compress_type or (has_size and packed_size not in (0, info.compress_size))
    try:
        text = name.decode("utf-8" if flags & _UTF8_NAME else "cp437")
        is_named_alike = can_match and text == info.orig_filename
    except UnicodeDecodeError:
        is_named_alike = False
    return _LocalHeader(is_named_alike, is_hiding)


def _find_unlisted_member(raw: BinaryIO, places: _Places, directory_start: int, limits: ArchiveLimits) -> int | None:
    """Where a member sits right after a listed one and no entry names it: a tool that reads the zip as a stream unpacks
    it. An empty one is filler (Android's tools fill gaps with them): what follows it is looked at."""
    for at, end in places.read_gaps(directory_start):
        while end - at > _LOCAL.size:
            limits.check_limits()
            raw.seek(at)
            window = raw.read(min(end - at, _NEXT_HEADER_AT[-1] + _LOCAL.size))
            skip = next((skip for skip in _NEXT_HEADER_AT if window.startswith(_LOCAL_HEAD, skip)), None)
            if skip is None or len(window) < skip + _LOCAL.size:
                break
            _, _, flags, _, _, _, _, packed_size, _, name_len, extra_len = _LOCAL.unpack_from(window, skip)
            if packed_size or flags & _SIZES_AFTER_DATA:
                return at + skip
            at += skip + _LOCAL.size + name_len + extra_len
    return None


def _open_member(raw: BinaryIO, info: zipfile.ZipInfo, limits: ArchiveLimits) -> _CheckedBytes | None:
    source = _MemberBytes(raw, info.compress_size)
    if info.compress_type == _STORED:
        return _CheckedBytes(source, info, limits, is_counting=False)
    unpacked = _unpack_member(source, info.compress_type, limits)
    return None if unpacked is None else _CheckedBytes(unpacked, info, limits, is_counting=True)


def _unpack_member(source: Any, method: int, limits: ArchiveLimits) -> _Unpacked | None:
    """A compressed member's stream; None: a method this Python cannot read, or a broken start."""
    if method == _DEFLATED:
        return _Unpacked(source, "deflate", limits)
    if method == _BZIP2:
        return _Unpacked(source, "zip-bz2", limits)
    try:
        if method == _LZMA:
            return _Unpacked(source, "zip-lzma", limits, _make_lzma_decompressor(source, limits))
        if method == _ZSTD:
            from compression import zstd  # Python 3.14, whose `zipfile` reads it too

            return _Unpacked(source, "zip-zstd", limits, zstd.ZstdDecompressor())
    except (ImportError, IndexError, struct.error, lzma.LZMAError, ValueError):
        pass
    return None


def _make_lzma_decompressor(source: Any, limits: ArchiveLimits) -> lzma.LZMADecompressor:
    """A zip's lzma member: a 4-byte header (version, properties size), the LZMA1 properties (lc/lp/pb byte,
    dictionary size), then the raw stream."""
    _, props_size = struct.unpack("<HH", source.read(4))
    props = source.read(props_size)
    # A match never reaches further back than what came out, so a bigger dictionary is never needed.
    dict_size = min(int.from_bytes(props[1:5], "little"), limits.max_bytes)
    lzma_filter = {"id": lzma.FILTER_LZMA1, "dict_size": max(dict_size, 4096),
                   "lc": props[0] % 9, "lp": props[0] // 9 % 5, "pb": props[0] // 45}  # fmt: skip
    return lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=[lzma_filter])


class _CheckedBytes:
    """A member's bytes. ``is_cut``, once they are read: they are not the ones the directory promises (its CRC-32, or
    more of them than it says).
    ``is_counting``: the source counts them against the limits itself."""

    def __init__(self, source: Any, info: zipfile.ZipInfo, limits: ArchiveLimits, *, is_counting: bool) -> None:
        self._source, self._info, self._limits, self._is_counting = source, info, limits, is_counting
        self._crc = self._size = 0
        self.is_cut = False

    def read(self, size: int) -> bytes:
        if self._limits.is_over:
            return b""
        piece = self._source.read(size)
        self._crc = zlib.crc32(piece, self._crc)
        self._size += len(piece)
        if not self._is_counting:
            self._limits.count_bytes(len(piece))
        if not piece and size:
            self.is_cut = self._crc != self._info.CRC or self._size > self._info.file_size
        return piece


class _Places:
    """Where each member starts and ends in the file, 16 bytes a member."""

    def __init__(self) -> None:
        self._starts, self._ends = array("q"), array("q")  # an end is kept negative: of two at one place, the longer first
        self._is_ordered = True

    def add(self, start: int, end: int) -> None:
        start, end = (max(-1, min(at, 1 << 62)) for at in (start, end))
        self._is_ordered &= not self._starts or start > self._starts[-1]
        self._starts.append(start)
        self._ends.append(-end)

    def has_overlap(self, directory_start: int) -> bool:
        last_end = -1
        for start, end in self._read_in_order():
            if last_end > start:
                return True
            last_end = -end
        return last_end > directory_start

    def read_gaps(self, directory_start: int) -> Iterator[tuple[int, int]]:
        """``(start, end)`` of the bytes between one member and the next, and between the last and the directory."""
        last_end = None
        for start, end in self._read_in_order():
            if last_end is not None and start > last_end:
                yield last_end, start
            last_end = max(last_end or 0, -end)
        if last_end is not None and directory_start > last_end:
            yield last_end, directory_start

    def _read_in_order(self) -> Iterator[tuple[int, int]]:
        if self._is_ordered:
            return zip(self._starts, self._ends)
        runs = []
        for at in range(0, len(self._starts), _SORTED_AT_ONCE):
            piece = slice(at, at + _SORTED_AT_ONCE)
            rows = sorted(zip(self._starts[piece], self._ends[piece]))
            runs.append((array("q", (row[0] for row in rows)), array("q", (row[1] for row in rows))))
        return heapq.merge(*(zip(starts, ends) for starts, ends in runs))


def _walk_local_headers(raw: BinaryIO, limits: ArchiveLimits, should_read_plain: bool) -> Iterator[ArchiveMember]:
    """A zip with no directory: its members from the header before each, unpacked to wherever they break. One whose
    sizes follow its data (a zip written to a pipe) is the last this can find. It never ends clean."""
    while True:
        limits.check_limits()
        head = raw.read(_LOCAL.size)
        if len(head) < _LOCAL.size or head[:4] != _LOCAL_HEAD:
            break
        _, _, flags, method, _, _, _, packed_size, _, name_len, extra_len = _LOCAL.unpack(head)
        name = raw.read(name_len).decode("utf-8" if flags & _UTF8_NAME else "cp437", "replace")
        raw.read(extra_len)
        is_sized = not flags & _SIZES_AFTER_DATA
        start = raw.tell()
        if method == _STORED:
            if not name.endswith("/"):
                yield ArchiveMember(name, _MemberBytes(raw, packed_size) if should_read_plain and is_sized else None)
        else:
            yield ArchiveMember(name, _unpack_member(_MemberBytes(raw, packed_size) if is_sized else raw, method, limits))
        if not is_sized:
            break
        raw.seek(start + packed_size)
    raise ArchiveCutShort
