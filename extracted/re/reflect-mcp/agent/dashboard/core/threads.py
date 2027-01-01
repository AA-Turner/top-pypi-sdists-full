# @scry.entry
# id: code.dashboard-core-threads~aeb93625
# kind: code
# status: active
# weight: 0.75
# tags:
#   - "topic:dashboard-react"
#   - "dashboard-react"
#   - "topic:threads"
#   - "threads"
#   - "topic:deliverable-ledger"
#   - "deliverable-ledger"
#   - "scope:dashboard"
#   - "dashboard"
#   - "read-model"
# summary: >
#   The Threads read model (React migration unit TR1, design 7.11.7). A
#   thread is one deliverable record of the benchmark ledgers (kind
#   deliverable), folded from the ledgers by
#   agent/runtime/benchmark/records.py, not queried from scry.
#   snapshot() reads them (kept by the records' stamp), finds each thread's followups and its first message's
#   sender through core/thread_facts.py, and gives each thread its
#   state and step markers with core/thread_state.py. It returns the
#   rows and the stamp parts the ETag is built from: a digest of the
#   deliverable rows, the followup and inbox folder stamps of the tracks that own
#   a thread, the stamps of open and blocked followup files, and the
#   running instances and what each recorded it is working on (a running
#   wake shows only on those threads, else busy elsewhere). select() filters (track, state, from you),
#   counts the six filters and orders newest first (Done by closing
#   time). open_count() is the track tab's count. LedgerUnavailable is
#   raised when the records cannot be read or the scry database file is
#   missing (the API answers 503). It
#   writes nothing. Also: threads list model, thread row, from you,
#   human.flag sender, thread id without deliverable prefix.
# rationale: >
#   The list, the thread page and the tab count must agree, and a poll
#   every 10 seconds must not reread thousands of followup files.
# applies: >
#   adding a field to a thread row, changing the Threads filters or
#   order, debugging a thread missing from the list, changing what the
#   Threads ETag depends on
# seeded_questions:
#   - "Where does the Threads list get its rows?"
#   - "What is a thread in the dashboard?"
#   - "threads read model snapshot"
#   - "Why is a thread missing from /threads?"
# implements: ["design.reflect-dashboard-react-migration~5ce94ef1"]
# @scry.entry.end
"""The Threads read model: one row for each deliverable of the ledger."""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from agent.dashboard import benchmarks as ledger_db
from agent.dashboard.core import followups as fups
from agent.dashboard.core.list_search import in_range
from agent.dashboard.core import thread_facts as facts
from agent.dashboard.core import thread_items
from agent.dashboard.core import thread_state
from agent.runtime.holders import normalize_ts

PREFIX = "deliverable."
THREAD_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._~-]{0,200}$")
FILTERS = ("open", "you", "working", "queued", "blocked", "done")
# No state filter: every thread in the scope, the user's pinned threads
# first (originator, 2026-12-19: "pins do show up above all other
# threads unless a filter is applied, and drop the pin filter").
ALL = "all"
# The old Pinned filter's value; a saved ?state=pinned reads as ALL.
PINNED = "pinned"
# Names the originator's control sessions send under. They are not
# track folders, so no human.flag can mark them; a thread they sent
# first counts as "From you" beside the tracks that hold the flag
# (design 7.11.7, "Who 'you' is", unit TR4). `scheduler` is not one.
CONTROL_SENDERS = frozenset({"control", "originator-control"})


class LedgerUnavailable(Exception):
    """The deliverable records cannot be read."""


# (records stamp, rows, digest of the rows)
_ledger: tuple[str, list[dict], str] | None = None


def read_ledger() -> tuple[list[dict], str]:
    """(deliverable rows, a digest of them). Worked out again when the
    records' stamp moved. The digest, not the stamp, is the ETag part:
    every ended wake appends to a ledger, and the stamp alone would make
    most polls a full answer."""
    global _ledger
    if not ledger_db._scry_db().is_file():
        raise LedgerUnavailable("scry project.db not found")
    try:
        held = ledger_db.records()
        stamp = held.stamp()
        if _ledger is not None and _ledger[0] == stamp:
            return _ledger[1], _ledger[2]
        found = held.deliverables()
    except OSError as exc:
        raise LedgerUnavailable(str(exc)) from exc
    rows = []
    h = hashlib.sha256()
    for r in sorted(found, key=lambda r: r["id"]):
        rid, summary, ex = r["id"], r["summary"], r["extras"] or {}
        h.update(f"{rid}\x1f{summary}\x1f{json.dumps(ex)}\x1e".encode("utf-8", "replace"))
        if rid.startswith(PREFIX):
            rows.append({"id": rid[len(PREFIX):], "summary": summary or "", "extras": ex})
    digest = "ledger:" + h.hexdigest()[:20]
    _ledger = (stamp, rows, digest)
    return rows, digest


