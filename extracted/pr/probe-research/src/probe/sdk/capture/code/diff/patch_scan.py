"""PatchScanner: does a section of the patch carry something that looks like a key? It reads what is sent and nothing
else: added, removed and context lines (agent feedback C1), or both versions of a binary file."""

from __future__ import annotations

import io
import json
import re
import time
from dataclasses import dataclass, field, replace
from functools import partial

from probe.sdk import secret_gate

from ....held_files import HeldFile, HeldMembers, HoldCause, find_policy_hold, is_block_policy_on, mask_path
from ..archive_scan import scan_archive
from ..archive_scan.unpack import ArchiveLimits, _get_archive_kind
from ..content_gate import (
    _COOKIE_JAR,
    _COOKIE_JAR_HEADS,
    _UNREADABLE_ARCHIVE,
    ARCHIVE_EXPAND_MAX_BYTES,
    FILE_SCAN_BUDGET_ENV,
    FILE_SCAN_BUDGET_SEC,
    SNAPSHOT_SCAN_BUDGET_ENV,
    SNAPSHOT_SCAN_BUDGET_SEC,
    _budget_seconds,
)
from ..scanners.python_tokens import PythonFile
from ..scanners.source_code import WITHHELD_LINES_MAX, _ScanOutOfTime, credential_rules
from .patch import PatchSection
from .repository import GitUnreadable, RepositoryReader

#: The diff's own layers around a file: gzip, then the patch.
_DIFF_DEPTH = 2
#: The rule of a file Probe can read, held because the diff with it in is too big for the policy's check.
_OVER_POLICY_SIZE = "the code changes exceed the inspection size limit"
#: Bytes no text has, in any language. Compressed data has one in every 11 bytes or so, and a tar's headers are full of them.
_CONTROL_BYTE = re.compile(rb"[\0-\x08\x0b\x0e-\x1a]")
_LONE_CR = re.compile(rb"\r(?!\n)")
_HUNK = re.compile(rb"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@$")


@dataclass
class _View:
    """One side of a section as text, and each of its lines' numbers in the file."""

    text: bytearray
    numbers: list[int]
    #: The view's own lines (1-based) that the change removes.
    removed: set[int] = field(default_factory=set)

    def add(self, line: bytes, number: int, *, is_removed: bool = False) -> None:
        self.text += line + b"\n"
        self.numbers.append(number)
        if is_removed:
            self.removed.add(len(self.numbers))


@dataclass
class _Hits:
    """What looks like a key in one section: the rules, and where in the file as it is now."""

    rules: set[str] = field(default_factory=set)
    lines: set[int] = field(default_factory=set)
    #: One is, or may be, in what the change removes.
    is_in_removed: bool = False
    #: An archive's: the files inside it.
    members: HeldMembers = HeldMembers()


