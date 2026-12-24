"""What the output sweep holds back as a possible key: the checks, and the rows with no bytes that record each hold and
its end (`generated/held_outputs.py` reads them)."""

from __future__ import annotations

import io
import os
import time
from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import Any

from ....foundation.safe_warn import safe_warn as _diagnostics
from ....generated.held_outputs import (
    ENDED_PREFIX,
    HELD_PREFIX,
    KEEP_SECRETS,
    REPLACED,
    SKIPPED,
    OutputHold,
    fold_held_rows,
)
from ...artifact.kinds import ArtifactKind
from ...artifact.limits import SCAN_PREFIX_BYTES
from ...held_files import (
    FileHolds,
    HeldFile,
    HeldMembers,
    HoldCause,
    describe_ways_out,
    find_policy_hold,
    make_kept_meta,
    make_path_hold,
    mask_path,
)
from .. import code as _snapshot
from .queue import CAPTURE_OUTPUTS, OUTPUT_PREFIX
from .unfinished import list_queued_held_rows

#: An uploaded row's `meta.inspection`: an archive that could not be checked whole. The job says nothing about it (a
#: big checkpoint is one at every save); `probe run check` does.
PARTLY_CHECKED = {"inspection": "partial"}
#: The ledger's word for a held file: its bytes stay held, other bytes are looked at again.
_HELD_KEY = "held:"
#: The most time spent on which file inside an archive already found to hold a key: a big one may name some or none.
_NAMING_BUDGET_SEC = 1.0
#: The end of a path kept in a row's name when the whole one is no name Probe takes (over 1,024 bytes).
_NAME_TAIL_CHARS = 200
#: The most a close waits to be told what the run already holds, and the share of its time left that this may be.
_READ_SECONDS = 1.0
_READ_SHARE = 0.1
#: While a sweep goes on, its held files are named at most this often: each row stops the uploads going up in parallel.
_NAMING_EVERY_SECONDS = 1.0


@dataclass(frozen=True)
class OutputScan:
    """What one output file's bytes said."""

    hold: HeldFile | None = None
    #: An archive read only in part (corrupt, past the byte or time limit, or over 64 MiB, whose head alone is read):
    #: what was read is checked, and the file still goes up, marked `PARTLY_CHECKED` for `probe run check`.
    is_partial: bool = False


def make_name_hold(rel: str, size: int) -> HeldFile:
    """A credential file by its name: never read, so its digest is not known."""
    return HeldFile(mask_path(OUTPUT_PREFIX + rel), HoldCause.NAME, size=size)


def scan_output(rel: str, full: str, data: bytes, sha256: str, deadline: float) -> OutputScan:
    """The first thing that holds one output file back: a vendor-shaped key in its bytes or in an archive's members
    (T51 R2-A), a key in its path, or the opt-in policy."""
    shown = OUTPUT_PREFIX + rel
    found = _scan_bytes(data, deadline)
    if found.rules:
        hold = make_content_hold(
            rel, found.rules, found.lines, sha256=sha256, size=len(data), members=found.members
        )
    else:
        hold = make_path_hold(shown, checked=full, sha256=sha256, size=len(data)) or find_policy_hold(
            shown, data, sha256=sha256
        )
    return OutputScan(hold, found.is_partial)


@dataclass(frozen=True)
class _Found:
    """The vendor-shaped keys in one file's bytes: on its lines, or in an archive's members."""

    rules: set[str]
    lines: set[int]
    members: HeldMembers = HeldMembers()
    is_partial: bool = False


def _scan_bytes(data: bytes, deadline: float, *, is_head: bool = False) -> _Found:
    """The bytes themselves, then what an archive holds (`scan_archive`, the snapshot's byte and time limits). A
    credential-named member (`.env` inside a tarball) counts as a rule, as in the snapshot. A plain tar or a zip's
    stored members are in the first scan, so they are read one by one only to say which holds the key it found.
    ``is_head``: the first bytes of a bigger file, whose archive is opened for that alone."""
    lines: set[int] = set()
    rules = _snapshot.find_vendor_shapes(data, lines=lines)
    kind = _snapshot._get_archive_kind(data[:512])
    if kind is None or (is_head and not rules):
        return _Found(rules, lines, is_partial=kind is not None)
    allowed = min(
        _snapshot._budget_seconds(_snapshot.FILE_SCAN_BUDGET_ENV, _snapshot.FILE_SCAN_BUDGET_SEC),
        max(0.0, deadline - time.monotonic()),
    )
    if rules:
        allowed = min(allowed, _NAMING_BUDGET_SEC)
    limits = _snapshot.ArchiveLimits(_snapshot.ARCHIVE_EXPAND_MAX_BYTES, time.monotonic() + allowed)
    scan = _snapshot.scan_archive(
        io.BytesIO(data), kind, limits, is_vendor_only=True, should_read_plain=bool(rules)
    )
    found = rules | (scan.rules - {_snapshot._UNREADABLE_ARCHIVE})
    is_partial = not found and (scan.is_over or _snapshot._UNREADABLE_ARCHIVE in scan.rules)
    # A line of the archive's own bytes is no line of a file inside it: only a compressed file (`train.log.gz`) has any.
    return _Found(found, set(scan.lines), scan.members, is_partial)