def messages_of(extras: dict) -> list[dict]:
    """The thread's linked messages, oldest first; a foreign one is left out."""
    out = []
    for m in extras.get("inbox_messages") or ():
        if isinstance(m, dict) and m.get("msg_path") and not m.get("foreign"):
            out.append({"stem": Path(str(m["msg_path"])).stem, "path": str(m["msg_path"]),
                        "at": normalize_ts(m.get("msg_at")), "is_correction": bool(m.get("is_correction")),
                        "consumed_at": normalize_ts(m.get("consumed_at"))})
    out.sort(key=lambda m: (m["at"] is None, m["at"] or "", m["stem"]))
    return out


@dataclass
class Snapshot:
    rows: list[dict] = field(default_factory=list)
    parts: list[str] = field(default_factory=list)
    # What detail() needs again, by thread id.
    ledger: dict[str, dict] = field(default_factory=dict)
    indexes: dict[str, facts.TrackIndex] = field(default_factory=dict)
    messages: dict[str, dict] = field(default_factory=dict)
    running: dict[str, dict[int, str]] = field(default_factory=dict)
    # What each running instance recorded it is working on (question 1037).
    working: dict[str, dict[int, tuple[str, ...] | None]] = field(default_factory=dict)
    dirs: dict[str, Path] = field(default_factory=dict)
    # Action items by the followup they block ("fu:<track>/<name>").
    items: dict[str, list[dict]] = field(default_factory=dict)


# (parts, snapshot): the rows are worked out again only when a part moved.
_snap: tuple[tuple, Snapshot] | None = None


def followups_of(snap: Snapshot, track: str, stems: tuple[str, ...]) -> list[dict]:
    """The thread's followups as thread_state.derive() takes them, each
    with the entry (track, instance, name, path) it came from."""
    index = snap.indexes.get(track)
    if index is None or not stems:
        return []
    running = snap.running.get(track, {})
    working = snap.working.get(track, {})
    out = []
    for f in index.followups_for(stems):
        row = {"state": f["state"], "waiting_on": None, "running": False, "busy": False,
               "closed_at": None, "entry": f}
        if f["state"] == "blocked":
            row["waiting_on"] = fups._light(f["path"], f["name"])["waiting_on"]
            row["items"] = [i for i in snap.items.get(f"fu:{track}/{f['name']}", ()) if i["open"]]
        elif f["state"] == "open":
            n = f["instance"] or 0
            if n in running:
                # A running wake shows here only when it is working on this
                # commitment; else its instance is busy elsewhere.
                row["running"] = facts.works_on(working.get(n), f["name"])
                row["busy"] = not row["running"]
        else:
            row["closed_at"] = f["closed_at"] or f["mtime"]
        out.append(row)
    return out


def _row(snap: Snapshot, led: dict, humans: set[str]) -> dict:
    ex = led["extras"]
    track = str(ex.get("owning_track") or "")
    msgs = messages_of(ex)
    stems = tuple(m["stem"] for m in msgs)
    fs = followups_of(snap, track, stems)
    wakes = ex.get("wakes") if isinstance(ex.get("wakes"), list) else None
    first_at = msgs[0]["at"] if msgs else None
    # The first message's file: (path, "inbox" or "consumed", readable).
    hit = snap.messages.get(track, {}).get(msgs[0]["stem"]) if msgs else None
    sender, kind = facts.head_of(hit[0]) if hit else (None, None)
    d = thread_state.derive(lifecycle_status=ex.get("lifecycle_status"), first_message_at=first_at,
                            has_message=bool(msgs), followups=fs,
                            wakes=[w for w in wakes if isinstance(w, dict)] if wakes is not None else None,
                            first_message_kind=kind, first_message_where=hit[1] if hit else None)
    closed = None
    if d["steps"]["followup"]["kind"] == "none_by_rule":
        # A note that was read (unit TR3): it closed when a wake read it.
        closed = msgs[0]["consumed_at"]
    elif d["state"] == "done":
        closed = normalize_ts(ex.get("closed_at")) or d["steps"]["followup"]["at"]
    return {"id": led["id"], "title": led["summary"], "track": track, "sender": sender,
            "from_you": None if sender is None else (sender in humans or sender in CONTROL_SENDERS),
            "asked_at": first_at, "closed_at": closed,
            "active_at": _last_activity(first_at, closed, msgs, fs, wakes), **d}


