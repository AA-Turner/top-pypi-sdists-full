# <!-- @scry.entry
# id: code.benchmark-record-ledger~4d49b214
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:benchmark-ledger"
#   - "benchmark-ledger"
#   - "topic:deliverable-records"
#   - "deliverable-records"
#   - "unit-c"
# summary: >
#   The benchmark ledger is the record of deliverable and task records
#   (unit C of design.benchmark-lifecycle-loop~4ff27575, unit U4 of
#   design.event-log-in-scry~171ba0ab). This module holds the line
#   format: the ledger files, append_lines, the patches, fold() and
#   verify_ledgers(), which `reflect benchmark ledger-check` runs. Records
#   are read and written through records.py (Records.write); nothing here
#   or there writes scry's database. A row line has op insert (the whole
#   record), patch (set, unset and append over the top-level keys of
#   extras, plus updated_at and the hash after) or snapshot (the record as
#   it was). That file holds one month; finished months are under
#   state/benchmark-ledger/ (ledger_months). Also:
#   benchmark-ledger.jsonl line format, declare link start
#   close correction reconcile backfill recreate reestimate events,
#   diff_extras, apply_patch, DocState, ledger_file, tracks_root_for,
#   hash differs, gaps, no direct scry writes, unowned ledger
#   agent/runtime/state/benchmark-ledger.jsonl.
# rationale: >
#   Deliverable and task rows had no file behind them and 88 were lost
#   in two database restores on 2026-12-17. The ledger files survived, so
#   they are the record.
# applies: >
#   reading a row line in benchmark-ledger.jsonl, changing the ledger line
#   format, debugging a LedgerError or a hash that differs, working out
#   which ledger file a record's lines go to
# seeded_questions:
#   - "What does a row line in benchmark-ledger.jsonl look like?"
#   - "Which ledger file holds the lines of a deliverable?"
#   - "What does reflect benchmark ledger-check verify?"
#   - "ledger-check hash differs gaps"
#   - "Does reflect write deliverable rows into scry's database?"
# implements:
#   - "design.benchmark-lifecycle-loop~4ff27575"
# @scry.entry.end -->
"""The benchmark ledger is the record of deliverables and tasks (unit C).

Two kinds of line share a track's ``state/benchmark-ledger.jsonl``:

* The wake line of unit B: ``{"event": "attribute", "wake_id": ...}``,
  one per ended wake. Since unit C it may carry ``rows``: the patch the
  wake's attribution made to each deliverable row, keyed by row id.
* A row line: it has a ``doc`` key and an ``op``:

  - ``insert``: ``row`` holds the columns and ``extras`` of a new row.
    Ignored on replay when the row already has a state.
  - ``patch``: ``set`` and ``unset`` name top-level keys of ``extras``;
    ``append`` adds items to the end of a list; ``updated_at`` is the
    row's new time; ``after`` is a hash of ``extras`` after the change.
  - ``snapshot``: ``row`` holds the whole row as stored. It replaces
    any earlier state.

Records are read and written through records.py; nothing here or there
writes scry's database (question 1165).
"""
# @scry.bind record-ledger-impl~4d49b214 design.benchmark-lifecycle-loop~4ff27575#Decision
from __future__ import annotations

import fcntl
import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from agent.runtime.benchmark import ledger_months

LEDGER_NAME = "benchmark-ledger.jsonl"
KINDS = ("deliverable", "task")
# Every scry__doc column a line may carry, besides id and extras.
COLUMNS = (
    "kind", "summary", "rationale", "applies", "status", "weight",
    "current_path", "content_hash", "ephemeral", "missing_since",
    "created_at", "updated_at",
)
PATCH_KEYS = ("set", "unset", "append")


class LedgerError(RuntimeError):
    """The ledger line could not be written."""


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def strict(value: Any) -> str:
    """A string that is equal for two values only when their JSON is.

    Python's ``==`` calls 1, 1.0 and True equal; their JSON differs.
    """
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def extras_hash(extras: Any) -> str:
    return hashlib.sha256(strict(extras).encode("utf-8")).hexdigest()[:12]


# ------------------------------------------------------------------
# Where a ledger is
# ------------------------------------------------------------------


