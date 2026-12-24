"""scan_archive: which files inside a tar, zip or compressed file look like they hold a key, and on which lines. The
one reader an output upload and the code capture's gate both call; nothing is ever written to disk."""

from __future__ import annotations

import bisect
from dataclasses import dataclass, field
from typing import Any, BinaryIO

from ....held_files import MEMBERS_MAX, HeldMember, HeldMembers, make_member_name
from .unpack import ArchiveLimits, ArchiveOverLimit, _get_archive_kind, _read_archive_members

#: Archives whose member names are plain in the file's own bytes.
_PLAIN_NAME_KINDS = ("tar", "zip")
#: The start of a member read to tell text from bytes, which have no lines.
_TEXT_CHECK_BYTES = 8192


@dataclass
class ArchiveScan:
    """What the members hold. ``is_over``: a time or size limit ended the read."""

    rules: set[str] = field(default_factory=set)
    #: The lines of a compressed file that is no archive (`train.log.gz`): there is no member to name.
    lines: tuple[int, ...] = ()
    members: HeldMembers = HeldMembers()
    is_over: bool = False


class _Found:
    """The members with a hit: the first `MEMBERS_MAX` by name are kept, the others counted, so millions cost nothing."""

    def __init__(self) -> None:
        self._first: list[tuple[str, tuple[str, ...], tuple[int, ...]]] = []
        self._count = 0

    def add(self, name: str, rules: set[str], lines: set[int]) -> None:
        entry = (name, tuple(sorted(rules)), tuple(sorted(lines)))
        if entry in self._first:  # a zip with a broken directory is read twice
            return
        self._count += 1
        bisect.insort(self._first, entry)
        del self._first[MEMBERS_MAX:]

    def to_members(self, *, is_cut_short: bool) -> HeldMembers:
        named = tuple(HeldMember(make_member_name(name), rules, lines) for name, rules, lines in self._first)
        return HeldMembers(named, self._count - len(named), is_cut_short)


def scan_archive(
    source: str | BinaryIO,
    kind: str,
    limits: ArchiveLimits,
    *,
    is_vendor_only: bool = False,
    should_read_plain: bool = False,
) -> ArchiveScan:
    """Each member's name against the key-file names, and its bytes through the chunked scan, until ``limits``. An
    archive that breaks before its end (truncated, corrupt, encrypted) adds `_UNREADABLE_ARCHIVE` after the part
    before the break was scanned.

    ``is_vendor_only``: the vendor-shaped rules only (the output sweep, T51). ``should_read_plain``: also read what is
    plain in the file's own bytes (a plain tar's members, a zip's stored ones, their names). A caller that already
    scanned those bytes and found nothing leaves it off, so a clean archive is never read twice."""
    scan, found = ArchiveScan(), _Found()
    is_broken = False
    try:
        for member in _read_archive_members(source, kind, limits, should_read_plain=should_read_plain):
            name = member.name
            rules: set[str] = set()
            lines: set[int] = set()
            try:
                base = name.rsplit("/", 1)[-1]
                if _skip_reason(base) == "secret" or _in_secret_dir(name):
                    rules.add(_NAME_IN_ARCHIVE)
                if should_read_plain and kind in _PLAIN_NAME_KINDS:
                    rules |= find_vendor_shapes(name.encode("utf-8", "surrogateescape"))
                if member.stream is not None:
                    _scan_member(member.stream, base, limits, rules, lines, is_vendor_only=is_vendor_only)
            finally:  # a break or a limit keeps what this member showed before it
                scan.rules |= rules
                if member.is_whole_file:
                    scan.lines = tuple(sorted(lines))
                elif rules:
                    found.add(name, rules, lines)
    except ArchiveOverLimit:  # a byte or time limit, or a tar header over its cap
        limits.is_over = True
    except Exception:  # noqa: BLE001 -- corrupt, truncated, encrypted: not readable
        if not limits.is_over:  # a stream ended at a limit breaks tarfile too
            is_broken = True
            scan.rules.add(_UNREADABLE_ARCHIVE)
    scan.is_over = limits.is_over
    scan.members = found.to_members(is_cut_short=limits.is_over or is_broken)
    return scan


def _scan_member(
    stream: Any, base: str, limits: ArchiveLimits, rules: set[str], lines: set[int], *, is_vendor_only: bool
) -> None:
    """One member's bytes in overlapping chunks, like a big file's; ``rules`` and ``lines`` gain what each one shows."""
    carry = b""
    codec: str | None = None
    has_lines = False
    lines_before = 0
    while chunk := stream.read(_SCAN_CHUNK):
        if not carry:
            codec = _utf16_codec(chunk)
            # An archive in the archive is not opened, and a line of its raw bytes is no line of a file.
            head = chunk[:_TEXT_CHECK_BYTES].rstrip(b"\0")  # a sparse file's last block is padded
            has_lines = codec is not None or (b"\0" not in head and _get_archive_kind(chunk) is None)
        window = carry + chunk
        hits: set[int] = set()
        rules |= _chunk_rules(window, base, codec, is_vendor_only=is_vendor_only, lines=hits if has_lines else None)
        if hits:
            lines |= {lines_before + line for line in hits}
            lines.difference_update(sorted(lines)[WITHHELD_LINES_MAX:])
        carry = window[-_SCAN_OVERLAP:]
        if has_lines:
            lines_before += _count_lines(window, len(window) - len(carry), codec)
        limits.check_limits()


def _count_lines(window: bytes, end: int, codec: str | None) -> int:
    if codec is None:
        return window.count(b"\n", 0, end)
    return window[:end].decode(codec, "replace").count("\n")


from probe.sdk.capture.code.code import _in_secret_dir, _skip_reason  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.capture.code.content_gate import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    _NAME_IN_ARCHIVE,
    _SCAN_CHUNK,
    _SCAN_OVERLAP,
    _UNREADABLE_ARCHIVE,
)
from probe.sdk.capture.code.scanners.source_code import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    WITHHELD_LINES_MAX,
    _chunk_rules,
    _utf16_codec,
    find_vendor_shapes,
)