def _last_activity(first_at: str | None, closed: str | None, msgs: list[dict],
                   fs: list[dict], wakes: list | None) -> str | None:
    """The newest time anything happened on a thread (question 1019): a
    message sent or read, a commitment written or closed, a wake started
    or ended, the thread closed."""
    times = [first_at, closed]
    times += [m.get(k) for m in msgs for k in ("at", "consumed_at")]
    times += [f["closed_at"] for f in fs]
    times += [(f.get("entry") or {}).get("mtime") for f in fs]
    times += [w.get(k) for w in (wakes or []) if isinstance(w, dict) for k in ("started_at", "ended_at")]
    known = [t for t in (normalize_ts(v) for v in times if v) if t]
    return max(known, default=None)


def human_tracks(track_dirs: dict[str, Path]) -> set[str]:
    """The tracks that are a person (a `human.flag` in the folder). The
    originator's folder is not among ``track_dirs`` (the dashboard lists
    only tracks that wake), so the folders beside them are looked at."""
    out: set[str] = set()
    for root in {d.parent for d in track_dirs.values()}:
        try:
            with os.scandir(root) as it:
                out |= {e.name for e in it if e.is_dir() and os.path.exists(os.path.join(e.path, "human.flag"))}
        except OSError:
            pass
    return out


def _gather(track_dirs: dict[str, Path]) -> tuple[Snapshot, list[dict], dict, list, list, set]:
    """What the rows are worked out from, and the stamp parts it moves with
    (``snap.parts``). Raises LedgerUnavailable."""
    ledger, stamp = read_ledger()
    owners = sorted({str(r["extras"].get("owning_track") or "") for r in ledger} & set(track_dirs))
    dirs = {t: track_dirs[t] for t in owners}
    entries, folder_parts = fups.entries(dirs)
    live_parts = fups.file_parts(entries)
    by_track: dict[str, list[dict]] = {t: [] for t in owners}
    for e in entries:
        by_track[e["track"]].append(e)
    snap = Snapshot(dirs=dirs, ledger={r["id"]: r for r in ledger})
    msg_parts: list[str] = []
    run_parts: list[str] = []
    for t in owners:
        snap.messages[t], key = facts.message_index(t, dirs[t])
        msg_parts += key
        snap.running[t] = facts.running_instances(dirs[t])
        snap.working[t] = {n: facts.working_on(dirs[t], n) for n in snap.running[t]}
        run_parts += [f"run:{t}:{n}:{at}:{'|'.join(snap.working[t][n] or ())}"
                      for n, at in sorted(snap.running[t].items())]
    humans = human_tracks(track_dirs)
    snap.items, item_parts = thread_items.read({d.parent for d in track_dirs.values()})
    snap.parts = [stamp, *folder_parts, *live_parts, *msg_parts, *run_parts, *item_parts,
                  "humans:" + ",".join(sorted(humans))]
    return snap, ledger, by_track, folder_parts, live_parts, humans


def stamp(track_dirs: dict[str, Path]) -> list[str]:
    """The parts the Threads rows move with, without working the rows out."""
    return _gather(track_dirs)[0].parts


def snapshot(track_dirs: dict[str, Path]) -> Snapshot:
    """Every thread, and the stamp parts they depend on. Raises
    LedgerUnavailable. When no part moved since the last call, the kept
    rows are returned and no file is opened."""
    global _snap
    snap, ledger, by_track, folder_parts, live_parts, humans = _gather(track_dirs)
    key = tuple(snap.parts)
    if _snap is not None and _snap[0] == key:
        return _snap[1]
    owners, dirs = list(snap.dirs), snap.dirs
    for t in owners:
        own = tuple(p for p in (*folder_parts, *live_parts) if f"{dirs[t]}/" in p)
        snap.indexes[t] = facts.track_index(t, by_track[t], own)
    snap.rows = [_row(snap, led, humans) for led in ledger]
    _snap = (key, snap)
    return snap


def _newest_first(rows: list[dict]) -> list[dict]:
    """Newest first by ``asked_at``; a row with no time last, then by id."""
    return sorted(rows, key=lambda r: (r["asked_at"] is not None, r["asked_at"] or "", r["id"]), reverse=True)


def matches(row: dict, state: str) -> bool:
    """Whether a row is kept by a filter: open is every state but done."""
    return row["state"] != "done" if state == "open" else row["state"] == state


def states_of(state: str) -> list[str]:
    """The filters a ?state= value names, in chip order. A comma list
    is a union; its unknown words are dropped, and a list of none is no
    filter ([]). A single unknown word reads as open, as it always has."""
    words = state.split(",")
    if state == "":
        return ["open"]
    if len(words) == 1:
        return [] if state in (ALL, PINNED) else [state] if state in FILTERS else ["open"]
    return [f for f in FILTERS if f in words]