def scan_head(rel: str, staged_path: str, size: int, deadline: float) -> OutputScan:
    """What a file going up in parts shows in its first `SCAN_PREFIX_BYTES`: a vendor-shaped key there holds it, as
    those bytes go up unredacted. A head that cannot be read counts as a hit."""
    try:
        with open(staged_path, "rb") as fh:
            found = _scan_bytes(fh.read(SCAN_PREFIX_BYTES), deadline, is_head=True)
    except OSError:
        found = _Found({"inspection-failed"}, set())
    if not found.rules:
        return OutputScan(None, found.is_partial)
    return OutputScan(make_content_hold(rel, found.rules, found.lines, size=size, members=found.members))


def make_content_hold(
    rel: str, rules: set[str], lines: Iterable[int] = (), *, size: int, sha256: str | None = None,
    members: HeldMembers = HeldMembers(),
) -> HeldFile:
    """A file whose bytes (or an archive member's) look like they hold a key."""
    return HeldFile(
        mask_path(OUTPUT_PREFIX + rel), HoldCause.CONTENT, tuple(sorted(rules)),
        tuple(sorted(lines)[: _snapshot.WITHHELD_LINES_MAX]), sha256, size, members=members,
    )


def make_ledger_key(hold: HeldFile, mtime_ns: int) -> str:
    """The ledger's word for ``hold``; a file never read is told by its size and time."""
    return f"{_HELD_KEY}{hold.sha256 or f'{hold.size}:{mtime_ns}'}"


def parse_ledger_key(key: str) -> tuple[str | None, int | None]:
    """``(sha256, size)`` of a `make_ledger_key`: the one it was made from."""
    size, is_size, _mtime = key.removeprefix(_HELD_KEY).partition(":")
    return (None, int(size)) if is_size else (size, None)


def is_held_key(key: str | None) -> bool:
    return key is not None and key.startswith(_HELD_KEY)


def describe_output_holds(run_id: str, holds: FileHolds) -> str:
    """The job's one line about them: each file, its rule and lines, and the two ways to send it."""
    return (
        f"probe: did not upload {len(holds.held)} output file(s) that may hold a credential: {holds.describe_held()}. "
        + describe_ways_out(run_id, holds.held[0].path)
    )