def tracks_root_for(db_path: Path) -> Path:
    """The tracks directory that goes with a database path.

    Used only when a caller passes no ``tracks_root``. Walks up from the
    path as given for a directory that holds ``agent/runtime/tracks``;
    a database that is in no project (a test's temp file) gets
    ``<its directory>/tracks``. The module's own checkout is never used.
    """
    start = Path(db_path).absolute()
    for parent in start.parents:
        cand = parent / "agent" / "runtime" / "tracks"
        if cand.is_dir():
            return cand
    return start.parent / "tracks"


def unowned_ledger(tracks_root: Path) -> Path:
    """Ledger of rows that name no track, or a track with no directory."""
    return Path(tracks_root).parent / "state" / LEDGER_NAME


def ledger_file(tracks_root: Path, track: str | None) -> Path:
    if track and "/" not in track and not track.startswith("."):
        track_dir = Path(tracks_root) / track
        if track_dir.is_dir():
            return track_dir / "state" / LEDGER_NAME
    return unowned_ledger(tracks_root)


def all_ledgers(tracks_root: Path) -> list[Path]:
    """Every ledger there is: one per track, then the unowned one. Each is
    named by its current file; ledger_months lists its month files."""
    tracks_root = Path(tracks_root)
    found: list[Path] = []
    if tracks_root.is_dir():
        for d in sorted(tracks_root.iterdir()):
            if not d.name.startswith(".") and not d.is_symlink():
                found.append(d / "state" / LEDGER_NAME)
    found.append(unowned_ledger(tracks_root))
    return [p for p in found
            if p.is_file() or ledger_months.archive_dir(p).is_dir()]


# ------------------------------------------------------------------
# Reading and appending
# ------------------------------------------------------------------


def read_lines(path: Path) -> tuple[list[dict[str, Any]], int]:
    """Lines of one ledger, and how many could not be read as JSON."""
    lines: list[dict[str, Any]] = []
    bad = 0
    try:
        fh = open(path, encoding="utf-8")
    except FileNotFoundError:
        return lines, bad
    with fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_SH)
        try:
            for raw in fh:
                if not raw.strip():
                    continue
                try:
                    obj = json.loads(raw)
                except ValueError:
                    bad += 1
                    continue
                if isinstance(obj, dict):
                    lines.append(obj)
                else:
                    bad += 1
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    return lines, bad


def append_lines(path: Path, lines: Iterable[dict[str, Any]]) -> int:
    """Append lines under an exclusive lock, in one write. Returns the count."""
    data = "".join(json.dumps(line) + "\n" for line in lines)
    if not data:
        return 0
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with ledger_months.locked(path, "ab") as fh:
            fh.write(data.encode("utf-8"))
            fh.flush()
    except OSError as exc:
        raise LedgerError(f"could not append to {path}: {exc}") from exc
    return data.count("\n")


# ------------------------------------------------------------------
# Patches
# ------------------------------------------------------------------