def select(rows: list[dict], *, tracks: list[str], state: str, from_you: bool,
           pinned: frozenset[str] | set[str] = frozenset()) -> tuple[list[dict], dict[str, int]]:
    """(the rows of one filter in order, the counts) within a scope.

    ``pinned`` is the user's pinned thread ids (core/thread_pins.py).
    Every order is newest first by ``asked_at``, the time a card shows
    (originator, 2026-12-26; Done was ordered by the closing time, which
    no card shows).
    With no state filter (``all``, or the retired ``pinned``) every
    thread is kept, the pinned ones first, each group newest first.
    A state filter ignores pins, so a pin never moves a thread in it
    (originator, 2026-12-19: "pins do show up above all other threads
    unless a filter is applied").
    """
    scoped = [r for r in rows if not tracks or r["track"] in tracks]
    if from_you:
        # A thread whose sender is not known is left out.
        scoped = [r for r in scoped if r["from_you"] is True]
    counts = {f: sum(1 for r in scoped if matches(r, f)) for f in FILTERS}
    states = states_of(state)
    if not states:
        ordered = _newest_first(scoped)
        return ([r for r in ordered if r["id"] in pinned]
                + [r for r in ordered if r["id"] not in pinned]), counts
    kept = [r for r in scoped if any(matches(r, s) for s in states)]
    return _newest_first(kept), counts


def track_counts(rows: list[dict], *, known: set[str] | list[str], from_you: bool) -> list[dict]:
    """Each track that owns a thread, by name, with its Open count (unit
    TR6, the "All tracks" picker). It honours "From you" and ignores the
    track, state and page of the list, so it is worked out from the same
    rows as the five counts. A track that is not in ``known`` is left out:
    the list's ``track`` parameter ignores such a name."""
    out: dict[str, int] = {}
    for r in rows:
        t = r["track"]
        if not t or t not in known:
            continue
        out.setdefault(t, 0)
        if (not from_you or r["from_you"] is True) and r["state"] != "done":
            out[t] += 1
    return [{"name": t, "open": n} for t, n in sorted(out.items())]


def all_open(rows: list[dict], *, from_you: bool) -> int:
    """The Open count of every thread, whatever its track (the "All
    tracks" row of the picker): a thread whose owning track is not known
    is counted, as the unscoped list counts it. Honours "From you"."""
    return sum(1 for r in rows if r["state"] != "done" and (not from_you or r["from_you"] is True))


def open_count(track_dirs: dict[str, Path], track: str) -> int | None:
    """A track's open threads; None when the ledger cannot be read."""
    try:
        rows = snapshot(track_dirs).rows
    except LedgerUnavailable:
        return None
    return sum(1 for r in rows if r["track"] == track and r["state"] != "done")


# The orders of the list besides newest first, which is `select`'s own.
SORTS = ("newest", "oldest", "active", "by-state", "by-track")
# The "state" order: what needs the reader first, finished threads last.
STATE_ORDER = ("you", "blocked", "working", "queued", "unknown", "done")


def _asked(row: dict, key: str = "asked_at") -> float | None:
    """One of the times a card shows, in epoch seconds."""
    at = normalize_ts(row.get(key))
    return None if at is None else datetime.fromisoformat(at[:-1] + "+00:00").timestamp()


def within(rows: list[dict], lo: float | None, hi: float | None, sort: str = "newest") -> list[dict]:
    """The rows whose card time is in [lo, hi); all of them with no bound.
    A row with no time is in no window. The time is the one the list is
    ordered by: last activity under ?sort=active, else the time asked."""
    if lo is None and hi is None:
        return rows
    key = "active_at" if sort == "active" else "asked_at"
    return [r for r in rows if in_range(_asked(r, key), lo, hi)]


def reorder(rows: list[dict], sort: str, pinned: frozenset[str] | set[str] = frozenset()) -> list[dict]:
    """`select`'s newest-first rows in another order: oldest first, by
    state or by track (each group newest first). ``pinned`` threads stay
    on top, in the same order among themselves. An unknown sort, or
    newest, changes nothing."""
    if sort == "oldest":
        out = sorted(rows, key=lambda r: (_asked(r) is None, _asked(r) or 0.0, r["id"]))
    elif sort == "active":
        out = sorted(rows, key=lambda r: (_asked(r, "active_at") is not None,
                                          _asked(r, "active_at") or 0.0, r["id"]), reverse=True)
    elif sort == "by-state":
        out = sorted(rows, key=lambda r: STATE_ORDER.index(r["state"]) if r["state"] in STATE_ORDER
                     else len(STATE_ORDER))
    elif sort == "by-track":
        out = sorted(rows, key=lambda r: (not r["track"], r["track"]))
    else:
        return rows
    return sorted(out, key=lambda r: r["id"] not in pinned)


def reset() -> None:
    """Forget everything kept (tests)."""
    global _ledger, _snap
    _ledger = _snap = None
    facts.reset()
    thread_items.reset()