def make_ended_row(
    path: str, how: str, *, sha256: str | None = None, size: int | None = None, why: str | None = None,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The row that ends a hold (`generated/held_outputs.py`): ``how``, for which bytes. ``meta``: whose hold it is."""
    ended = {"path": path, "how": how, "sha256": sha256, "size": size, "why": why}
    known = {key: value for key, value in ended.items() if value is not None}
    return _make_row(ENDED_PREFIX, path.rstrip("/"), {**(meta or {}), "ended": known})


def fetch_held_rows(client: Any, run_id: str) -> list[dict]:
    """The run's rows about held files, oldest first."""
    rows = client.list_run_artifacts(run_id, prefix=HELD_PREFIX.rstrip("/")) or []
    return sorted(rows, key=lambda row: str(row.get("created_at") or ""))


def _make_row(prefix: str, path: str, meta: dict[str, Any]) -> dict[str, Any]:
    """A row with no bytes about the held output shown as ``path``."""
    from ....models import ArtifactCreate
    from ...delivery.journal.artifact_names.artifact_names import get_name_refusal

    name = prefix + path
    if get_name_refusal(ENDED_PREFIX + path) is not None:  # the longer prefix: both rows cut a name alike
        name = prefix + OUTPUT_PREFIX + path[-_NAME_TAIL_CHARS:].lstrip("/ ")
    row = ArtifactCreate(kind=ArtifactKind.OTHER, name=name, is_reference=False, meta={"capture": CAPTURE_OUTPUTS, **meta})
    return row.model_dump(mode="json", exclude_none=True)


@dataclass(frozen=True)
class SweptFile:
    """One file of the sweep, for the row about it."""

    rel: str
    full: str
    storage: dict
    mtime_ns: int
    #: What holds it, or held it until the run's keep-secrets reason let it through; None: nothing ever did.
    hold: HeldFile | None


class HoldRows:
    """One sweep's rows with no bytes, one per held file: queued as the sweep goes, so a file is named before the
    uploads finish, and also when they never do."""

    def __init__(self, capture: Any, ledger: Any, deadline: float, *, should_ask: bool) -> None:
        self._capture, self._ledger, self._deadline = capture, ledger, deadline
        #: Holds the run may have that the ledger does not: asked before the first row, or never.
        self._recorded: set[tuple] | None = None if should_ask else set()
        self._open_holds: list[OutputHold] | None = None
        self._is_asked = False
        self._waiting: list[SweptFile] = []
        self._last_at: float | None = None
        self.unrecorded = 0

    def add(self, file: SweptFile) -> None:
        self._waiting.append(file)

    def queue_due(self) -> None:
        """What can be named now. A file whose bytes were not read waits for `queue_rest`: hashing it takes the time
        the uploads need."""
        now = time.monotonic()
        if not self._waiting or (self._last_at is not None and now - self._last_at < _NAMING_EVERY_SECONDS):
            return
        self._last_at = now
        waiting, self._waiting = self._waiting, []
        for file in waiting:
            if file.hold.sha256 is not None or file.hold.cause is HoldCause.NAME:
                self._queue(file, file.hold)
            else:
                self._waiting.append(file)

    def queue_rest(self, budget: list[int]) -> None:
        waiting, self._waiting = self._waiting, []
        for file in waiting:
            is_named = file.hold.cause is HoldCause.NAME
            self._queue(file, file.hold if is_named else self._capture._with_digest(file, budget, self._deadline))

    def _queue(self, file: SweptFile, hold: HeldFile) -> None:
        key = make_ledger_key(hold, file.mtime_ns)
        source_path = mask_path(file.full)
        try:
            if not self._ledger.has(file.rel, key) and (hold.path, source_path, _get_content(hold)) not in self._get_recorded():
                record = {**self._capture._meta(source_path, file.storage), "withheld": hold.to_record()}
                self._capture._queue_row(_make_row(HELD_PREFIX, hold.path, record))
        except Exception:  # noqa: BLE001 -- the outbox refused this row: the next file's still goes
            self.unrecorded += 1
            return  # not in the ledger, so the next close records it
        self._ledger.add(file.rel, key, hold.size, file.mtime_ns)

    def fetch_open_holds(self) -> list[OutputHold] | None:
        """`_fetch_open_holds`, once a sweep: a silent server costs the close one wait."""
        if not self._is_asked:
            self._is_asked, self._open_holds = True, self._capture._fetch_open_holds(self._deadline)
        return self._open_holds

    def _get_recorded(self) -> set[tuple]:
        """This machine's open holds that are on the run or on their way: (path, place, content)."""
        if self._recorded is None:
            capture = self._capture
            try:
                queued = fold_held_rows(list_queued_held_rows(capture.journal, capture.run_id))
            except Exception:  # noqa: BLE001 -- a row twice is one hold to every reader
                queued = []
            holds = [*queued, *(self.fetch_open_holds() or ())]  # in this order: a row sent meanwhile is in one
            self._recorded = {
                (hold.path, hold.source_path, hold.content) for hold in holds if hold.host == capture.host and hold.ended is None
            }
        return self._recorded


def _get_content(hold: HeldFile) -> str:
    """As `OutputHold.content` reads it back."""
    return hold.sha256 or str(hold.size)


class HeldOutputsMixin:
    """Part of OutputCapture: its methods run with `self` the OutputCapture; compose() folds them into OutputCapture."""

    def _fetch_open_holds(self, deadline: float) -> list[OutputHold] | None:
        """The run's output files not sent yet, by any machine, as the server knows them: held, or left out for good (a
        file sent there after all ends that too). None: not told in time."""
        from ...delivery.transport.deadlines import deadline_scope

        now = time.monotonic()
        try:
            with deadline_scope(now + min(_READ_SECONDS, _READ_SHARE * max(0.0, deadline - now))):
                holds = fold_held_rows(fetch_held_rows(self.client, self.run_id))
                return [hold for hold in holds if hold.ended in (None, SKIPPED)]
        except Exception:  # noqa: BLE001 -- no server, or a slow one: the close goes on
            return None

    def _is_state_lost(self, ledger: Any) -> bool:
        """May this machine have held files it no longer knows of (a restarted pod)? Not on a run's first attempt."""
        is_first = self.writer.get("role") == "owner" and self.writer.get("write_epoch") == 1
        return not ledger.files and not is_first

    def _restore_held(self, ledger: Any, open_holds: Iterable[OutputHold]) -> dict[str, str]:
        """The holds this machine made in this folder before it lost its state, path to ledger key, so this close or a
        later one can end them. Not a masked path: which file it was is not known."""
        own = {}
        for hold in open_holds:
            rel = hold.path.removeprefix(OUTPUT_PREFIX)
            place = mask_path(os.path.join(self.root, rel))
            if hold.ended is None and hold.content and not hold.is_masked and (hold.host, hold.source_path) == (self.host, place):
                known = HeldFile(hold.path, HoldCause.CONTENT, sha256=hold.record.get("sha256"), size=hold.record.get("size"))
                own[rel] = make_ledger_key(known, 0)
                if rel not in ledger.files:  # not sent by this close
                    ledger.add(rel, own[rel], 0, 0)  # no file has these facts, so the next close looks at it again
        return own

    def _record_holds(self, holds: FileHolds, rows: HoldRows, budget: list[int]) -> None:
        """The warning, then the rows not queued while the sweep went on."""
        if not holds.held:
            return
        _diagnostics.warn(describe_output_holds(self.run_id, holds))  # first: whatever the outbox does, it is said
        rows.queue_rest(budget)
        if rows.unrecorded:
            _diagnostics.warn(
                f"probe: {rows.unrecorded} of those held files could not be recorded on the run, so `probe run check` does "
                "not list them."
            )

    def _end_holds(
        self, holds: FileHolds, sent: list[SweptFile], before: dict[str, str], open_holds: list[OutputHold] | None,
        ledger: Any, budget: list[int], deadline: float,
    ) -> None:  # fmt: skip
        """End what this close is done with: each file its reason sent that the run holds (this machine or another; all
        of them when ``open_holds`` is None, not told), and each one held at an earlier close (``before``: path to
        ledger key) that the job wrote again."""
        open_paths = None if open_holds is None else {hold.path for hold in open_holds}
        for file in sent:
            if file.rel not in before and open_paths is not None and mask_path(OUTPUT_PREFIX + file.rel) not in open_paths:
                continue
            hold = self._with_digest(file, budget, deadline)
            kept = make_kept_meta(holds.why, hold.rule_names)
            self._end_hold(file.rel, KEEP_SECRETS, hold.sha256, hold.size, before, ledger, kept=kept)
        kept_paths = {file.rel for file in sent}
        for rel, key in before.items():
            now = ledger.files.get(rel)
            # A new hold of the place replaces the old one by itself, except where a masked path could be another file's.
            is_said = rel in kept_paths or is_held_key(now)
            if now != key and not (is_said and "<" not in mask_path(OUTPUT_PREFIX + rel)):
                sha256, size = parse_ledger_key(key)
                self._end_hold(rel, REPLACED, sha256, size, before, ledger)

    def _end_hold(
        self, rel: str, how: str, sha256: str | None, size: int | None, before: dict[str, str], ledger: Any,
        *, kept: dict[str, Any] | None = None,
    ) -> None:
        meta = {**self._meta(mask_path(os.path.join(self.root, rel)), {}), **({"kept": kept} if kept else {})}
        try:
            self._queue_row(make_ended_row(mask_path(OUTPUT_PREFIX + rel), how, sha256=sha256, size=size, meta=meta))
        except Exception:  # noqa: BLE001 -- the outbox refused it: the file stays held until the next close says it
            if rel in before:
                ledger.add(rel, before[rel], 0, 0)  # no file has these facts, so that close looks at it again

    def _with_digest(self, file: SweptFile, budget: list[int], deadline: float) -> HeldFile:
        """Its hold with the bytes' digest: a big file is hashed if time allows."""
        if file.hold.sha256 is not None:
            return file.hold
        return replace(file.hold, sha256=self._reference_hash(file.full, file.hold.size, file.mtime_ns, budget, deadline))

    def _queue_row(self, body: dict[str, Any], *, tag: str | None = None) -> None:
        self.journal.append_http(
            "POST", f"/v1/runs/{self.run_id}/artifacts", body, run_ref=self.run_id, blocking=False,
            should_wait_for_lock=True,  # on disk before the ledger says so
            tag=tag,
        )
        self.enqueued += 1