class PatchScanner:
    """One snapshot's scan. Each file has its own time and every rule (#2000); opening compressed files also shares one
    budget. Past either, or past the capture's ``deadline``, a file is held, never sent unread."""

    def __init__(self, reader: RepositoryReader, *, deadline: float) -> None:
        #: The opt-in policy's own check opens the whole diff and refuses it past this size.
        self._policy_room = secret_gate.policy().max_bytes
        self._reader = reader
        self._file_budget = _budget_seconds(FILE_SCAN_BUDGET_ENV, FILE_SCAN_BUDGET_SEC)
        self._deadline = deadline
        budget = _budget_seconds(SNAPSHOT_SCAN_BUDGET_ENV, SNAPSHOT_SCAN_BUDGET_SEC)
        self._archive_deadline = min(deadline, time.monotonic() + budget)

    def scan(self, section: PatchSection, *, timeout: float = float("inf")) -> HeldFile | None:
        """What holds the change back (rule names and lines, never a value, D4), or None for one that may be sent."""
        if not section.change.file_oids:
            return None
        return self._find_key(section, timeout) or self._find_policy_hold(section)

    def _find_key(self, section: PatchSection, timeout: float) -> HeldFile | None:
        shown = mask_path(section.change.path)
        name = section.change.path.rsplit("/", 1)[-1]
        started = time.monotonic()
        deadline = min(self._deadline, started + min(timeout, self._file_budget))
        try:
            if started >= deadline:
                raise _ScanOutOfTime
            is_read_whole = section.is_binary or self._is_archive_as_text(section)
            hits = (self._scan_versions if is_read_whole else self._scan_lines)(section, name, deadline)
        except _ScanOutOfTime:
            return HeldFile(shown, HoldCause.SCAN_TIME, seconds=time.monotonic() - started)
        if not hits.rules:
            return None
        return HeldFile(
            shown, HoldCause.CONTENT, tuple(sorted(hits.rules)), tuple(sorted(hits.lines)[:WITHHELD_LINES_MAX]),
            is_unread=hits.rules <= {"inspection-failed", _UNREADABLE_ARCHIVE}, members=hits.members,
            is_in_removed=hits.is_in_removed,
        )

    def _is_archive_as_text(self, section: PatchSection) -> bool:
        """Did git write an archive's change as lines (`*.gz diff` in `.gitattributes`)? The file's first bytes say. They
        are read only for lines with a control byte (git's own, all a move has, have none): each read is a git command."""
        if not _CONTROL_BYTE.search(section.data):
            return False
        blobs = self._reader.read_blobs(section.change.file_oids).values()
        return any(_get_archive_kind(raw[:4096]) is not None for raw in blobs)

    def _find_policy_hold(self, section: PatchSection) -> HeldFile | None:
        """The opt-in policy's answer for this one file: asked of the whole diff, it would keep every change here."""
        if not is_block_policy_on():
            return None
        blobs = self._reader.read_blobs(section.change.file_oids).values()
        holds = (find_policy_hold(section.change.path, raw, depth=_DIFF_DEPTH) for raw in blobs)
        found = next((hold for hold in holds if hold is not None), None)
        if found is None and len(section.data) > self._policy_room:
            return HeldFile(mask_path(section.change.path), HoldCause.POLICY, (_OVER_POLICY_SIZE,))
        if found is None:
            self._policy_room -= len(section.data)
        return found

    def _scan_versions(self, section: PatchSection, name: str, deadline: float) -> _Hits:
        """A binary file's patch holds pieces of both versions, so both are read whole, archives opened. The files
        inside named are the new version's; the old one's, with no lines, when only that holds a key."""
        hits = _Hits()
        for oid, raw in self._reader.read_blobs(section.change.file_oids).items():
            is_new = oid == section.change.new_file_oid
            found = set(credential_rules(raw, name, deadline=deadline, python=PythonFile(partial(bytes, raw))))
            if _is_cookie_jar(raw):
                found.add(_COOKIE_JAR)
            hits.rules |= found
            hits.is_in_removed |= bool(found) and not is_new
            kind = _get_archive_kind(raw[:4096])
            if kind is None:
                continue
            limits = ArchiveLimits(ARCHIVE_EXPAND_MAX_BYTES, min(deadline, self._archive_deadline))
            # What the raw bytes show already is read again only to say which file inside has it.
            scan = scan_archive(io.BytesIO(raw), kind, limits, should_read_plain=bool(found))
            hits.rules |= scan.rules
            hits.is_in_removed |= (bool(scan.rules) or scan.is_over) and not is_new
            if scan.is_over and not hits.rules:
                raise _ScanOutOfTime
            hits.lines |= set(scan.lines) if is_new else set()
            hits.members = _pick_members(hits.members, scan.members, is_new=is_new)
        return hits

    def _scan_lines(self, section: PatchSection, name: str, deadline: float) -> _Hits:
        hits = _Hits()
        old, new = _build_views(section.data)
        for view in (new,) if old.text == new.text else (new, old):
            if not view.text:
                continue
            found, reach = set(), set()
            oid = section.change.new_file_oid if view is new else section.change.old_file_oid
            python = PythonFile(partial(self._read_version, oid, deadline), view.numbers)
            rules = set(credential_rules(view.text, name, deadline=deadline, lines=found, reach=reach, python=python))
            if view is new:
                hits.lines |= {view.numbers[at - 1] for at in found if at <= len(view.numbers)}
            unplaced = rules & {"inspection-failed"}
            if name.lower().endswith(".ipynb"):
                # A cell's code is JSON text (`KEY = \"...\"`), one string a line: read it as the source it is.
                unplaced |= set(credential_rules(_decode_notebook_lines(view.text), name[:-6] + ".py", deadline=deadline))
            if _is_cookie_jar(view.text):
                unplaced.add(_COOKIE_JAR)
            hits.rules |= rules | unplaced
            if view is old:
                # A lone `\r` is a line to the scan and none to git: its lines are not these.
                is_placed = not unplaced and (not rules or _LONE_CR.search(view.text) is None)
                hits.is_in_removed = not is_placed or not reach.isdisjoint(view.removed)
        return hits

    def _read_version(self, oid: str | None, deadline: float) -> bytes | None:
        """The whole file a view is a piece of; None when it cannot be read in time."""
        if oid is None:
            return None
        try:
            return self._reader.read_blobs([oid], timeout=deadline - time.monotonic())[oid]
        except GitUnreadable:
            return None


def _pick_members(before: HeldMembers, found: HeldMembers, *, is_new: bool) -> HeldMembers:
    if not is_new:  # its lines are no lines of the file as it is now
        found = replace(found, named=tuple(replace(member, lines=()) for member in found.named))
    is_cut_short = before.is_cut_short or found.is_cut_short
    return replace(found if found.named else before, is_cut_short=is_cut_short)


def _is_cookie_jar(text: bytes | bytearray) -> bool:
    """A browser's cookie file by its first line, a byte-order mark before it or not."""
    return bytes(text[:4096]).lstrip(b"\xef\xbb\xbf \t\r\n").startswith(_COOKIE_JAR_HEADS)


def _build_views(patch: bytes) -> tuple[_View, _View]:
    """`(old, new)`: the file's lines this section carries, as they read before and after the change. An empty line
    keeps two hunks apart."""
    old, new = _View(bytearray(), []), _View(bytearray(), [])
    old_number = new_number = 0
    is_in_hunk = False
    for line in patch.split(b"\n"):
        hunk = _HUNK.match(line)
        if hunk is not None:
            old_number, new_number, is_in_hunk = int(hunk.group(1)), int(hunk.group(2)), True
            old.add(b"", old_number)
            new.add(b"", new_number)
        elif not is_in_hunk or line.startswith(b"diff --git "):
            is_in_hunk = False
        elif line[:1] in (b" ", b"-", b"+"):
            if line[:1] != b"+":
                old.add(line[1:], old_number, is_removed=line[:1] == b"-")
                old_number += 1
            if line[:1] != b"-":
                new.add(line[1:], new_number)
                new_number += 1
    return old, new


def _decode_notebook_lines(text: bytearray) -> bytes:
    decoded = []
    for line in bytes(text).split(b"\n"):
        try:
            value = json.loads(line.strip().rstrip(b","))
        except (ValueError, RecursionError):
            value = None
        decoded.append(value.rstrip("\n").encode("utf-8", "surrogatepass") if isinstance(value, str) else b"")
    return b"\n".join(decoded)