def diff_extras(old: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
    """The patch that turns ``old`` into ``new``; ``{}`` when they are equal."""
    sets: dict[str, Any] = {}
    appends: dict[str, list[Any]] = {}
    for key, value in new.items():
        if key not in old:
            sets[key] = value
            continue
        before = old[key]
        if strict(before) == strict(value):
            continue
        if (isinstance(before, list) and isinstance(value, list)
                and len(value) > len(before)
                and strict(value[:len(before)]) == strict(before)):
            appends[key] = value[len(before):]
        else:
            sets[key] = value
    unset = [key for key in old if key not in new]
    patch: dict[str, Any] = {}
    if sets:
        patch["set"] = sets
    if unset:
        patch["unset"] = unset
    if appends:
        patch["append"] = appends
    return patch


def apply_patch(extras: dict[str, Any] | None, patch: dict[str, Any]) -> dict[str, Any]:
    out = dict(extras or {})
    for key in patch.get("unset") or []:
        out.pop(key, None)
    for key, value in (patch.get("set") or {}).items():
        out[key] = value
    for key, items in (patch.get("append") or {}).items():
        base = out.get(key)
        out[key] = (list(base) if isinstance(base, list) else []) + list(items)
    return out


def row_patch(old: dict[str, Any], new: dict[str, Any], updated_at: str) -> dict[str, Any] | None:
    """The patch part of a line for one row, or None when nothing changed."""
    patch = diff_extras(old, new)
    if not patch:
        return None
    patch["updated_at"] = updated_at
    patch["after"] = extras_hash(new)
    return patch


# ------------------------------------------------------------------
# Replay
# ------------------------------------------------------------------


@dataclass
class DocState:
    """What a ledger says one row holds."""

    doc: str
    kind: str | None = None
    cols: dict[str, Any] = field(default_factory=dict)
    extras: dict[str, Any] | None = None
    extras_text: str | None = None  # set only when extras is not an object
    baseline: bool = False  # an insert or snapshot line was seen
    lines: int = 0
    gaps: int = 0  # patches whose result did not match their `after`
    track: str | None = None
    # extras_hash of every state the lines put this row in, so a row that
    # holds an earlier one can be told from a row no line ever described
    seen: set[str] = field(default_factory=set)

    @property
    def updated_at(self) -> str | None:
        return self.cols.get("updated_at")


def _take_row(st: DocState, line: dict[str, Any], verify: bool) -> None:
    row = dict(line.get("row") or {})
    st.extras = row.pop("extras", None)
    st.extras_text = row.pop("extras_text", None)
    if not isinstance(st.extras, dict):
        st.extras = None
    st.cols = {k: v for k, v in row.items() if k in COLUMNS}
    st.kind = st.cols.get("kind") or line.get("kind") or st.kind
    st.cols["kind"] = st.kind
    st.baseline = True
    st.gaps = 0  # the row is whole again from here
    if verify and st.extras is not None:
        st.seen.add(extras_hash(st.extras))


def _take_patch(st: DocState, patch: dict[str, Any], verify: bool) -> None:
    if not st.baseline:
        return  # nothing to apply it to; a later snapshot holds the row
    st.extras = apply_patch(st.extras, patch)
    st.extras_text = None
    if patch.get("updated_at"):
        st.cols["updated_at"] = patch["updated_at"]
    if not verify:
        return
    got = extras_hash(st.extras)
    st.seen.add(got)  # not `after`: with a gap that is a state the fold lacks
    if patch.get("after") and patch["after"] != got:
        st.gaps += 1


def fold(
    lines: Iterable[dict[str, Any]], states: dict[str, DocState] | None = None,
    verify: bool = True,
) -> dict[str, DocState]:
    """Replay lines in order into the state of each row they name.

    ``states`` is a fold to carry on from, changed in place. Without
    ``verify`` no state is hashed, so ``seen`` and ``gaps`` stay empty
    (the hashes are most of the time a fold takes).
    """
    if states is None:
        states = {}

    def state(doc: str, line: dict[str, Any]) -> DocState:
        st = states.get(doc)
        if st is None:
            st = states[doc] = DocState(doc=doc, kind=line.get("kind"))
        st.lines += 1
        st.track = line.get("track") or st.track
        return st

    for line in lines:
        doc = line.get("doc")
        if isinstance(doc, str) and doc:
            st = state(doc, line)
            op = line.get("op")
            if op == "snapshot" or (op == "insert" and not st.baseline):
                _take_row(st, line, verify)
            elif op == "patch":
                _take_patch(st, line, verify)
            continue
        rows = line.get("rows")
        if line.get("event") == "attribute" and isinstance(rows, dict):
            for rdoc, patch in rows.items():
                if isinstance(patch, dict):
                    _take_patch(state(rdoc, {"kind": patch.get("kind"),
                                             "track": line.get("track")}), patch, verify)
    return states


# ------------------------------------------------------------------
# Check
# ------------------------------------------------------------------


def verify_ledgers(tracks_root: Path, track: str | None = None) -> dict[str, Any]:
    """Replay each ledger, every month of it, and compare every patch with
    the hash it recorded. Read only. A snapshot line makes a record whole again, so
    only gaps after the last one count."""
    paths = [ledger_file(tracks_root, track)] if track else all_ledgers(tracks_root)
    res: dict[str, Any] = {"ledgers": 0, "records": 0, "unreadable_lines": 0, "gaps": []}
    ids: set[str] = set()
    for path in paths:
        files = ledger_months.every_file(path)
        if not files:
            continue
        lines = []
        for part in files:
            got, bad = read_lines(part)
            lines += got
            res["unreadable_lines"] += bad
        res["ledgers"] += 1
        for doc, st in sorted(fold(lines).items()):
            if st.baseline:
                ids.add(doc)
            if st.gaps:
                res["gaps"].append({"id": doc, "ledger": str(path), "gaps": st.gaps})
    res["records"] = len(ids)
    return res
